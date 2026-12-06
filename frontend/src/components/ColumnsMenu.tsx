import { Columns3 } from "lucide-react";
import { useTranslation } from "react-i18next";

/** "Columns": a small menu with a check box for each optional column. Plain <details>, works with the keyboard. */
export function ColumnsMenu({ options, has, toggle }: { options: Array<{ id: string; label: string }>; has: (id: string) => boolean; toggle: (id: string) => void }) {
  const { t } = useTranslation();
  return (
    <details className="relative mb-2 inline-block text-sm">
      <summary className="inline-flex min-h-10 cursor-pointer list-none items-center gap-2 rounded-full border border-slate-300 bg-white px-3 text-slate-700 hover:bg-slate-100">
        <Columns3 className="size-4" aria-hidden="true" />
        {t("columns.menu")}
      </summary>
      <div className="absolute left-0 z-20 mt-1 w-56 space-y-1 rounded-2xl border border-slate-200 bg-white p-3 shadow-lg">
        {options.map((o) => (
          <label key={o.id} className="flex min-h-8 items-center gap-2">
            <input type="checkbox" checked={has(o.id)} onChange={() => toggle(o.id)} />
            {o.label}
          </label>
        ))}
      </div>
    </details>
  );
}
