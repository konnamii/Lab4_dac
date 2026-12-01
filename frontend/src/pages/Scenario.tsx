import { useState } from "react";
import * as api from "../api";

interface Step {
  title: string;
  expected: number;
  actual: number;
  note: string;
}

const PASSWORD = "Str0ng!Pass";

async function status(fn: () => Promise<unknown>): Promise<number> {
  try {
    await fn();
    return 200;
  } catch (e) {
    return (e as api.ApiError).status;
  }
}

export default function Scenario() {
  const [steps, setSteps] = useState<Step[]>([]);
  const [running, setRunning] = useState(false);
  const [fatal, setFatal] = useState<string | null>(null);

  const run = async () => {
    setRunning(true);
    setFatal(null);
    setSteps([]);
    const out: Step[] = [];
    const add = async (title: string, expected: number, note: string, fn: () => Promise<unknown>) => {
      const actual = await status(fn);
      out.push({ title, expected, actual, note });
      setSteps([...out]);
    };

    const sfx = Math.random().toString(36).slice(2, 7);
    const [alice, bob, carol] = [`alice_${sfx}`, `bob_${sfx}`, `carol_${sfx}`];

    try {
      for (const u of [alice, bob, carol]) await api.register(u, PASSWORD);
      const [ta, tb, tc] = (await Promise.all([alice, bob, carol].map((u) => api.login(u, PASSWORD)))).map((r) => r.access_token);
      const res = await api.createResource(ta, "Отчёт владельца", "Текст, который видят только допущенные.");

      await add("Bob читает чужой ресурс, права ему не выдавали", 403, "отказ: прав нет", () => api.getResource(tb, res.id));
      await add("Alice (владелец) выдаёт Bob право на чтение", 200, "владелец может выдавать права", () =>
        api.grant(ta, res.id, { login: bob, can_read: true, can_update: false, can_delete: false })
      );
      await add("Bob читает ресурс", 200, "право на чтение есть", () => api.getResource(tb, res.id));
      await add("Carol читает ресурс, права ей не выдавали", 403, "отказ: прав нет", () => api.getResource(tc, res.id));
      await add("Bob пытается изменить ресурс", 403, "есть только право на чтение", () => api.updateResource(tb, res.id, "взлом"));
      await add("Bob пытается выдать права Carol", 403, "выдавать права может только владелец", () =>
        api.grant(tb, res.id, { login: carol, can_read: true, can_update: false, can_delete: false })
      );
      await add("Alice выдаёт Bob право на изменение", 200, "права обновлены", () =>
        api.grant(ta, res.id, { login: bob, can_read: true, can_update: true, can_delete: false })
      );
      await add("Bob изменяет ресурс", 200, "право на изменение есть", () => api.updateResource(tb, res.id, "правка Bob"));
      await add("Bob пытается удалить ресурс", 403, "права на удаление нет", () => api.deleteResource(tb, res.id));
      await add("Alice отзывает права Bob", 200, "права отозваны", () => api.revoke(ta, res.id, bob));
      await add("Bob снова читает ресурс", 403, "после отзыва доступ закрыт", () => api.getResource(tb, res.id));
    } catch (e) {
      setFatal((e as api.ApiError).message);
    }
    setRunning(false);
  };

  const passed = steps.filter((s) => s.expected === s.actual).length;

  return (
    <section className="card">
      <h1>Сценарий дискреционной модели</h1>
      <p className="hint">
        Создаёт трёх новых пользователей (alice — владелец, bob — получает права, carol — без прав) и по шагам проверяет решения сервера.
      </p>
      <button onClick={run} disabled={running}>{running ? "Выполняется…" : "Запустить сценарий"}</button>
      {fatal && <p className="msg err" role="alert">Сценарий остановлен: {fatal}</p>}
      {steps.length > 0 && (
        <>
          <table>
            <thead>
              <tr><th>Шаг</th><th>Ожидается</th><th>Ответ сервера</th><th>Пояснение</th></tr>
            </thead>
            <tbody>
              {steps.map((s, i) => {
                const ok = s.expected === s.actual;
                return (
                  <tr key={i} className={ok ? "pass" : "fail"}>
                    <td>{s.title}</td>
                    <td>{s.expected === 200 ? "разрешено (200)" : "отказ (403)"}</td>
                    <td>{s.actual === 200 ? "разрешено (200)" : `код ${s.actual}`} {ok ? "✓" : "✗"}</td>
                    <td>{s.note}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <p className="hint">Совпало с ожиданием: {passed} из {steps.length}</p>
        </>
      )}
    </section>
  );
}
