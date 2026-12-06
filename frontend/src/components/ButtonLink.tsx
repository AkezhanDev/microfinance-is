import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { linkButtonClass, type ButtonSize, type ButtonVariant } from "../lib/buttonStyle";

/** A link that looks like a button. One element, so Tab stops on it once (no button inside a link). */
export function ButtonLink({ to, variant = "primary", size = "md", icon, className, children }: {
  to: string; variant?: ButtonVariant; size?: ButtonSize; icon?: ReactNode; className?: string; children: ReactNode;
}) {
  return (
    <Link to={to} className={linkButtonClass(variant, size, className)}>
      {icon}
      {children}
    </Link>
  );
}
