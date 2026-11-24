import { Fragment, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { useAiSuggestBatch, useDismiss, useResolve, useUnmatched } from "../api/hooks";
import type { UnmatchedRow } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { StatusBadge } from "../components/Badge";
import { Button } from "../components/Button";
import { PageHeader } from "../components/PageHeader";
import { Pager } from "../components/Pager";
import { QueryBoundary } from "../components/States";
import { EmptyRow, Table, Td, THead, Th, Tr } from "../components/Table";
import { cn } from "../lib/cn";
import { useUrlParams } from "../lib/forms";
import { showToast } from "../lib/toast";
import { AiButton, SuggestionPanel } from "./unmatched/AiPanel";
import { AiRunLog } from "./unmatched/AiRunLog";

const small = "min-h-8 rounded-md border border-slate-500 bg-white px-2 text-sm text-slate-900 placeholder:text-slate-500";

function RowActions({ row }: { row: UnmatchedRow }) {
  const { t } = useTranslation();
  const { user } = useAuth();
  const resolve = useResolve();
  const dismiss = useDismiss();
  const [loanId, setLoanId] = useState("");
  const [note, setNote] = useState("");

  async function post() {
    if (!loanId) {
      showToast("error", t("unmatched.enterLoan"));
      return;
    }
    try {
      await resolve.mutateAsync({ id: row.id, loan_id: Number(loanId) });
      showToast("success", t("unmatched.posted"));
    } catch {
      /* the error is shown as a toast */
    }
  }
  async function close() {
    try {
      await dismiss.mutateAsync({ id: row.id, note });
      showToast("success", t("unmatched.dismissed"));
    } catch {
      /* the error is shown as a toast */
    }
  }

  if (row.status !== "open") {
    if (!row.posted_to_loan) return <>{row.note}</>;
    // A collector cannot open loan pages (403): the number is only text for them.
    return user?.role === "collector" ? <>#{row.posted_to_loan}</> : <Link className="text-teal-800 hover:underline" to={`/loans/${row.posted_to_loan}`}>#{row.posted_to_loan}</Link>;
  }
  return (
    <div className="space-y-2">
      <AiButton row={row} />
      <div className="flex items-center gap-2">
        <input className={cn(small, "w-24")} type="number" min={1} inputMode="numeric" placeholder={t("unmatched.loanPlaceholder")}
          aria-label={t("unmatched.loanNumber")} value={loanId} onChange={(e) => setLoanId(e.target.value)} />
        <Button size="sm" loading={resolve.isPending} onClick={() => void post()}>{t("unmatched.post")}</Button>
      </div>
      <div className="flex items-center gap-2">
        <input className={cn(small, "w-32")} type="text" placeholder={t("common.note")} aria-label={t("common.note")}
          value={note} onChange={(e) => setNote(e.target.value)} maxLength={300} />
        <Button size="sm" variant="secondary" loading={dismiss.isPending} onClick={() => void close()}>{t("unmatched.dismiss")}</Button>
      </div>
    </div>
  );
}

export default function UnmatchedPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const batch = useAiSuggestBatch();
  const url = useUrlParams();
  const show = url.get("show") === "all" ? "all" : "open";
  const query = useUnmatched({ show, page: url.page });

  async function suggestAll() {
    try {
      const result = await batch.mutateAsync();
      const count = Object.keys(result.suggestions).length;
      if (result.stopped === "budget") showToast("info", t("ai.stopped"));
      else if (result.stopped === "time") showToast("info", t("ai.stoppedTime", { count }));
      else if (result.stopped === "limit") showToast("info", t("ai.stoppedLimit", { count }));
      else showToast(count ? "success" : "info", count ? t("ai.batchDone", { count }) : t("ai.batchNone"));
    } catch {
      /* the error (for example 429) is shown as a toast */
    }
  }

  return (
    <>
      <PageHeader
        title={t("unmatched.title")}
        subtitle={t("unmatched.help")}
        action={
          <div className="flex flex-wrap gap-2">
            <Button size="sm" loading={batch.isPending} onClick={() => void suggestAll()}>{t("ai.all")}</Button>
            <div className="flex gap-2" role="group" aria-label={t("common.filter")}>
              <Button size="sm" variant={show === "open" ? "primary" : "secondary"} aria-pressed={show === "open"} onClick={() => url.set({ show: "", page: "" })}>{t("common.open")}</Button>
              <Button size="sm" variant={show === "all" ? "primary" : "secondary"} aria-pressed={show === "all"} onClick={() => url.set({ show: "all", page: "" })}>{t("common.all")}</Button>
            </div>
          </div>
        }
      />
      <p className="mb-3 text-sm font-medium text-slate-800" data-testid="ai-note">{t("ai.suggestOnly")}</p>
      <QueryBoundary query={query}>
        {(page) => (
          <>
            <Table label={t("unmatched.title")}>
              <THead>
                <tr>
                  <Th>{t("unmatched.bankRef")}</Th><Th>{t("unmatched.loan")}</Th><Th num>{t("unmatched.amount")}</Th><Th>{t("unmatched.date")}</Th>
                  <Th>{t("unmatched.reason")}</Th><Th>{t("common.status")}</Th><Th>{t("common.actions")}</Th>
                </tr>
              </THead>
              <tbody>
                {page.results.map((row) => (
                  <Fragment key={row.id}>
                    <Tr>
                      <Td mono>{row.bank_ref}</Td><Td mono>{row.raw_loan_ref || "-"}</Td><Td num>{row.raw_amount}</Td><Td>{row.raw_date}</Td>
                      <Td>
                        {row.reason}
                        {row.description && (
                          <p className="mt-1 max-w-md break-words text-xs text-slate-600 [overflow-wrap:anywhere]" data-testid="payment-text">
                            <span className="font-medium">{t("ai.paymentText")}:</span> {row.description}
                          </p>
                        )}
                      </Td>
                      <Td><StatusBadge status={row.status} /></Td>
                      <Td><RowActions row={row} /></Td>
                    </Tr>
                    {row.status === "open" && row.suggestion && (
                      <Tr>
                        <Td colSpan={7}>
                          {/* sticky and as wide as the screen: on a phone the panel stays in view while the table scrolls */}
                          <div className="sticky left-0 max-w-[calc(100vw-3rem)]">
                            <SuggestionPanel row={row} suggestion={row.suggestion} />
                          </div>
                        </Td>
                      </Tr>
                    )}
                  </Fragment>
                ))}
                {page.results.length === 0 && <EmptyRow cols={7} text={t("unmatched.nothing")} />}
              </tbody>
            </Table>
            <Pager page={page.page} pages={page.pages} count={page.count} onPage={(p) => url.set({ page: String(p) })} />
            {user?.role === "admin" && <AiRunLog />}
          </>
        )}
      </QueryBoundary>
    </>
  );
}
