
import { createRoot } from "react-dom/client";
import { Toaster } from "sonner";
import App from "./app/App.tsx";
import "./styles/index.css";

createRoot(document.getElementById("root")!).render(
  <>
    <App />
    <Toaster
      position="top-right"
      richColors
      closeButton
      duration={4500}
      toastOptions={{ style: { fontFamily: "'Inter', sans-serif" } }}
    />
  </>
);