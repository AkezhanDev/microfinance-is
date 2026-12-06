// The side menu: groups of links. A group shows only the items the role has.
import { ChevronDown } from "lucide-react";
import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { NavLink, useLocation } from "react-router-dom";

import type { MenuItem } from "../api/types";
import { cn } from "../lib/cn";
import { toggleGroup, useShell } from "../lib/shell";
import { GROUPS, ITEMS } from "./menuItems";

export function NavGroup({ group, items, rail, showLabel, onGo, extra }: {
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
  const linkClass = "block rounded-xl px-4 py-1.5 text-side-muted hover:bg-snow/10";
  return (
    <li className="mt-2 first:mt-0">
      {showLabel && !rail && (
        <button
          type="button"
          aria-expanded={open}
          onClick={() => toggleGroup(group.id, open)}
          className="flex min-h-10 w-full items-center justify-between rounded-xl px-4 text-xs font-semibold uppercase tracking-wide text-side-muted hover:bg-snow/10"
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
