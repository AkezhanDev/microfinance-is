// The look of a button. Used by <Button> and by <ButtonLink> (a link that looks like a button).
import { cn } from "./cn";

export type ButtonVariant = "primary" | "secondary" | "danger" | "dangerOutline" | "ghost";
export type ButtonSize = "md" | "sm";

const variants: Record<ButtonVariant, string> = {
  primary: "bg-accent text-on-accent enabled:hover:bg-accent-hover border-transparent",
  secondary: "bg-white text-brand enabled:hover:bg-teal-50 border-brand aria-[pressed=true]:bg-brand aria-[pressed=true]:text-on-brand",
  danger: "bg-danger text-snow enabled:hover:bg-danger-hover border-transparent",
  // A quiet red button for rows of a table: red text and a red border, no red fill.
  dangerOutline: "bg-white text-red-800 enabled:hover:bg-red-50 border-red-700",
  ghost: "bg-transparent text-slate-700 enabled:hover:bg-slate-100 border-transparent",
};

// A link has no :enabled state, so it gets its own hover colours.
const linkHover: Record<ButtonVariant, string> = {
  primary: "hover:bg-accent-hover",
  secondary: "hover:bg-teal-50",
  danger: "hover:bg-danger-hover",
  dangerOutline: "hover:bg-red-50",
  ghost: "hover:bg-slate-100",
};

export function linkButtonClass(variant: ButtonVariant = "primary", size: ButtonSize = "md", className?: string): string {
  return buttonClass(variant, size, cn(linkHover[variant], className));
}

export function buttonClass(variant: ButtonVariant = "primary", size: ButtonSize = "md", className?: string): string {
  return cn(
    "inline-flex items-center justify-center gap-2 rounded-full border-2 font-semibold transition-colors",
    // Disabled is a grey button with readable text (not a faded one).
    "disabled:cursor-not-allowed disabled:border-transparent disabled:bg-slate-200 disabled:text-slate-600",
    size === "md" ? "min-h-12 px-6 text-sm" : "min-h-10 px-4 text-sm",
    variants[variant],
    className,
  );
}
