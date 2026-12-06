// What the side menu holds: one link per menu item, and the groups they live in.
import {
  Archive, BarChart3, Banknote, Boxes, FileClock, Home, PhoneCall, Search,
  ShieldQuestion, ShieldCheck, Sparkles, Upload, Users, UserSquare, Wallet, type LucideIcon,
} from "lucide-react";

import type { MenuItem } from "../api/types";

export const ITEMS: Record<MenuItem, { to: string; icon: LucideIcon }> = {
  dashboard: { to: "/", icon: Home },
  clients: { to: "/clients", icon: UserSquare },
  loans: { to: "/loans", icon: Banknote },
  payments: { to: "/payments", icon: Wallet },
  import: { to: "/payments/import", icon: Upload },
  unmatched: { to: "/payments/unmatched", icon: ShieldQuestion },
  collections: { to: "/collections", icon: PhoneCall },
  search: { to: "/search", icon: Search },
  reports: { to: "/reports", icon: BarChart3 },
  backup: { to: "/backup", icon: Archive },
  audit: { to: "/audit", icon: FileClock },
  users: { to: "/users", icon: Users },
  products: { to: "/products", icon: Boxes },
  trust: { to: "/trust", icon: ShieldCheck },
  airuns: { to: "/ai-runs", icon: Sparkles },
};

/** The menu in groups. A group shows only the items the role has. Rare items live in "System", closed at the start. */
export const GROUPS: Array<{ id: string; label: string; items: MenuItem[]; closed?: boolean }> = [
  { id: "work", label: "nav.groupWork", items: ["dashboard", "clients", "loans", "search", "trust"] },
  { id: "payments", label: "nav.groupPayments", items: ["payments", "import", "unmatched", "collections"] },
  { id: "analytics", label: "nav.groupAnalytics", items: ["reports"] },
  { id: "system", label: "nav.groupSystem", items: ["products", "users", "audit", "backup", "airuns"], closed: true },
];
