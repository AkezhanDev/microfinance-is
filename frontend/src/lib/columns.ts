// Optional table columns. The default view has at most 6; the person adds the others from a "Columns" menu.
// The choice is kept in localStorage, per table.
import { useState } from "react";

function read(key: string): string[] {
  try {
    const raw = JSON.parse(localStorage.getItem(`mf_cols_${key}`) ?? "[]") as unknown;
    return Array.isArray(raw) ? raw.filter((x): x is string => typeof x === "string") : [];
  } catch {
    return [];
  }
}

export function useColumns(table: string) {
  const [shown, setShown] = useState<string[]>(() => read(table));
  function toggle(column: string) {
    const next = shown.includes(column) ? shown.filter((c) => c !== column) : [...shown, column];
    setShown(next);
    try {
      localStorage.setItem(`mf_cols_${table}`, JSON.stringify(next));
    } catch {
      /* private window: the choice lives until reload */
    }
  }
  return { has: (column: string) => shown.includes(column), toggle };
}
