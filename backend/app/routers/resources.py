import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..access import effective_permissions, require_permission
from ..db import get_db
from ..deps import get_current_user
from ..models import Resource, ResourcePermission, User
from ..schemas import PermissionIn, ResourceCreate, ResourceUpdate

router = APIRouter(prefix="/api/resources", tags=["resources"])
logger = logging.getLogger("app.resources")


def _get_resource(db: Session, resource_id: int) -> Resource:
    resource = db.get(Resource, resource_id)
    if resource is None:
        raise HTTPException(404, "Ресурс не найден")
    return resource


def _meta(db: Session, user: User, res: Resource) -> dict:
    return {
        "id": res.id,
        "title": res.title,
        "owner": res.owner.login,
        "permissions": effective_permissions(db, user, res),
    }


def _require_owner(user: User, res: Resource) -> None:
    if res.owner_id != user.id:
        logger.info("access_denied", extra={"user_id": user.id, "resource_id": res.id, "action": "manage_permissions"})
        raise HTTPException(403, "Доступ запрещён: управлять правами может только владелец ресурса")


@router.get("")
def list_resources(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Свои ресурсы и те, на которые владелец выдал хотя бы одно право. Содержимое здесь не отдаётся."""
    shared = select(ResourcePermission.resource_id).where(
        ResourcePermission.user_id == user.id,
        or_(
            ResourcePermission.can_read.is_(True),
            ResourcePermission.can_update.is_(True),
            ResourcePermission.can_delete.is_(True),
        ),
    )
    rows = db.scalars(
        select(Resource).where(or_(Resource.owner_id == user.id, Resource.id.in_(shared))).order_by(Resource.id)
    ).all()
    return [_meta(db, user, r) for r in rows]


@router.post("", status_code=201)
def create_resource(data: ResourceCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    res = Resource(title=data.title, content=data.content, owner_id=user.id)
    db.add(res)
    db.commit()
    db.refresh(res)
    logger.info("resource_created", extra={"user_id": user.id, "resource_id": res.id})
    return {**_meta(db, user, res), "content": res.content}


@router.get("/{resource_id}")
def read_resource(resource_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    res = _get_resource(db, resource_id)
    require_permission(db, user, res, "read")
    return {**_meta(db, user, res), "content": res.content}


@router.put("/{resource_id}")
def update_resource(
    resource_id: int, data: ResourceUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    res = _get_resource(db, resource_id)
    require_permission(db, user, res, "update")
    if data.title is not None:
        res.title = data.title
    if data.content is not None:
        res.content = data.content
    db.commit()
    db.refresh(res)
    logger.info("resource_updated", extra={"user_id": user.id, "resource_id": res.id})
    return {**_meta(db, user, res), "content": res.content}


@router.delete("/{resource_id}")
def delete_resource(resource_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    res = _get_resource(db, resource_id)
    require_permission(db, user, res, "delete")
    db.delete(res)
    db.commit()
    logger.info("resource_deleted", extra={"user_id": user.id, "resource_id": resource_id})
    return {"message": "ресурс удалён"}


@router.post("/{resource_id}/permissions")
def grant_permission(
    resource_id: int, data: PermissionIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Владелец выдаёт (или перезаписывает) права другому пользователю."""
    res = _get_resource(db, resource_id)
    _require_owner(user, res)
    target = db.scalar(select(User).where(User.login == data.login))
    if target is None:
        raise HTTPException(404, "Пользователь с таким логином не найден")
    if target.id == res.owner_id:
        raise HTTPException(400, "Владелец и так имеет все права на ресурс")

    perm = db.get(ResourcePermission, (target.id, res.id))
    if perm is None:
        perm = ResourcePermission(user_id=target.id, resource_id=res.id)
        db.add(perm)
    perm.can_read, perm.can_update, perm.can_delete = data.can_read, data.can_update, data.can_delete
    db.commit()
    logger.info(
        "permission_granted",
        extra={"owner_id": user.id, "target_user_id": target.id, "resource_id": res.id,
               "can_read": data.can_read, "can_update": data.can_update, "can_delete": data.can_delete},
    )
    return {"message": "права обновлены", **data.model_dump()}


@router.get("/{resource_id}/permissions")
def list_permissions(resource_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    res = _get_resource(db, resource_id)
    _require_owner(user, res)
    return [
        {"login": p.user.login, "can_read": p.can_read, "can_update": p.can_update, "can_delete": p.can_delete}
        for p in sorted(res.permissions, key=lambda p: p.user.login)
    ]


@router.delete("/{resource_id}/permissions/{login}")
def revoke_permission(
    resource_id: int, login: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    res = _get_resource(db, resource_id)
    _require_owner(user, res)
    target = db.scalar(select(User).where(User.login == login))
    perm = db.get(ResourcePermission, (target.id, res.id)) if target else None
    if perm is None:
        raise HTTPException(404, "У этого пользователя нет выданных прав на ресурс")
    db.delete(perm)
    db.commit()
    logger.info("permission_revoked", extra={"owner_id": user.id, "target_user_id": target.id, "resource_id": res.id})
    return {"message": "права отозваны"}
