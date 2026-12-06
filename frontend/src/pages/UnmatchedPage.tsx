import { Fragment, useState } from "react";
import { useTranslation } from "react-i18next";

import { useQueryClient } from "@tanstack/react-query";

import { ApiError, api } from "../api/client";
import { useUnmatched } from "../api/hooks";
import type { AiSuggestion } from "../api/types";
import { StatusBadge } from "../components/Badge";
import { Button } from "../components/Button";
import { ColumnsMenu } from "../components/ColumnsMenu";
import { useColumns } from "../lib/columns";
import { PageHeader } from "../components/PageHeader";
import { Pager } from "../components/Pager";
import { QueryBoundary } from "../components/States";
import { EmptyRow, Table, Td, THead, Th, Tr } from "../components/Table";
import { bankAmount, formatDate } from "../lib/format";
import { useUrlParams } from "../lib/forms";
import { sleep } from "../lib/sleep";
import { showToast } from "../lib/toast";
import { SuggestionPanel } from "./unmatched/AiCard";
import { AiLegend, AiTiles } from "./unmatched/AiTiles";
import { AiWorking } from "./unmatched/AiWorking";
import { RowActions } from "./unmatched/RowActions";

/** "45 000 tg" from the bank file is shown as "45 000.00"; the text of the file stays below it in grey. */
function BankAmount({ raw }: { raw: string }) {
  const { t } = useTranslation();
  const shown = bankAmount(raw);
  if (!shown) return <>{raw || "-"}</>; // a text the screen cannot read safely is shown as it is
  const plain = /^\d+(\.\d{1,2})?$/.test(raw.trim());
  return (
    <span title={t("unmatched.asInFile", { text: raw })}>
      {shown}
      {!plain && <span className="block max-w-[9rem] whitespace-normal text-xs font-normal text-slate-500" data-testid="raw-amount">{t("unmatched.asInFile", { text: raw })}</span>}
    </span>
  );
}

const BATCH_MAX = 5; // rows of one press
const PAUSE_MS = 1500; // between two rows
const RETRY_MS = 2000; // first backoff after an error (a second one is not tried)
const WAIT_MAX_S = 15; // a 429 that asks for longer than this stops the batch

type One = { kind: "ok"; suggestion: AiSuggestion } | { kind: "limit"; seconds: number } | { kind: "failed" };

/** One row, asked alone. One backoff: a short 429 waits what the server says, another error waits RETRY_MS. Then it gives up. */
async function suggestOne(id: number): Promise<One> {
  for (let attempt = 0; ; attempt++) {
    try {
      const data = await api.post<{ suggestion: AiSuggestion }>(`/payments/unmatched/${id}/ai-suggest/`, { force: false });
      return { kind: "ok", suggestion: data.suggestion };
    } catch (error) {
      const limit = error instanceof ApiError && error.status === 429;
      const seconds = error instanceof ApiError ? error.retryAfter ?? 0 : 0;
      if (limit && (attempt > 0 || seconds > WAIT_MAX_S)) return { kind: "limit", seconds };
      if (!limit && attempt > 0) return { kind: "failed" };
      await sleep(limit ? Math.max(1, seconds) * 1000 : RETRY_MS);
    }
  }
}

export default function UnmatchedPage() {
  const { t } = useTranslation();
  const cols = useColumns("unmatched");
  const status = cols.has("status");
  const client = useQueryClient();
  const [running, setRunning] = useState(false);
  const url = useUrlParams();
  const show = url.get("show") === "all" ? "all" : "open";
  const query = useUnmatched({ show, page: url.page });

  /** "Suggest for all": the first rows without a suggestion, strictly one after the other, with a pause. */
  async function suggestAll() {
    const rows = (query.data?.results ?? []).filter((r) => r.status === "open" && r.suggestion === null).slice(0, BATCH_MAX);
    if (rows.length === 0) {
      showToast("info", t("ai.batchNone"));
      return;
    }
    setRunning(true);
    let count = 0;
    let failed = 0;
    let message = "";
    try {
      for (const [index, row] of rows.entries()) {
        if (index > 0) await sleep(PAUSE_MS);
        const one = await suggestOne(row.id);
        if (one.kind === "limit") {
          message = one.seconds ? t("ai.stoppedLimitWait", { count, sec: one.seconds }) : t("ai.stoppedLimit", { count });
          break;
        }
        if (one.kind === "failed") {
          failed += 1;
          if (failed >= 2) {
            message = t("ai.stoppedBusy", { count });
            break;
          }
          continue;
        }
        count += 1;
        if (one.suggestion.fallback_reason === "budget") {
          message = t("ai.stopped");
          break;
        }
      }
      if (message) showToast("info", message);
      else showToast(count ? "success" : "info", count ? t("ai.batchDone", { count }) : t("ai.batchNone"));
    } finally {
      setRunning(false); // whatever happened, the spinner goes away
      await client.invalidateQueries();
    }
  }

  return (
    <>
      <PageHeader
        title={t("unmatched.title")}
        tip={t("unmatched.help")}
        action={
          <div className="flex flex-wrap gap-2">
            <Button size="sm" variant="secondary" loading={running} onClick={() => void suggestAll()}>{t("ai.all")}</Button>
            <div className="flex gap-2" role="group" aria-label={t("common.filter")}>
              <Button size="sm" variant="secondary" aria-pressed={show === "open"} onClick={() => url.set({ show: "", page: "" })}>{t("common.open")}</Button>
              <Button size="sm" variant="secondary" aria-pressed={show === "all"} onClick={() => url.set({ show: "all", page: "" })}>{t("common.all")}</Button>
            </div>
          </div>
        }
      />
      <p className="mb-3 text-sm font-medium text-slate-800" data-testid="ai-note">{t("ai.suggestOnly")}</p>
      {running && <div className="mb-3"><AiWorking /></div>}
      <AiTiles />
      <AiLegend />
      <QueryBoundary query={query}>
        {(page) => (
          <>
            <ColumnsMenu has={cols.has} toggle={cols.toggle} options={[{ id: "status", label: t("common.status") }]} />
            <Table label={t("unmatched.title")}>
              <THead>
                <tr>
                  <Th>{t("unmatched.bankRef")}</Th><Th>{t("unmatched.loan")}</Th><Th num>{t("unmatched.amount")}</Th><Th>{t("unmatched.date")}</Th>
                  <Th>{t("unmatched.reason")}</Th>{status && <Th>{t("common.status")}</Th>}<Th>{t("common.actions")}</Th>
                </tr>
              </THead>
              <tbody>
                {page.results.map((row) => (
                  <Fragment key={row.id}>
                    <Tr>
                      <Td mono>{row.bank_ref}</Td><Td mono>{row.raw_loan_ref || "-"}</Td>
                      <Td num><BankAmount raw={row.raw_amount} /></Td>
                      <Td className="whitespace-nowrap"><span title={row.raw_date}>{formatDate(row.raw_date)}</span></Td>
                      <Td className="min-w-[8rem]">
                        {row.reason}
                        {row.description && (
                          <p className="mt-1 max-w-xs break-words text-xs text-slate-600 [overflow-wrap:anywhere]" data-testid="payment-text">
                            <span className="font-medium">{t("ai.paymentText")}:</span> {row.description}
                          </p>
                        )}
                      </Td>
                      {status && <Td><StatusBadge status={row.status} /></Td>}
                      <Td><RowActions row={row} /></Td>
                    </Tr>
                    {row.status === "open" && row.suggestion && (
                      <Tr>
                        <Td colSpan={6 + Number(status)}>
                          {/* sticky and as wide as the screen: on a phone the panel stays in view while the table scrolls */}
                          <div className="sticky left-0 max-w-[calc(100vw-3rem)]">
                            <SuggestionPanel row={row} suggestion={row.suggestion} />
                          </div>
                        </Td>
                      </Tr>
                    )}
                  </Fragment>
                ))}
                {page.results.length === 0 && <EmptyRow cols={6 + Number(status)} text={t("unmatched.nothing")} />}
              </tbody>
            </Table>
            <Pager page={page.page} pages={page.pages} count={page.count} onPage={(p) => url.set({ page: String(p) })} />
          </>
        )}
      </QueryBoundary>
    </>
  );
}
