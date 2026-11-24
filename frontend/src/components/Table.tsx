import type { HTMLAttributes, ReactNode, TdHTMLAttributes, ThHTMLAttributes } from "react";

import { cn } from "../lib/cn";

/** A table that scrolls inside its own box on small screens (the page itself never scrolls sideways). */
export function Table({ children, label }: { children: ReactNode; label?: string }) {
  return (
    <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-[var(--shadow-card)]" role="region" aria-label={label} tabIndex={0}>
      <table className="w-full text-left text-sm">{children}</table>
    </div>
  );
}

export function THead({ children }: { children: ReactNode }) {
  return <thead className="bg-slate-100 text-xs uppercase tracking-wide text-slate-600">{children}</thead>;
}

export function Th({ num, className, ...rest }: ThHTMLAttributes<HTMLTableCellElement> & { num?: boolean }) {
  return <th scope="col" className={cn("px-3 py-2.5 font-semibold whitespace-nowrap", num && "text-right", className)} {...rest} />;
}

export function Tr({ late, className, ...rest }: HTMLAttributes<HTMLTableRowElement> & { late?: boolean }) {
  return <tr className={cn("border-t border-slate-200", late && "bg-red-50", className)} {...rest} />;
}

export function Td({ num, mono, className, ...rest }: TdHTMLAttributes<HTMLTableCellElement> & { num?: boolean; mono?: boolean }) {
  return <td className={cn("px-3 py-2.5 align-top", num && "text-right tabular-nums whitespace-nowrap", mono && "font-mono text-xs", className)} {...rest} />;
}

/** One row that says "nothing here". */
export function EmptyRow({ cols, text }: { cols: number; text: string }) {
  return (
    <tr>
      <td colSpan={cols} className="px-3 py-6 text-center text-sm text-slate-500">
        {text}
      </td>
    </tr>
  );
}
