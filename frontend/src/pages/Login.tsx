import { FormEvent, useState } from "react";
import * as api from "../api";
import type { Session } from "../App";

export default function Login({ onLogin }: { onLogin: (s: Session) => void }) {
  const [form, setForm] = useState({ login: "", password: "" });
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const r = await api.login(form.login, form.password);
      onLogin({ token: r.access_token, login: form.login });
    } catch (err) {
      setError((err as api.ApiError).message);
    }
  };

  return (
    <section className="card narrow">
      <h1>Вход</h1>
      <form onSubmit={submit}>
        <label>
          Логин
          <input value={form.login} onChange={(e) => setForm({ ...form, login: e.target.value })} autoComplete="username" required />
        </label>
        <label>
          Пароль
          <input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} autoComplete="current-password" required />
        </label>
        <button type="submit">Войти</button>
      </form>
      {error && <p className="msg err" role="alert">{error}</p>}
    </section>
  );
}
