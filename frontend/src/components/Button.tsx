import { Loader2 } from "lucide-react";
import { useRef, useState, type ButtonHTMLAttributes, type MouseEvent, type ReactNode } from "react";

import { buttonClass, type ButtonSize, type ButtonVariant } from "../lib/buttonStyle";

interface Props extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  icon?: ReactNode;
}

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
      className={buttonClass(variant, size, className)}
      {...rest}
    >
      {loading ? <Loader2 className="size-4 animate-spin" aria-hidden="true" /> : icon}
      {children}
    </button>
  );
}
