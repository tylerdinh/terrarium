import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource/selawik/400.css";
import "@fontsource/selawik/600.css";
import { App } from "./App";
import "./styles.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
