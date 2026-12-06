import { Bot, LogOut, Menu, PanelLeftClose, PanelLeftOpen, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Outlet, useNavigate } from "react-router-dom";

import { useAuth } from "../auth/AuthContext";
import { cn } from "../lib/cn";
import { togglePanel, toggleRail, useShell, useWide } from "../lib/shell";
import { AssistantPanel } from "./AssistantPanel";
import { ChatPanel } from "./chat/ChatPanel";
import { clearChat } from "../lib/chatStore";
import { Button } from "./Button";
import { ThemeSwitch } from "../theme/ThemeSwitch";
import { LanguageSwitch } from "./LanguageSwitch";
import { GROUPS } from "./menuItems";
import { NavGroup } from "./NavGroup";

/** The logo: a cyan square with an M, and the name. `dark` is for a light background. */
export function Logo({ dark, compact }: { dark?: boolean; compact?: boolean }) {
  return (
    <span className={cn("flex items-center gap-2 text-xl font-bold tracking-tight", dark ? "text-slate-900" : "text-snow")}>
      {dark ? (
        <>
          {/* the white top bar: the blue mark; in the dark theme the bar is dark blue too, so the light mark is shown */}
          <img src="/logo-mark.svg" alt="" aria-hidden="true" className={cn("only-light-theme", compact ? "size-9" : "size-10")} />
          <img src="/logo-mark-light.svg" alt="" aria-hidden="true" className={cn("only-dark-theme", compact ? "size-9" : "size-10")} />
        </>
      ) : (
        <img src="/logo-mark-light.svg" alt="" aria-hidden="true" className={compact ? "size-9" : "size-10"} />
      )}
      {/* compact: on a phone only the mark is shown, the name stays for screen readers */}
      <span className={cn(compact && "max-sm:sr-only")}>Microfinance <span className={dark ? "text-brand" : "text-accent"}>IS</span></span>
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
  const side = useRef<HTMLElement>(null);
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

  // The mobile menu: focus moves into it when it opens, and Esc closes it.
  useEffect(() => {
    if (!open) return;
    side.current?.querySelector<HTMLElement>("a, button")?.focus();
    function onEsc(event: KeyboardEvent) {
      if (event.key !== "Escape") return;
      setOpen(false);
      document.querySelector<HTMLElement>("[data-testid='menu-toggle']")?.focus(); // back to the button that opened it
    }
    window.addEventListener("keydown", onEsc);
    return () => window.removeEventListener("keydown", onEsc);
  }, [open]);

  if (!user) return null;

  function closeAfterLink() {
    if (!open) return;
    setOpen(false);
    setTimeout(() => document.getElementById("content")?.focus(), 0); // the menu is gone: the focus goes to the new page
  }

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
        ref={side}
        data-side-menu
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
              <NavGroup key={group.id} group={group} items={items} rail={rail} showLabel={showLabels} onGo={closeAfterLink} extra={group.id === "system" && user.role === "admin"} />
            ))}
          </ul>
        </nav>
        {/* Below 1024 px the language and theme switches live in this menu, so the top bar fits in one row. */}
        {open && (
          <div className="flex flex-wrap gap-2 px-4 pb-6 lg:hidden" data-testid="menu-settings">
            <LanguageSwitch />
            <ThemeSwitch />
          </div>
        )}
        <button
          type="button"
          onClick={toggleRail}
          disabled={wide && panel}
          aria-label={rail ? t("nav.expand") : t("nav.collapse")}
          title={rail ? t("nav.expand") : t("nav.collapse")}
          className={cn("mx-4 mb-4 hidden min-h-10 items-center gap-2 rounded-xl px-3 text-xs text-side-muted enabled:hover:bg-snow/10 disabled:opacity-60 lg:flex", rail && "mx-2 justify-center")}
        >
          {rail ? <PanelLeftOpen className="size-5" aria-hidden="true" /> : <PanelLeftClose className="size-5" aria-hidden="true" />}
          <span className={cn(rail && "sr-only")}>{t("nav.collapse")}</span>
        </button>
      </aside>
      {open && <button type="button" aria-label={t("nav.menu")} className="fixed inset-0 z-40 bg-slate-950/40 lg:hidden" onClick={() => setOpen(false)} />}

      {/* While the mobile menu is open the page behind it is inert: Tab stays in the menu, a screen reader reads only the menu. */}
      <div className="flex min-w-0 flex-1 flex-col" inert={open || undefined}>
        <header className="sticky top-0 z-30 flex items-center gap-2 border-b border-slate-200 bg-white/95 px-4 py-2 backdrop-blur sm:px-8">
          <Button
            variant="ghost"
            className="min-w-11 px-0 lg:hidden"
            aria-expanded={open}
            aria-label={t("nav.menu")}
            data-testid="menu-toggle"
            onClick={() => setOpen(!open)}
            icon={open ? <X className="size-5" aria-hidden="true" /> : <Menu className="size-5" aria-hidden="true" />}
          />
          <span className="min-w-0 lg:hidden"><Logo dark compact /></span>
          <div className="ml-auto flex shrink-0 items-center gap-2 lg:gap-3">
            <Button
              variant="ghost"
              size="sm"
              className="min-h-11 min-w-11 px-0"
              aria-pressed={panel}
              aria-label={panel ? t("assistant.close") : t("assistant.open")}
              title={`${panel ? t("assistant.close") : t("assistant.open")} (${t("assistant.hotkey")})`}
              data-testid="assistant-toggle"
              onClick={togglePanel}
              icon={<Bot className={cn("size-5", panel && "text-ai")} aria-hidden="true" />}
            />
            {/* On a small screen these two are in the menu (see the aside above). */}
            <div className="hidden items-center gap-3 lg:flex">
              <LanguageSwitch />
              <ThemeSwitch />
            </div>
            {/* The name opens "My account". On a small screen only the round button with the initials is shown. */}
            <Link
              to="/account"
              aria-label={t("account.open")}
              className="inline-flex size-11 items-center justify-center rounded-full bg-accent text-xs font-semibold text-on-accent lg:hidden"
              data-testid="account-initials"
            >
              {initials(user.display_name)}
            </Link>
            {/* A long role name (Kazakh collector) must not push "Log out" off the screen at 1024 px: cut it, the full text is in the title. */}
            <Link to="/account" title={`${user.display_name} · ${t(`role.${user.role}`)}`}
              className="hidden max-w-[14rem] truncate text-sm text-slate-700 underline-offset-2 hover:underline lg:inline xl:max-w-md" data-testid="whoami">
              {user.display_name} · {t(`role.${user.role}`)}
            </Link>
            <Button variant="secondary" size="sm" aria-label={t("nav.logout")} className="min-h-11 max-lg:min-w-11 max-lg:px-0" onClick={() => void leave()} icon={<LogOut className="size-4" aria-hidden="true" />}>
              <span className="max-lg:hidden">{t("nav.logout")}</span>
            </Button>
          </div>
        </header>
        <main id="content" tabIndex={-1} className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-8">
          <Outlet />
        </main>
        <footer className="px-4 py-4 text-center text-xs text-slate-500">{t("app.footer")}</footer>
      </div>
      <AssistantPanel><ChatPanel /></AssistantPanel>
    </div>
  );
}
