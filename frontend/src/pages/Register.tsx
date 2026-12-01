import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import * as api from "../api";

type State =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "ok"; message: string }
  | { kind: "error"; message: string; errors?: api.FieldError[] };

export default function Register() {
  const [form, setForm] = useState({ login: "", password: "" });
  const [state, setState] = useState<State>({ kind: "idle" });

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setState({ kind: "loading" });
    try {
      const r = await api.register(form.login, form.password);
      setState({ kind: "ok", message: r.message });
      setForm({ login: "", password: "" });
    } catch (err) {
      const e2 = err as api.ApiError;
      setState({ kind: "error", message: e2.message, errors: e2.errors });
    }
  };

  return (
    <section className="card narrow">
      <h1>Регистрация</h1>
      <form onSubmit={submit}>
        <label>
          Логин
          <input value={form.login} onChange={(e) => setForm({ ...form, login: e.target.value })} autoComplete="username" required />
          <small>3–32 символа: латиница, цифры, «.», «_», «-»</small>
        </label>
        <label>
          Пароль
          <input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} autoComplete="new-password" required />
          <small>Минимум 8 символов: заглавная и строчная буквы, цифра, спецсимвол</small>
        </label>
        <button type="submit" disabled={state.kind === "loading"}>
          {state.kind === "loading" ? "Создаём…" : "Зарегистрироваться"}
        </button>
      </form>

      {state.kind === "ok" && (
        <p className="msg ok" role="status">
          Готово, пользователь создан (ответ сервера: «{state.message}»). <Link to="/login">Перейти ко входу</Link>
        </p>
      )}
      {state.kind === "error" && (
        <div className="msg err" role="alert">
          <p>{state.errors ? "Проверьте поля формы:" : state.message}</p>
          {state.errors && (
            <ul>
              {state.errors.map((er, i) => (
                <li key={i}>
                  <b>{er.field}</b>: {er.message}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  );
}
