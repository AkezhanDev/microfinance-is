import { useRef, useState, type KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";

import type { Installment } from "../../api/types";
import { formatDate, formatMoney2 } from "../../lib/format";

const W = 600;
const BAR_AREA = 140; // height of the bars
const TOP = 8;
const MARK = 18; // line for the marker under each bar
const LABEL = 16; // line for the number

const MARKERS: Record<string, string> = { paid: "✓", late: "!", pending: "○", restructured: "–" };

/** One bar per installment: principal (bottom) and interest (top). A mark under the bar tells paid, overdue or upcoming. */
export function ScheduleChart({ installments }: { installments: Installment[] }) {
  const { t } = useTranslation();
  const [active, setActive] = useState(0); // the one column that the Tab key reaches (arrow keys move between columns)
  const columns = useRef<Array<SVGGElement | null>>([]);
  const rows = installments.filter((i) => i.status !== "restructured");
  if (rows.length === 0) return <p className="text-sm text-slate-600">{t("charts.empty")}</p>;
  const current = Math.min(active, rows.length - 1); // the list can get shorter (restructuring) while a late column was active
  const max = Math.max(...rows.map((i) => Number(i.amount_due_kzt)), 1);
  const slot = W / rows.length;
  const barW = Math.min(slot * 0.68, 40);
  const every = Math.ceil(rows.length / 12); // with many installments only some numbers are written
  const height = TOP + BAR_AREA + MARK + LABEL;

  function move(event: KeyboardEvent<SVGGElement>, index: number) {
    const last = rows.length - 1;
    const keys: Record<string, number> = { ArrowRight: Math.min(index + 1, last), ArrowLeft: Math.max(index - 1, 0), Home: 0, End: last };
    const next = keys[event.key];
    if (next === undefined) return;
    event.preventDefault();
    setActive(next);
    columns.current[next]?.focus();
  }
  return (
    <figure data-testid="schedule-chart" aria-label={t("charts.scheduleTitle")}>
      <svg viewBox={`0 0 ${W} ${height}`} className="h-auto w-full" role="group" aria-label={t("charts.scheduleTitle")}>
        <line x1="0" x2={W} y1={TOP + BAR_AREA} y2={TOP + BAR_AREA} className="stroke-slate-400" strokeWidth="1" />
        {rows.map((i, index) => {
          const x = index * slot + (slot - barW) / 2;
          const principal = (Number(i.principal_kzt) / max) * BAR_AREA;
          const interest = (Number(i.interest_kzt) / max) * BAR_AREA;
          const base = TOP + BAR_AREA;
          const name = `${t("charts.installment", { n: i.number })}: ${formatDate(i.due_date)}, ${t("charts.principal")} ${formatMoney2(i.principal_kzt)}, ${t("charts.interest")} ${formatMoney2(i.interest_kzt)}, ${t(`status.${i.status}`)}`;
          return (
            <g key={i.number} ref={(el) => { columns.current[index] = el; }} tabIndex={index === current ? 0 : -1} onFocus={() => setActive(index)} onKeyDown={(e) => move(e, index)} role="img" aria-label={name} data-status={i.status} data-testid="schedule-bar" className="outline-none focus-visible:[&>rect:first-of-type]:stroke-teal-700 focus-visible:[&>rect:first-of-type]:stroke-2">
              <title>{name}</title>
              {/* a wider invisible box: it is the focus ring of the whole column (its stroke turns teal on keyboard focus) */}
              <rect x={index * slot} y={TOP} width={slot} height={BAR_AREA + MARK + LABEL} className="fill-transparent stroke-transparent" />
              <rect x={x} y={base - principal} width={barW} height={Math.max(principal, 1)} className="fill-teal-700" opacity={i.status === "pending" ? 0.55 : 1} />
              <rect x={x} y={base - principal - interest} width={barW} height={Math.max(interest, 1)} className="fill-amber-600" opacity={i.status === "pending" ? 0.55 : 1} />
              {i.status === "late" && (
                <rect x={x - 1} y={base - principal - interest - 1} width={barW + 2} height={principal + interest + 2} fill="none" className="stroke-red-700" strokeWidth="2" strokeDasharray="4 2" />
              )}
              <text x={x + barW / 2} y={base + MARK - 4} textAnchor="middle" fontSize="14" fontWeight="700" className={i.status === "late" ? "fill-red-800" : "fill-slate-700"}>
                {MARKERS[i.status] ?? ""}
              </text>
              {index % every === 0 && (
                <text x={x + barW / 2} y={base + MARK + LABEL - 3} textAnchor="middle" fontSize="12" className="fill-slate-700">{i.number}</text>
              )}
            </g>
          );
        })}
      </svg>
      <figcaption className="mt-2 space-y-1 text-sm text-slate-700">
        <ul className="flex flex-wrap gap-x-4 gap-y-1">
          <li className="flex items-center gap-1.5"><span className="size-3 rounded-sm bg-teal-700" aria-hidden="true" />{t("charts.principal")}</li>
          <li className="flex items-center gap-1.5"><span className="size-3 rounded-sm bg-amber-600" aria-hidden="true" />{t("charts.interest")}</li>
          <li><b aria-hidden="true">✓</b> {t("charts.paid")}</li>
          <li><b aria-hidden="true" className="text-red-800">!</b> {t("charts.late")}</li>
          <li><b aria-hidden="true">○</b> {t("charts.upcoming")}</li>
        </ul>
        <p className="text-xs text-slate-600">{t("charts.fallback")} {t("charts.keys")}</p>
      </figcaption>
    </figure>
  );
}
