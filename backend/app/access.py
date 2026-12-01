"""Дискреционная модель доступа (DAC).

Правило решения, которое принимает backend:
  1. владелец ресурса всегда имеет права на чтение, изменение и удаление
     и только он может выдавать/отзывать права другим пользователям;
  2. остальные пользователи имеют ровно те права, которые владелец записал
     в таблицу resource_permissions (can_read / can_update / can_delete);
  3. при отсутствии записи в таблице действует запрет (default deny).
Права независимы: can_update не даёт can_read и наоборот.
"""
import logging

from fastapi import HTTPException
from sqlalchemy.orm import Session

from .models import Resource, ResourcePermission, User

logger = logging.getLogger("app.access")

_ACTION_RU = {"read": "чтение", "update": "изменение", "delete": "удаление"}


def effective_permissions(db: Session, user: User, resource: Resource) -> dict[str, bool]:
    if resource.owner_id == user.id:
        return {"owner": True, "can_read": True, "can_update": True, "can_delete": True}
    perm = db.get(ResourcePermission, (user.id, resource.id))
    return {
        "owner": False,
        "can_read": bool(perm and perm.can_read),
        "can_update": bool(perm and perm.can_update),
        "can_delete": bool(perm and perm.can_delete),
    }


def require_permission(db: Session, user: User, resource: Resource, action: str) -> None:
    """action: 'read' | 'update' | 'delete'. При отказе бросает 403."""
    allowed = effective_permissions(db, user, resource)[f"can_{action}"]
    extra = {"user_id": user.id, "resource_id": resource.id, "action": action}
    if not allowed:
        logger.info("access_denied", extra=extra)
        raise HTTPException(403, f"Доступ запрещён: у вас нет права на {_ACTION_RU[action]} этого ресурса")
    logger.info("access_granted", extra=extra)
