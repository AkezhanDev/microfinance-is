import { ShieldCheck, Sparkles } from "lucide-react";
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";

import { cn } from "../lib/cn";

/** Purple, with the AI icon: ONLY for text that a model wrote. */
export function AiLabel({ children, className }: { children?: ReactNode; className?: string }) {
  const { t } = useTranslation();
  return (
    <span className={cn("inline-flex items-center gap-1.5 text-sm font-semibold text-ai", className)}>
      <Sparkles className="size-4 shrink-0" aria-hidden="true" />
      {children ?? t("review.ai")}
    </span>
  );
}

/** Green shield: what the code (formulas and rules) checked. Never used for model text. */
export function SystemLabel({ children, className }: { children?: ReactNode; className?: string }) {
  const { t } = useTranslation();
  return (
    <span className={cn("inline-flex items-center gap-1.5 text-sm font-semibold text-emerald-800", className)}>
      <ShieldCheck className="size-4 shrink-0" aria-hidden="true" />
      {children ?? t("review.checkedBySystem")}
    </span>
  );
}
