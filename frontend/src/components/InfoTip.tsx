import { CircleHelp } from "lucide-react";
import { useEffect, useId, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { cn } from "../lib/cn";

/** A "?" that opens a short explanation. Long help text lives here, not on the page. Esc or a click outside closes it. */
export function InfoTip({ text, className }: { text: string; className?: string }) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const id = useId();
  const box = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (!open) return;
    const close = (event: MouseEvent | KeyboardEvent) => {
      if (event instanceof KeyboardEvent ? event.key === "Escape" : !box.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", close);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", close);
    };
  }, [open]);

  return (
    <span ref={box} className={cn("relative inline-flex align-middle", className)}>
      <button
        type="button"
        aria-expanded={open}
        aria-controls={id}
        aria-label={t("common.help")}
        title={text}
        onClick={() => setOpen(!open)}
        className="inline-flex size-6 items-center justify-center rounded-full text-slate-500 hover:bg-slate-100 hover:text-slate-800"
      >
        <CircleHelp className="size-4" aria-hidden="true" />
      </button>
      <span id={id} role="note" hidden={!open} className="absolute left-0 top-8 z-30 w-64 rounded-lg border border-slate-200 bg-white p-3 text-sm font-normal normal-case text-slate-700 shadow-lg">
        {text}
      </span>
    </span>
  );
}
