import { useState } from "react";
import { Navigate, NavLink, Route, Routes, useNavigate } from "react-router-dom";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Resources from "./pages/Resources";
import Scenario from "./pages/Scenario";

export interface Session {
  token: string;
  login: string;
}

const KEY = "lab4-session";

function loadSession(): Session | null {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as Session) : null;
  } catch {
    return null;
  }
}

export default function App() {
  const [session, setSession] = useState<Session | null>(loadSession);
  const navigate = useNavigate();

  const signIn = (s: Session) => {
    localStorage.setItem(KEY, JSON.stringify(s));
    setSession(s);
    navigate("/resources");
  };
  const signOut = () => {
    localStorage.removeItem(KEY);
    setSession(null);
    navigate("/login");
  };

  return (
    <>
      <header className="top">
        <strong className="brand">Доступ по владельцу</strong>
        <nav>
          <NavLink to="/register">Регистрация</NavLink>
          <NavLink to="/login">Вход</NavLink>
          <NavLink to="/resources">Ресурсы</NavLink>
          <NavLink to="/scenario">Сценарий</NavLink>
        </nav>
        <span className="who">
          {session ? (
            <>
              {session.login} <button className="link" onClick={signOut}>Выйти</button>
            </>
          ) : (
            "не выполнен вход"
          )}
        </span>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<Navigate to="/register" replace />} />
          <Route path="/register" element={<Register />} />
          <Route path="/login" element={<Login onLogin={signIn} />} />
          <Route path="/resources" element={session ? <Resources token={session.token} /> : <Navigate to="/login" replace />} />
          <Route path="/scenario" element={<Scenario />} />
        </Routes>
      </main>
    </>
  );
}
