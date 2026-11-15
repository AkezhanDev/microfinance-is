import { Loader2 } from "lucide-react";
import type { ButtonHTMLAttributes, ReactNode } from "react";

import { cn } from "../lib/cn";

interface Props extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "danger" | "ghost";
  size?: "md" | "sm";
  loading?: boolean;
  icon?: ReactNode;
}

const variants = {
  primary: "bg-accent text-on-accent enabled:hover:bg-accent-hover border-transparent",
  secondary: "bg-white text-slate-800 enabled:hover:bg-slate-100 border-slate-500",
  danger: "bg-danger text-on-accent enabled:hover:bg-danger-hover border-transparent",
  ghost: "bg-transparent text-slate-700 enabled:hover:bg-slate-100 border-transparent",
};

export function Button({ variant = "primary", size = "md", loading, icon, className, children, disabled, type = "button", ...rest }: Props) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-md border font-medium transition-colors",
        // Disabled is a grey button with readable text (not a faded one).
        "disabled:cursor-not-allowed disabled:border-transparent disabled:bg-slate-200 disabled:text-slate-600",
        size === "md" ? "min-h-10 px-4 text-sm" : "min-h-8 px-3 text-xs",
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
