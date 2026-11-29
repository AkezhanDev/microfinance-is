import { AlertTriangle, Check, X, type LucideIcon } from "lucide-react";
import { useTranslation } from "react-i18next";

import { cn } from "../lib/cn";

type Tone = "green" | "red" | "amber" | "blue" | "slate";

const tones: Record<Tone, string> = {
  green: "bg-emerald-50 text-emerald-800 ring-emerald-600/30",
  red: "bg-red-50 text-red-800 ring-red-600/30",
  amber: "bg-amber-50 text-amber-900 ring-amber-600/40",
  blue: "bg-sky-50 text-sky-900 ring-sky-600/30",
  slate: "bg-slate-100 text-slate-700 ring-slate-500/30",
};

/** Colour AND text, so the meaning never depends on colour only. */
export function Badge({ tone = "slate", icon: Icon, children }: { tone?: Tone; icon?: LucideIcon; children: string }) {
  return (
    <span className={cn("inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset whitespace-nowrap", tones[tone])}>
      {Icon ? <Icon aria-hidden="true" className="size-3.5 shrink-0" /> : <span aria-hidden="true" className="size-1.5 rounded-full bg-current" />}
      {children}
    </span>
  );
}

const statusTone: Record<string, Tone> = {
  applied: "blue", approved: "green", rejected: "red", disbursed: "blue", closed: "slate",
  pending: "amber", paid: "green", late: "red", restructured: "slate",
  open: "amber", resolved: "green", dismissed: "slate",
};

// Problems get a warning icon, finished things a check mark: the meaning is never colour alone.
const statusIcon: Record<string, LucideIcon> = { late: AlertTriangle, rejected: X, paid: Check, closed: Check, resolved: Check };

export function StatusBadge({ status }: { status: string }) {
  const { t } = useTranslation();
  return <Badge tone={statusTone[status] ?? "slate"} icon={statusIcon[status]}>{t(`status.${status}`, status)}</Badge>;
}

export function BandBadge({ band }: { band: "low" | "medium" | "high" }) {
  const { t } = useTranslation();
  const tone: Tone = band === "low" ? "green" : band === "medium" ? "amber" : "red";
  return <Badge tone={tone}>{t(`band.${band}`)}</Badge>;
}
