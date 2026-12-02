import {
  Archive, BarChart3, Banknote, Bot, Boxes, ChevronDown, FileClock, Home, LogOut, Menu, PanelLeftClose, PanelLeftOpen, PhoneCall, Search,
  ShieldQuestion, ShieldCheck, Sparkles, Upload, Users, UserSquare, Wallet, X, type LucideIcon,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";

import type { MenuItem } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { cn } from "../lib/cn";
import { toggleGroup, togglePanel, toggleRail, useShell, useWide } from "../lib/shell";
import { AssistantPanel } from "./AssistantPanel";
import { ChatPanel } from "./chat/ChatPanel";
import { clearChat } from "../lib/chatStore";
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
  airuns: { to: "/ai-runs", icon: Sparkles },
};

/** The menu in groups. A group shows only the items the role has. Rare items live in "System", closed at the start. */
const GROUPS: Array<{ id: string; label: string; items: MenuItem[]; closed?: boolean }> = [
  { id: "work", label: "nav.groupWork", items: ["dashboard", "clients", "loans", "search", "trust"] },
  { id: "payments", label: "nav.groupPayments", items: ["payments", "import", "unmatched", "collections"] },
  { id: "analytics", label: "nav.groupAnalytics", items: ["reports"] },
  { id: "system", label: "nav.groupSystem", items: ["products", "users", "audit", "backup", "airuns"], closed: true },
];

/** The logo: a cyan square with an M, and the name. `dark` is for a light background. */
export function Logo({ dark }: { dark?: boolean }) {
  return (
    <span className={cn("flex items-center gap-2 text-xl font-bold tracking-tight", dark ? "text-slate-900" : "text-snow")}>
      <img src={dark ? "/logo-mark.svg" : "/logo-mark-light.svg"} alt="" aria-hidden="true" className="size-10" />
      <span>Microfinance <span className={dark ? "text-brand" : "text-accent"}>IS</span></span>
    </span>
  );
}

/** "Dana Sarsen" -> "DS" */
function initials(name: string) {
  const letters = name.split(/\s+/).filter(Boolean).map((part) => part[0]);
  return (letters.length > 1 ? letters[0] + letters[letters.length - 1] : letters[0] ?? "?").toUpperCase();
}

function NavGroup({ group, items, rail, showLabel, onGo, extra }: {
  group: (typeof GROUPS)[number]; items: MenuItem[]; rail: boolean; showLabel: boolean; onGo: () => void; extra?: boolean;
}) {
  const { t } = useTranslation();
  const { closedGroups } = useShell();
  const { pathname } = useLocation();
  const hasActive = items.some((key) => {
    const to = ITEMS[key].to;
    return to === "/" ? pathname === "/" : pathname === to || pathname.startsWith(`${to}/`);
  });
  const stored = closedGroups[group.id];
  const closed = stored ?? group.closed ?? false; // the person's own choice wins over the default
  const open = !showLabel || rail || !closed;
  // A page of this group opened by a link or a route change opens the group once. A click on the header always wins after that.
  const lastPath = useRef<string | null>(null);
  useEffect(() => {
    const routeChanged = lastPath.current !== null && lastPath.current !== pathname;
    const firstLook = lastPath.current === null && stored === undefined; // no saved choice yet: a deep link must show its page
    lastPath.current = pathname;
    if (hasActive && closed && (routeChanged || firstLook)) toggleGroup(group.id, false);
  }, [pathname]); // eslint-disable-line react-hooks/exhaustive-deps
  const linkClass = "block rounded-lg px-4 py-1.5 text-side-muted hover:bg-snow/10";
  return (
    <li className="mt-2 first:mt-0">
      {showLabel && !rail && (
        <button
          type="button"
          aria-expanded={open}
          onClick={() => toggleGroup(group.id, open)}
          className="flex min-h-10 w-full items-center justify-between rounded-lg px-4 text-xs font-semibold uppercase tracking-wide text-side-muted hover:bg-snow/10"
        >
          {t(group.label)}
          <ChevronDown className={cn("size-4 transition-transform", !open && "-rotate-90")} aria-hidden="true" />
        </button>
      )}
      {showLabel && rail && <div className="mx-3 my-2 border-t border-snow/15" aria-hidden="true" />}
      {open && (
        <ul className="space-y-0.5">
          {items.map((key) => {
            const { to, icon: Icon } = ITEMS[key];
            return (
              <li key={key}>
                <NavLink
                  to={to}
                  end={key === "dashboard" || key === "payments"}
                  onClick={onGo}
                  title={rail ? t(`nav.${key}`) : undefined}
                  className={({ isActive }) =>
                    cn(
                      "flex min-h-12 items-center gap-3 rounded-xl px-4 text-sm font-medium text-side-text",
                      rail && "justify-center px-0",
                      isActive ? "bg-snow/20 font-semibold text-snow shadow-[inset_3px_0_0_var(--color-accent)] [&>svg]:text-accent" : "hover:bg-snow/10",
                    )
                  }
                >
                  <Icon className="size-5 shrink-0" aria-hidden="true" />
                  <span className={cn(rail && "sr-only")}>{t(`nav.${key}`)}</span>
                </NavLink>
              </li>
            );
          })}
          {extra && (
            <>
              <li><a className={cn(linkClass, rail && "sr-only")} href="/api/docs/" target="_blank" rel="noreferrer">{t("nav.swagger")}</a></li>
              <li><a className={cn(linkClass, rail && "sr-only")} href="/admin/" target="_blank" rel="noreferrer">{t("nav.djangoAdmin")}</a></li>
            </>
          )}
        </ul>
      )}
    </li>
  );
}

export function Layout() {
  const { t } = useTranslation();
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const { rail: railChosen, panel } = useShell();
  const wide = useWide();
  const rail = railChosen || (wide && panel); // a docked panel folds the menu into a rail, and it comes back when the panel closes

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) && event.key === "/") {
        event.preventDefault();
        togglePanel();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  if (!user) return null;

  async function leave() {
    clearChat(); // the conversation must not be seen by the next person on this browser
    await logout();
    navigate("/login");
  }

  const groups = GROUPS.map((g) => ({ group: g, items: g.items.filter((k) => user.menu.includes(k)) })).filter((g) => g.items.length > 0 || (g.group.id === "system" && user.role === "admin"));
  const showLabels = groups.filter((g) => g.group.id !== "work").length > 0;

  return (
    <div className="flex min-h-screen">
      <a href="#content" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-white focus:p-3">
        {t("app.skip")}
      </a>
      <aside
        data-rail={rail}
        className={cn(
          "group/side z-50 w-72 shrink-0 overflow-y-auto bg-side text-side-text max-lg:fixed max-lg:inset-y-0 max-lg:left-0 lg:sticky lg:top-0 lg:block lg:h-screen",
          rail ? "lg:w-16" : "lg:w-60",
          open ? "block" : "hidden",
        )}
      >
        <div className={cn("hidden px-5 py-6 lg:block", rail && "px-3")}>
          {rail ? <img src="/logo-mark-light.svg" alt="Microfinance IS" className="size-10" /> : <Logo />}
        </div>
        <nav aria-label={t("nav.main")} className={cn("px-4 pb-4 max-lg:pt-4", rail && "px-2")}>
          <ul>
            {groups.map(({ group, items }) => (
              <NavGroup key={group.id} group={group} items={items} rail={rail} showLabel={showLabels} onGo={() => setOpen(false)} extra={group.id === "system" && user.role === "admin"} />
            ))}
          </ul>
        </nav>
        <button
          type="button"
          onClick={toggleRail}
          disabled={wide && panel}
          aria-label={rail ? t("nav.expand") : t("nav.collapse")}
          title={rail ? t("nav.expand") : t("nav.collapse")}
          className={cn("mx-4 mb-4 hidden min-h-10 items-center gap-2 rounded-lg px-3 text-xs text-side-muted enabled:hover:bg-snow/10 disabled:opacity-60 lg:flex", rail && "mx-2 justify-center")}
        >
          {rail ? <PanelLeftOpen className="size-5" aria-hidden="true" /> : <PanelLeftClose className="size-5" aria-hidden="true" />}
          <span className={cn(rail && "sr-only")}>{t("nav.collapse")}</span>
        </button>
      </aside>
      {open && <button type="button" aria-label={t("nav.menu")} className="fixed inset-0 z-40 bg-slate-950/40 lg:hidden" onClick={() => setOpen(false)} />}

      <div className="flex min-w-0 flex-1 flex-col">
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
            <Button
              variant="ghost"
              size="sm"
              aria-pressed={panel}
              aria-label={panel ? t("assistant.close") : t("assistant.open")}
              title={`${panel ? t("assistant.close") : t("assistant.open")} (${t("assistant.hotkey")})`}
              data-testid="assistant-toggle"
              onClick={togglePanel}
              icon={<Bot className={cn("size-5", panel && "text-ai")} aria-hidden="true" />}
            />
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
      <AssistantPanel><ChatPanel /></AssistantPanel>
    </div>
  );
}
