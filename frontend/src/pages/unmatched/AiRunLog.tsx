import { useState } from "react";
import { useTranslation } from "react-i18next";

import { useAiRuns } from "../../api/hooks";
import { Table, Td, THead, Th, Tr } from "../../components/Table";
import { formatDateTime } from "../../lib/format";

/** The admin's log of the last 30 runs (no prompts and no answers are stored, only numbers and names of tools). */
export function AiRunLog() {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const runs = useAiRuns(open);
  return (
    <details className="mt-6" onToggle={(e) => setOpen(e.currentTarget.open)}>
      <summary className="cursor-pointer text-sm font-medium text-teal-800 underline-offset-2 hover:underline">{t("ai.log.title")}</summary>
      <div className="mt-2">
        {runs.data && runs.data.length === 0 && <p className="text-sm text-slate-600">{t("ai.log.empty")}</p>}
        {runs.data && runs.data.length > 0 && (
          <Table label={t("ai.log.title")}>
            <THead>
              <tr>
                <Th>{t("ai.log.time")}</Th><Th>{t("ai.log.user")}</Th><Th>{t("unmatched.bankRef")}</Th><Th>{t("ai.log.mode")}</Th>
                <Th>{t("ai.log.rule")}</Th><Th>{t("ai.log.result")}</Th><Th num>{t("ai.log.tokens")}</Th><Th num>{t("ai.log.ms")}</Th>
              </tr>
            </THead>
            <tbody>
              {runs.data.map((run) => (
                <Tr key={run.run_id}>
                  <Td>{formatDateTime(run.created_at)}</Td><Td>{run.user ?? "-"}</Td><Td mono>{run.bank_ref}</Td>
                  <Td title={run.error || undefined}>
                    {t(`ai.source.${run.mode}`)}{run.provider ? ` · ${run.provider}` : ""}
                    {run.fallback_reason && <span className="block text-xs text-slate-600">{t(`ai.fallback.${run.fallback_reason}`, { defaultValue: run.fallback_reason })}</span>}
                  </Td>
                  <Td>{t(`ai.action.${run.rule_action}`)}</Td>
                  <Td>{t(`ai.action.${run.action}`)}{run.loan_id !== null ? ` #${run.loan_id}` : ""}</Td>
                  <Td num>{run.tokens}</Td><Td num>{run.latency_ms}</Td>
                </Tr>
              ))}
            </tbody>
          </Table>
        )}
      </div>
    </details>
  );
}
