import { FormEvent, useCallback, useEffect, useState } from "react";
import * as api from "../api";
import type { PermissionRow, ResourceMeta } from "../api";

type Status = { ok: boolean; text: string } | null;

function PermBadges({ p }: { p: api.Perms }) {
  const items: [string, boolean][] = [
    ["владелец", p.owner],
    ["чтение", p.can_read],
    ["изменение", p.can_update],
    ["удаление", p.can_delete],
  ];
  return (
    <span className="badges">
      {items.map(([name, on]) => (
        <span key={name} className={on ? "badge on" : "badge off"}>
          {on ? "✓" : "✗"} {name}
        </span>
      ))}
    </span>
  );
}

export default function Resources({ token }: { token: string }) {
  const [items, setItems] = useState<ResourceMeta[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [text, setText] = useState("");
  const [status, setStatus] = useState<Status>(null);
  const [newRes, setNewRes] = useState({ title: "", content: "" });
  const [grants, setGrants] = useState<PermissionRow[]>([]);
  const [gf, setGf] = useState({ login: "", can_read: true, can_update: false, can_delete: false });

  const selected = items.find((i) => i.id === selectedId) ?? null;

  const load = useCallback(async () => {
    try {
      setItems(await api.listResources(token));
    } catch (e) {
      setStatus({ ok: false, text: (e as api.ApiError).message });
    }
  }, [token]);

  useEffect(() => {
    void load();
  }, [load]);

  const loadGrants = useCallback(
    async (id: number) => {
      try {
        setGrants(await api.listGrants(token, id));
      } catch {
        setGrants([]);
      }
    },
    [token]
  );

  useEffect(() => {
    if (selected?.permissions.owner) void loadGrants(selected.id);
    else setGrants([]);
  }, [selected?.id, selected?.permissions.owner, loadGrants]);

  // Выполняет запрос и показывает результат: и успех, и отказ сервера (403) — это часть демонстрации.
  const run = async (label: string, fn: () => Promise<string | void>) => {
    try {
      const msg = await fn();
      setStatus({ ok: true, text: `${label}: ${msg ?? "выполнено"}` });
    } catch (e) {
      const err = e as api.ApiError;
      setStatus({ ok: false, text: `${label}: ${err.status ? `${err.status} — ` : ""}${err.message}` });
    }
  };

  const create = (e: FormEvent) =>
    run("Создание", async () => {
      e.preventDefault();
      const r = await api.createResource(token, newRes.title, newRes.content);
      setNewRes({ title: "", content: "" });
      setSelectedId(r.id);
      await load();
      return `ресурс «${r.title}» создан, вы его владелец`;
    });

  const read = () =>
    run("Чтение", async () => {
      const r = await api.getResource(token, selectedId!);
      setText(r.content);
      return "доступ разрешён";
    });
  const save = () =>
    run("Изменение", async () => {
      await api.updateResource(token, selectedId!, text);
      return "сохранено";
    });
  const remove = () =>
    run("Удаление", async () => {
      await api.deleteResource(token, selectedId!);
      setSelectedId(null);
      setText("");
      await load();
      return "ресурс удалён";
    });
  const doGrant = (e: FormEvent) =>
    run("Выдача прав", async () => {
      e.preventDefault();
      await api.grant(token, selectedId!, gf);
      await loadGrants(selectedId!);
      return `права для «${gf.login}» обновлены`;
    });
  const doRevoke = (login: string) =>
    run("Отзыв прав", async () => {
      await api.revoke(token, selectedId!, login);
      await loadGrants(selectedId!);
      return `у «${login}» права отозваны`;
    });

  return (
    <div className="cols">
      <section className="card">
        <h1>Ресурсы</h1>
        <p className="hint">Здесь видны ваши ресурсы и те, на которые владелец выдал вам права. Кнопки действий всегда активны: решение принимает сервер.</p>
        {items.length === 0 && <p className="empty">Пока ничего нет. Создайте первый ресурс ниже.</p>}
        <ul className="list">
          {items.map((r) => (
            <li key={r.id} className={r.id === selectedId ? "row sel" : "row"}>
              <button className="link title" onClick={() => { setSelectedId(r.id); setText(""); setStatus(null); }}>
                {r.title}
              </button>
              <span className="owner">владелец: {r.owner}</span>
              <PermBadges p={r.permissions} />
            </li>
          ))}
        </ul>
        <h2>Новый ресурс</h2>
        <form onSubmit={create}>
          <input placeholder="Название" value={newRes.title} onChange={(e) => setNewRes({ ...newRes, title: e.target.value })} required />
          <textarea placeholder="Содержимое" value={newRes.content} onChange={(e) => setNewRes({ ...newRes, content: e.target.value })} rows={3} />
          <button type="submit">Создать ресурс</button>
        </form>
      </section>

      <section className="card">
        {status && <p className={status.ok ? "msg ok" : "msg err"} role="status">{status.text}</p>}
        {!selected && <p className="empty">Выберите ресурс слева, чтобы прочитать, изменить, удалить или выдать права.</p>}
        {selected && (
          <>
            <h1>{selected.title}</h1>
            <textarea value={text} onChange={(e) => setText(e.target.value)} rows={6} placeholder="Нажмите «Прочитать», чтобы загрузить содержимое" />
            <div className="actions">
              <button onClick={read}>Прочитать</button>
              <button onClick={save}>Сохранить изменения</button>
              <button className="danger" onClick={remove}>Удалить</button>
            </div>

            {selected.permissions.owner && (
              <>
                <h2>Права других пользователей</h2>
                <form onSubmit={doGrant} className="grant">
                  <input placeholder="Логин пользователя" value={gf.login} onChange={(e) => setGf({ ...gf, login: e.target.value })} required />
                  <label className="chk"><input type="checkbox" checked={gf.can_read} onChange={(e) => setGf({ ...gf, can_read: e.target.checked })} /> чтение</label>
                  <label className="chk"><input type="checkbox" checked={gf.can_update} onChange={(e) => setGf({ ...gf, can_update: e.target.checked })} /> изменение</label>
                  <label className="chk"><input type="checkbox" checked={gf.can_delete} onChange={(e) => setGf({ ...gf, can_delete: e.target.checked })} /> удаление</label>
                  <button type="submit">Выдать права</button>
                </form>
                {grants.length === 0 ? (
                  <p className="empty">Права пока никому не выданы.</p>
                ) : (
                  <ul className="list">
                    {grants.map((g) => (
                      <li key={g.login} className="row">
                        <span className="owner">{g.login}</span>
                        <PermBadges p={{ owner: false, ...g }} />
                        <button className="link" onClick={() => doRevoke(g.login)}>Отозвать</button>
                      </li>
                    ))}
                  </ul>
                )}
              </>
            )}
          </>
        )}
      </section>
    </div>
  );
}
