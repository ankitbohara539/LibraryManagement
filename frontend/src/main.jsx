import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { App } from "./App";
import "./index.css";

function Root() {
  const [session, setSessionState] = useState(() => JSON.parse(localStorage.getItem("cardCatalogSession") || "null"));
  const setSession = (value) => {
    setSessionState(value);
    if (value) localStorage.setItem("cardCatalogSession", JSON.stringify(value));
    else localStorage.removeItem("cardCatalogSession");
  };
  useEffect(() => {}, [session]);
  return <BrowserRouter><App session={session} setSession={setSession} /></BrowserRouter>;
}

createRoot(document.getElementById("root")).render(<Root />);
