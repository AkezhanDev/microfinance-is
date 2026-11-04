// Route guards. The server checks the role too; the guards only keep people out of pages they cannot use.
import { Navigate, Outlet, useLocation } from "react-router-dom";

import type { MenuItem } from "../api/types";
import { ForbiddenView } from "../components/ErrorViews";
import { Loading } from "../components/States";
import { useAuth } from "./AuthContext";

export function RequireAuth() {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Loading />;
  if (!user) return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  return <Outlet />;
}

/** Only roles that have this menu item may open the pages inside. */
export function RequireMenu({ item }: { item: MenuItem }) {
  const { can } = useAuth();
  return can(item) ? <Outlet /> : <ForbiddenView />;
}

/** For pages that are not in the menu: "new loan" and "new client". */
export function RequireFlag({ flag }: { flag: "can_new_loan" | "can_new_client" }) {
  const { user } = useAuth();
  return user?.[flag] ? <Outlet /> : <ForbiddenView />;
}
