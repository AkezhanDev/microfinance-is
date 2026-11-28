import { useTranslation } from "react-i18next";

import { useAiSummary } from "../../api/hooks";

/** Four numbers above the list (open rows, with a suggestion, a person decides, the guard stopped). They refresh after every suggestion. */
export function AiTiles() {
  const { t } = useTranslation();
  const { data } = useAiSummary();
  if (!data) return null;
  const tiles = [
    { key: "open", value: data.open_rows },
    { key: "suggested", value: data.with_suggestion },
    { key: "human", value: data.verdict_counts.human },
    { key: "blocked", value: data.verdict_counts.blocked },
  ];
  return (
    <div className="mb-3 grid grid-cols-2 gap-2 sm:grid-cols-4" data-testid="ai-tiles">
      {tiles.map((tile) => (
        <div key={tile.key} role="group" aria-label={t(`ai.tile.${tile.key}`)} title={t(`ai.tile.${tile.key}Tip`)}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 shadow-[var(--shadow-card)]">
          <div className="text-xl font-semibold tabular-nums text-slate-900" data-testid={`ai-tile-${tile.key}`}>{tile.value}</div>
          <div className="text-xs text-slate-700">{t(`ai.tile.${tile.key}`)}</div>
          <div className="mt-0.5 text-xs text-slate-600">{t(`ai.tile.${tile.key}Tip`)}</div>
        </div>
      ))}
    </div>
  );
}

/** "How to read this card": the four verdicts, the two sources, and who posts. */
export function AiLegend() {
  const { t } = useTranslation();
  return (
    <details className="mb-3 rounded-md border border-slate-200 bg-white p-3 text-sm" data-testid="ai-legend">
      <summary className="cursor-pointer font-medium text-teal-800 underline-offset-2 hover:underline">{t("ai.legend.title")}</summary>
      <ul className="mt-2 space-y-1">
        {(["ready", "check", "human", "blocked"] as const).map((verdict) => (
          <li key={verdict}><span className="font-medium">{t(`ai.verdict.${verdict}`)}:</span> {t(`ai.legend.${verdict}`)}</li>
        ))}
        <li><span className="font-medium">{t("ai.legend.sources")}:</span> {t("ai.legend.sourcesText")}</li>
      </ul>
      <p className="mt-2 font-medium text-slate-900">{t("ai.legend.never")}</p>
    </details>
  );
}
