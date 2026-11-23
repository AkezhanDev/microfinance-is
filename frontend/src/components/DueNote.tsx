import { AlertTriangle, BellRing, CalendarClock } from "lucide-react";
import { useTranslation } from "react-i18next";

import { cn } from "../lib/cn";

/** "Next payment in 5 days" / "Due today" / "Overdue by 3 days". An icon and the words, so colour is never the only signal. */
export function DueNote({ days, className }: { days: number | null | undefined; className?: string }) {
  const { t } = useTranslation();
  if (days === null || days === undefined) return null;
  const state = days < 0 ? "late" : days === 0 ? "today" : "later";
  const Icon = state === "late" ? AlertTriangle : state === "today" ? BellRing : CalendarClock;
  const text = state === "late" ? t("portal.due.late", { count: -days }) : state === "today" ? t("portal.due.today") : t("portal.due.in", { count: days });
  return (
    <p
      data-testid="due-note"
      data-state={state}
      className={cn(
        "flex items-center gap-1.5 text-sm",
        state === "late" && "font-semibold text-red-800",
        state === "today" && "font-semibold text-amber-900",
        state === "later" && "text-slate-700",
        className,
      )}
    >
      <Icon className="size-4 shrink-0" aria-hidden="true" />
      {text}
    </p>
  );
}
