import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import "@fontsource/oswald/cyrillic-600.css";
import "@fontsource/oswald/latin-600.css";
import "@fontsource/fira-sans/cyrillic-400.css";
import "@fontsource/fira-sans/latin-400.css";
import "@fontsource/fira-sans/cyrillic-600.css";
import "@fontsource/fira-sans/latin-600.css";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </React.StrictMode>
);
