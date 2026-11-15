import {
  Archive, BarChart3, Banknote, Boxes, FileClock, Home, LogOut, Menu, PhoneCall, Search, ShieldQuestion,
  ShieldCheck, Upload, Users, UserSquare, Wallet, X, type LucideIcon,
} from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";

import type { MenuItem } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { cn } from "../lib/cn";
import { Button } from "./Button";
import { ThemeSwitch } from "../theme/ThemeSwitch";
import { LanguageSwitch } from "./LanguageSwitch";

const ITEMS: Record<MenuItem, { to: string; icon: LucideIcon }> = {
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
};

/** "Dana Sarsen" -> "DS" */
function initials(name: string) {
  const letters = name.split(/\s+/).filter(Boolean).map((part) => part[0]);
  return (letters.length > 1 ? letters[0] + letters[letters.length - 1] : letters[0] ?? "?").toUpperCase();
}

export function Layout() {
  const { t } = useTranslation();
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  if (!user) return null;

  async function leave() {
    await logout();
    navigate("/login");
  }

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[15rem_minmax(0,1fr)]">
      <a href="#content" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-white focus:p-3">
        {t("app.skip")}
      </a>
      <aside className={cn("border-slate-200 bg-white lg:sticky lg:top-0 lg:block lg:h-screen lg:overflow-y-auto lg:border-r", open ? "block" : "hidden")}>
        <div className="hidden px-5 py-5 text-lg font-bold tracking-tight text-teal-800 lg:block">
          Microfinance <span className="text-slate-900">IS</span>
        </div>
        <nav aria-label={t("nav.main")} className="px-3 pb-4">
          <ul className="space-y-0.5">
            {user.menu.map((key) => {
              const { to, icon: Icon } = ITEMS[key];
              return (
                <li key={key}>
                  <NavLink
                    to={to}
                    end={key === "dashboard" || key === "payments"}
                    onClick={() => setOpen(false)}
                    className={({ isActive }) =>
                      cn(
                        "flex min-h-10 items-center gap-3 rounded-md px-3 text-sm font-medium",
                        isActive ? "bg-teal-50 text-teal-900" : "text-slate-700 hover:bg-slate-100",
                      )
                    }
                  >
                    <Icon className="size-4 shrink-0" aria-hidden="true" />
                    {t(`nav.${key}`)}
                  </NavLink>
                </li>
              );
            })}
          </ul>
          {user.role === "admin" && (
            <ul className="mt-3 space-y-0.5 border-t border-slate-200 pt-3 text-xs">
              <li><a className="block rounded-md px-3 py-1.5 text-slate-600 hover:bg-slate-100" href="/api/docs/" target="_blank" rel="noreferrer">{t("nav.swagger")}</a></li>
              <li><a className="block rounded-md px-3 py-1.5 text-slate-600 hover:bg-slate-100" href="/admin/" target="_blank" rel="noreferrer">{t("nav.djangoAdmin")}</a></li>
            </ul>
          )}
        </nav>
      </aside>

      <div className="flex min-w-0 flex-col">
        <header className="sticky top-0 z-30 flex flex-wrap items-center gap-2 border-b border-slate-200 bg-white/95 px-4 py-2 backdrop-blur">
          <Button
            variant="ghost"
            className="lg:hidden"
            aria-expanded={open}
            aria-label={t("nav.menu")}
            onClick={() => setOpen(!open)}
            icon={open ? <X className="size-5" aria-hidden="true" /> : <Menu className="size-5" aria-hidden="true" />}
          />
          <span className="font-bold text-teal-800 lg:hidden">Microfinance IS</span>
          <div className="ml-auto flex flex-wrap items-center gap-3">
            <LanguageSwitch />
            <ThemeSwitch />
            {/* The name opens "My account". On a small screen only the round button with the initials is shown. */}
            <Link
              to="/account"
              aria-label={t("account.open")}
              className="inline-flex size-9 items-center justify-center rounded-full bg-accent text-xs font-semibold text-on-accent sm:hidden"
              data-testid="account-initials"
            >
              {initials(user.display_name)}
            </Link>
            <Link to="/account" className="hidden text-sm text-slate-700 underline-offset-2 hover:underline sm:inline" data-testid="whoami">
              {user.display_name} · {t(`role.${user.role}`)}
            </Link>
            <Button variant="secondary" size="sm" onClick={() => void leave()} icon={<LogOut className="size-4" aria-hidden="true" />}>
              {t("nav.logout")}
            </Button>
          </div>
        </header>
        <main id="content" className="mx-auto w-full max-w-6xl flex-1 px-4 py-6">
          <Outlet />
        </main>
        <footer className="px-4 py-4 text-center text-xs text-slate-500">{t("app.footer")}</footer>
      </div>
    </div>
  );
}
