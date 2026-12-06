import { useTranslation } from "react-i18next";

import { useAiRuns } from "../api/hooks";
import type { AiRun } from "../api/types";
import { Badge } from "../components/Badge";
import { ColumnsMenu } from "../components/ColumnsMenu";
import { useColumns } from "../lib/columns";
import { PageHeader } from "../components/PageHeader";
import { Pager } from "../components/Pager";
import { QueryBoundary } from "../components/States";
import { EmptyRow, Table, Td, THead, Th, Tr } from "../components/Table";
import { cn } from "../lib/cn";
import { useUrlParams } from "../lib/forms";
import { formatDateTime } from "../lib/format";

const field = "min-h-11 rounded-xl border border-slate-500 bg-white px-2 text-sm text-slate-900";
const TONE = { ready: "green", check: "amber", human: "slate", blocked: "red" } as const;

/** Admin only: what the agent did, run by run (no prompts and no answers are stored, only numbers and names of tools). */
export default function AiRunsPage() {
  const { t } = useTranslation();
  const cols = useColumns("airuns");
  const detail = cols.has("detail");
  const url = useUrlParams();
  const verdict = url.get("verdict");
  const source = url.get("source");
  const query = useAiRuns({ verdict, source, page: url.page });

  const reason = (run: AiRun) => (run.fallback_reason ? t(`ai.fallback.${run.fallback_reason}`, { defaultValue: run.fallback_reason }) : "");
  const tools = (run: AiRun) => (run.tools.length ? run.tools.map((tool) => t(`ai.tool.${tool}`, { defaultValue: tool })).join(", ") : "-");
  const change = (changes: Record<string, string>) => url.set({ ...changes, page: "" });

  return (
    <>
      <PageHeader title={t("ai.runs.title")} tip={t("ai.runs.help")} />
      <div className="mb-3 flex flex-wrap gap-3">
        <label className="text-sm text-slate-800">
          <span className="mr-2">{t("ai.runs.verdict")}</span>
          <select className={field} value={verdict} onChange={(e) => change({ verdict: e.target.value })}>
            <option value="">{t("common.all")}</option>
            {(["ready", "check", "human", "blocked"] as const).map((v) => <option key={v} value={v}>{t(`ai.verdict.${v}`)}</option>)}
          </select>
        </label>
        <label className="text-sm text-slate-800">
          <span className="mr-2">{t("ai.runs.source")}</span>
          <select className={field} value={source} onChange={(e) => change({ source: e.target.value })}>
            <option value="">{t("common.all")}</option>
            <option value="ai">{t("ai.runs.sourceAi")}</option>
            <option value="rules">{t("ai.runs.sourceRules")}</option>
          </select>
        </label>
      </div>
      <QueryBoundary query={query}>
        {(page) => (
          <>
            {/* a table on wide screens, cards on a phone */}
            <div className="hidden md:block">
              <ColumnsMenu has={cols.has} toggle={cols.toggle} options={[{ id: "detail", label: `${t("ai.runs.tools")} / ${t("ai.log.tokens")} / ${t("ai.log.ms")}` }]} />
              <Table label={t("ai.runs.title")}>
                <THead>
                  <tr>
                    <Th>{t("ai.log.time")}</Th><Th>{t("unmatched.bankRef")}</Th><Th>{t("ai.runs.verdict")}</Th><Th>{t("ai.runs.source")}</Th>
                    {detail && <><Th>{t("ai.runs.tools")}</Th><Th num>{t("ai.log.tokens")}</Th><Th num>{t("ai.log.ms")}</Th></>}<Th>{t("ai.runs.reason")}</Th>
                  </tr>
                </THead>
                <tbody>
                  {page.results.map((run) => (
                    <Tr key={run.run_id}>
                      <Td>{formatDateTime(run.created_at)}</Td><Td mono>{run.bank_ref}</Td>
                      <Td><Badge tone={TONE[run.verdict]}>{t(`ai.verdict.${run.verdict}`)}</Badge></Td>
                      <Td>{t(`ai.runs.source_${run.source}`)}{run.provider ? ` · ${run.provider}` : ""}{run.model ? ` · ${run.model}` : ""}</Td>
                      {detail && <><Td>{tools(run)}</Td><Td num>{run.tokens}</Td><Td num>{run.latency_ms}</Td></>}
                      <Td className="max-w-xs [overflow-wrap:anywhere]">{reason(run)}{run.error && <span className="block text-xs text-slate-600">{run.error}</span>}</Td>
                    </Tr>
                  ))}
                  {page.results.length === 0 && <EmptyRow cols={5 + (detail ? 3 : 0)} text={t("ai.log.empty")} />}
                </tbody>
              </Table>
            </div>
            <ul className="space-y-2 md:hidden" data-testid="ai-run-cards">
              {page.results.map((run) => (
                <li key={run.run_id} className={cn("rounded-xl border border-slate-200 bg-white p-3 text-sm")}>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-xs">{run.bank_ref}</span>
                    <Badge tone={TONE[run.verdict]}>{t(`ai.verdict.${run.verdict}`)}</Badge>
                  </div>
                  <p className="mt-1 text-xs text-slate-700">{formatDateTime(run.created_at)}</p>
                  <p>{t(`ai.runs.source_${run.source}`)}{run.provider ? ` · ${run.provider}` : ""} · {run.tokens} {t("ai.log.tokens")} · {t("ai.ms", { ms: run.latency_ms })}</p>
                  <p className="text-xs text-slate-700">{t("ai.runs.tools")}: {tools(run)}</p>
                  {reason(run) && <p className="text-xs text-slate-700 [overflow-wrap:anywhere]">{reason(run)}</p>}
                  {run.error && <p className="text-xs text-slate-600 [overflow-wrap:anywhere]">{run.error}</p>}
                </li>
              ))}
              {page.results.length === 0 && <li className="rounded-xl border border-dashed border-slate-300 p-4 text-center text-sm text-slate-600">{t("ai.log.empty")}</li>}
            </ul>
            <Pager page={page.page} pages={page.pages} count={page.count} onPage={(p) => url.set({ page: String(p) })} />
          </>
        )}
      </QueryBoundary>
    </>
  );
}
