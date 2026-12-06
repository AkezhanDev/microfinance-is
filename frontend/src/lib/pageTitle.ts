// One title per page, so the browser tab, the history and a screen reader say where the person is.
import { useEffect, useSyncExternalStore } from "react";
import { useTranslation } from "react-i18next";
import { matchPath, useLocation } from "react-router-dom";

/** Route pattern -> i18n key of the page name. The first match wins. */
const TITLES: [string, string][] = [
  ["/", "nav.dashboard"], ["/login", "pageTitle.login"], ["/account", "nav.account"], ["/trust", "nav.trust"],
  ["/mock-bank/:code", "pageTitle.mockBank"], ["/clients", "nav.clients"], ["/clients/new", "pageTitle.clientNew"],
  ["/clients/:id/edit", "pageTitle.clientEdit"], ["/clients/:id", "pageTitle.client"], ["/users", "nav.users"],
  ["/loans", "nav.loans"], ["/loans/new", "pageTitle.loanNew"], ["/loans/:id", "pageTitle.loan"], ["/payments", "nav.payments"],
  ["/payments/import", "nav.import"], ["/payments/unmatched", "nav.unmatched"], ["/ai-runs", "nav.airuns"],
  ["/collections", "nav.collections"], ["/search", "nav.search"], ["/reports", "nav.reports"], ["/backup", "nav.backup"],
  ["/audit", "nav.audit"], ["/products", "nav.products"],
];

export function titleKey(pathname: string): string {
  return TITLES.find(([pattern]) => matchPath({ path: pattern, end: true }, pathname))?.[1] ?? "pageTitle.notFound";
}

// The 404 and 403 views say "Not found" / "No access" in the tab, whatever the address is.
let override: string | null = null;
const listeners = new Set<() => void>();
function setOverride(key: string | null) {
  override = key;
  listeners.forEach((listener) => listener());
}
function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** Used by an error view: while it is on screen, the tab shows this title. */
export function useTitleOverride(key: string) {
  useEffect(() => {
    setOverride(key);
    return () => setOverride(null);
  }, [key]);
}

/** Sets document.title to "Page name · Microfinance IS" and follows the language. */
export function usePageTitle() {
  const { t, i18n } = useTranslation();
  const { pathname } = useLocation();
  const forced = useSyncExternalStore(subscribe, () => override);
  useEffect(() => {
    document.title = `${t(forced ?? titleKey(pathname))} · ${t("app.name")}`;
  }, [pathname, forced, t, i18n.language]);
}
