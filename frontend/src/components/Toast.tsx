import { CheckCircle2, Info, X, XCircle } from "lucide-react";
import { useTranslation } from "react-i18next";

import { cn } from "../lib/cn";
import { dismissToast, useToasts } from "../lib/toast";

const styles = {
  success: "border-emerald-300 bg-emerald-50 text-emerald-900",
  error: "border-red-300 bg-red-50 text-red-900",
  info: "border-sky-300 bg-sky-50 text-sky-900",
};
const icons = { success: CheckCircle2, error: XCircle, info: Info };

export function ToastHost() {
  const toasts = useToasts();
  const { t } = useTranslation();
  return (
    <div className="pointer-events-none fixed inset-x-0 bottom-0 z-50 flex flex-col items-center gap-2 p-4 sm:items-end">
      {toasts.map((toast) => {
        const Icon = icons[toast.kind];
        return (
          <div
            key={toast.id}
            role={toast.kind === "error" ? "alert" : "status"}
            className={cn("pointer-events-auto flex w-full max-w-sm items-start gap-2 rounded-xl border p-3 text-sm shadow-lg", styles[toast.kind])}
          >
            <Icon className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <p className="flex-1 break-words">{toast.text}</p>
            <button type="button" onClick={() => dismissToast(toast.id)} aria-label={t("common.close")} className="relative rounded-full p-0.5 before:absolute before:-inset-3 before:content-[''] hover:bg-slate-900/10">
              <X className="size-4" aria-hidden="true" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
