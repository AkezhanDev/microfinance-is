import type { HTMLAttributes, ReactNode, TdHTMLAttributes, ThHTMLAttributes } from "react";

import { cn } from "../lib/cn";

/** A table that scrolls inside its own box on small screens (the page itself never scrolls sideways).
 *  `bare`: no border of its own, for a table inside a Card (one border is enough). */
export function Table({ children, label, bare }: { children: ReactNode; label?: string; bare?: boolean }) {
  return (
    <div className={cn("max-h-[70vh] overflow-auto bg-white", bare ? "-mx-1" : "rounded-2xl border border-slate-200 shadow-card")} role="region" aria-label={label} tabIndex={0}>
      <table className="w-full text-left text-sm">{children}</table>
    </div>
  );
}

export function THead({ children }: { children: ReactNode }) {
  return <thead className="sticky top-0 z-10 bg-slate-100 text-sm font-semibold text-slate-600">{children}</thead>;
}

export function Th({ num, className, ...rest }: ThHTMLAttributes<HTMLTableCellElement> & { num?: boolean }) {
  return <th scope="col" className={cn("px-3 py-2.5 font-semibold whitespace-nowrap", num && "text-right", className)} {...rest} />;
}

/** `late`: a thin red line on the left and a light tint. The "days late" badge says it in words. */
export function Tr({ late, className, ...rest }: HTMLAttributes<HTMLTableRowElement> & { late?: boolean }) {
  return (
    <tr
      data-late={late || undefined}
      className={cn("border-t border-slate-200", late && "bg-red-50/40 [&>td:first-child]:shadow-[inset_3px_0_0_var(--color-red-600)]", className)}
      {...rest}
    />
  );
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
