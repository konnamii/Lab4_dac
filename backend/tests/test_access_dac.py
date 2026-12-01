"""Дискреционная модель доступа: владелец выдаёт права, остальным — отказ."""


def _create(client, headers, title="Секретный отчёт", content="текст"):
    r = client.post("/api/resources", json={"title": title, "content": content}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _grant(client, headers, rid, login, **perms):
    return client.post(f"/api/resources/{rid}/permissions", json={"login": login, **perms}, headers=headers)


def test_allowed_access_after_grant(client, make_user):
    alice, bob = make_user("alice"), make_user("bobby")
    rid = _create(client, alice, content="для Боба")

    assert _grant(client, alice, rid, "bobby", can_read=True).status_code == 200
    r = client.get(f"/api/resources/{rid}", headers=bob)
    assert r.status_code == 200
    assert r.json()["content"] == "для Боба"


def test_denied_access_without_permission(client, make_user):
    alice, carol = make_user("alice"), make_user("carol")
    rid = _create(client, alice)

    r = client.get(f"/api/resources/{rid}", headers=carol)
    assert r.status_code == 403
    assert "запрещён" in r.json()["message"]


def test_only_owner_can_grant(client, make_user):
    alice, bob, carol = make_user("alice"), make_user("bobby"), make_user("carol")
    rid = _create(client, alice)
    _grant(client, alice, rid, "bobby", can_read=True, can_update=True, can_delete=True)

    # даже имея все права, Боб не может раздавать права дальше
    assert _grant(client, bob, rid, "carol", can_read=True).status_code == 403
    assert client.get(f"/api/resources/{rid}", headers=carol).status_code == 403


def test_update_and_delete_require_own_permission(client, make_user):
    alice, bob = make_user("alice"), make_user("bobby")
    rid = _create(client, alice)
    _grant(client, alice, rid, "bobby", can_read=True)

    assert client.put(f"/api/resources/{rid}", json={"content": "x"}, headers=bob).status_code == 403
    assert client.delete(f"/api/resources/{rid}", headers=bob).status_code == 403

    _grant(client, alice, rid, "bobby", can_read=True, can_update=True)
    r = client.put(f"/api/resources/{rid}", json={"content": "новое"}, headers=bob)
    assert r.status_code == 200 and r.json()["content"] == "новое"
    assert client.delete(f"/api/resources/{rid}", headers=bob).status_code == 403

    assert client.delete(f"/api/resources/{rid}", headers=alice).status_code == 200
    assert client.get(f"/api/resources/{rid}", headers=alice).status_code == 404


def test_revoke_removes_access(client, make_user):
    alice, bob = make_user("alice"), make_user("bobby")
    rid = _create(client, alice)
    _grant(client, alice, rid, "bobby", can_read=True)
    assert client.get(f"/api/resources/{rid}", headers=bob).status_code == 200

    assert client.delete(f"/api/resources/{rid}/permissions/bobby", headers=alice).status_code == 200
    assert client.get(f"/api/resources/{rid}", headers=bob).status_code == 403


def test_list_shows_only_own_and_shared(client, make_user):
    alice, bob = make_user("alice"), make_user("bobby")
    shared, private = _create(client, alice, "общий"), _create(client, alice, "личный")
    _grant(client, alice, shared, "bobby", can_read=True)

    ids = [r["id"] for r in client.get("/api/resources", headers=bob).json()]
    assert ids == [shared] and private not in ids


def test_requires_authentication(client):
    assert client.get("/api/resources").status_code == 401
