import { Bot, X } from "lucide-react";
import { useEffect, useRef, type ReactNode } from "react";
import { useTranslation } from "react-i18next";

import { setPanel, useShell } from "../lib/shell";
import { Button } from "./Button";

/** The assistant panel on the right: docked (380 px) on a wide screen, over the page below 1280 px, full screen on a phone. */
export function AssistantPanel({ children }: { children?: ReactNode }) {
  const { t } = useTranslation();
  const { panel } = useShell();
  const ref = useRef<HTMLElement>(null);

  useEffect(() => {
    if (panel) ref.current?.focus({ preventScroll: true });
  }, [panel]);

  if (!panel) return null;
  return (
    <aside
      ref={ref}
      tabIndex={-1}
      aria-label={t("assistant.title")}
      data-testid="assistant-panel"
      onKeyDown={(event) => {
        if (event.key === "Escape") setPanel(false);
      }}
      className="fixed inset-y-0 right-0 z-50 flex w-[380px] max-w-full flex-col border-l border-slate-200 bg-white shadow-2xl outline-none max-sm:w-full xl:sticky xl:top-0 xl:z-20 xl:h-screen xl:shrink-0 xl:shadow-none"
    >
      <header className="flex items-center gap-2 border-b border-slate-200 px-4 py-3">
        <Bot className="size-5 text-ai" aria-hidden="true" />
        <h2 className="flex-1 text-base font-semibold text-slate-900">{t("assistant.title")}</h2>
        <Button variant="ghost" size="sm" aria-label={t("assistant.close")} title={t("assistant.close")} onClick={() => setPanel(false)} icon={<X className="size-5" aria-hidden="true" />} />
      </header>
      <div className="min-h-0 flex-1">{children}</div>
    </aside>
  );
}
