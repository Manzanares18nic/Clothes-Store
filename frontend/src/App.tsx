import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import {
  AdminLoginPage,
  RecuperarPasswordPage,
  RestablecerPasswordPage,
} from "./features/admin/AuthPages";
import { AdminPanelPage } from "./features/admin/AdminPanelPage";
import { CatalogoPage } from "./features/catalogo/CatalogoPage";

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<CatalogoPage />} />
        <Route path="/admin/login" element={<AdminLoginPage />} />
        <Route path="/admin/recuperar" element={<RecuperarPasswordPage />} />
        <Route
          path="/admin/restablecer"
          element={<RestablecerPasswordPage />}
        />
        <Route path="/admin" element={<AdminPanelPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
