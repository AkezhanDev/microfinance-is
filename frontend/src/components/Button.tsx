import { Loader2 } from "lucide-react";
import { useRef, useState, type ButtonHTMLAttributes, type MouseEvent, type ReactNode } from "react";

import { cn } from "../lib/cn";

interface Props extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "danger" | "ghost";
  size?: "md" | "sm";
  loading?: boolean;
  icon?: ReactNode;
}

const variants = {
  primary: "bg-accent text-on-accent enabled:hover:bg-accent-hover border-transparent",
  secondary: "bg-white text-brand enabled:hover:bg-teal-50 border-brand aria-[pressed=true]:bg-brand aria-[pressed=true]:text-on-brand",
  danger: "bg-danger text-snow enabled:hover:bg-danger-hover border-transparent",
  ghost: "bg-transparent text-slate-700 enabled:hover:bg-slate-100 border-transparent",
};

export function Button({ variant = "primary", size = "md", loading, icon, className, children, disabled, type = "button", onClick, ...rest }: Props) {
  // A double click must not start the action twice: while an async handler runs, the button is busy.
  const [busy, setBusy] = useState(false);
  const running = useRef(false);
  function handleClick(event: MouseEvent<HTMLButtonElement>) {
    if (running.current) return;
    const result: unknown = onClick?.(event);
    if (result instanceof Promise) {
      running.current = true;
      setBusy(true);
      void result.finally(() => {
        running.current = false;
        setBusy(false);
      });
    }
  }
  return (
    <button
      type={type}
      disabled={disabled || loading || busy}
      onClick={handleClick}
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-full border-2 font-semibold transition-colors",
        // Disabled is a grey button with readable text (not a faded one).
        "disabled:cursor-not-allowed disabled:border-transparent disabled:bg-slate-200 disabled:text-slate-600",
        size === "md" ? "min-h-12 px-6 text-sm" : "min-h-10 px-4 text-sm",
        variants[variant],
        className,
      )}
      {...rest}
    >
      {loading ? <Loader2 className="size-4 animate-spin" aria-hidden="true" /> : icon}
      {children}
    </button>
  );
}
