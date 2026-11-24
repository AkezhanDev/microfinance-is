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

/** The logo: a cyan square with an M, and the name. `dark` is for a light background. */
export function Logo({ dark }: { dark?: boolean }) {
  return (
    <span className={cn("flex items-center gap-2 text-xl font-bold tracking-tight", dark ? "text-slate-900" : "text-snow")}>
      <span className="grid size-8 place-items-center rounded-[10px] bg-accent text-on-accent" aria-hidden="true">
        <svg viewBox="0 0 24 24" className="size-5" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round"><path d="M5 17V7l7 7 7-7v10" /></svg>
      </span>
      <span>Microfinance <span className={dark ? "text-brand" : "text-accent"}>IS</span></span>
    </span>
  );
}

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
      <aside className={cn("bg-side text-side-text lg:sticky lg:top-0 lg:block lg:h-screen lg:overflow-y-auto", open ? "block" : "hidden")}>
        <div className="hidden px-5 py-6 lg:block">
          <Logo />
        </div>
        <nav aria-label={t("nav.main")} className="px-4 pb-4">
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
                        "flex min-h-12 items-center gap-3 rounded-xl px-4 text-sm font-medium text-side-text",
                        isActive ? "bg-snow/15 font-semibold text-snow [&>svg]:text-accent" : "hover:bg-snow/10",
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
            <ul className="mt-3 space-y-0.5 border-t border-snow/15 pt-3 text-xs">
              <li><a className="block rounded-lg px-4 py-1.5 text-side-muted hover:bg-snow/10" href="/api/docs/" target="_blank" rel="noreferrer">{t("nav.swagger")}</a></li>
              <li><a className="block rounded-lg px-4 py-1.5 text-side-muted hover:bg-snow/10" href="/admin/" target="_blank" rel="noreferrer">{t("nav.djangoAdmin")}</a></li>
            </ul>
          )}
        </nav>
      </aside>

      <div className="flex min-w-0 flex-col">
        <header className="sticky top-0 z-30 flex flex-wrap items-center gap-2 border-b border-slate-200 bg-white/95 px-4 py-2.5 backdrop-blur sm:px-8">
          <Button
            variant="ghost"
            className="lg:hidden"
            aria-expanded={open}
            aria-label={t("nav.menu")}
            onClick={() => setOpen(!open)}
            icon={open ? <X className="size-5" aria-hidden="true" /> : <Menu className="size-5" aria-hidden="true" />}
          />
          <span className="lg:hidden"><Logo dark /></span>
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
            <Button variant="secondary" size="sm" aria-label={t("nav.logout")} className="max-sm:px-3" onClick={() => void leave()} icon={<LogOut className="size-4" aria-hidden="true" />}>
              <span className="max-sm:hidden">{t("nav.logout")}</span>
            </Button>
          </div>
        </header>
        <main id="content" className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-8">
          <Outlet />
        </main>
        <footer className="px-4 py-4 text-center text-xs text-slate-500">{t("app.footer")}</footer>
      </div>
    </div>
  );
}
