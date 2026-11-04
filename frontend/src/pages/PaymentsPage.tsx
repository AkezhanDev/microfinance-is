import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { usePayments } from "../api/hooks";
import { useAuth } from "../auth/AuthContext";
import { Button } from "../components/Button";
import { Input } from "../components/Input";
import { PageHeader } from "../components/PageHeader";
import { Pager } from "../components/Pager";
import { QueryBoundary } from "../components/States";
import { EmptyRow, Table, Td, THead, Th, Tr } from "../components/Table";
import { formatDate, formatMoney2 } from "../lib/format";
import { useUrlParams } from "../lib/forms";

export default function PaymentsPage() {
  const { t } = useTranslation();
  const { can, user } = useAuth();
  const url = useUrlParams();
  const [q, setQ] = useState(url.get("q"));
  const query = usePayments({ q: url.get("q"), page: url.page });
  const collector = user?.role === "collector"; // the collector sees no client names and no loan links

  function submit(event: FormEvent) {
    event.preventDefault();
    url.set({ q: q.trim(), page: "" });
  }

  return (
    <>
      <PageHeader
        title={t("payment.title")}
        subtitle={t("payment.help")}
        action={can("import") && <Link to="/payments/import"><Button>{t("import.title")}</Button></Link>}
      />
      <form onSubmit={submit} role="search" className="mb-4 flex flex-wrap items-end gap-2">
        <Input label={t("common.search")} className="min-w-0 flex-1 sm:max-w-sm" type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("payment.searchPlaceholder")} />
        <Button type="submit" variant="secondary">{t("common.search")}</Button>
      </form>
      <QueryBoundary query={query}>
        {(page) => (
          <>
            <Table label={t("payment.title")}>
              <THead>
                <tr>
                  <Th>{t("loan.paidOn")}</Th><Th>{t("loan.bankRef")}</Th><Th>{t("common.loan")}</Th>
                  {!collector && <Th>{t("common.client")}</Th>}
                  <Th num>{t("payment.amount")}</Th>
                </tr>
              </THead>
              <tbody>
                {page.results.map((p) => (
                  <Tr key={p.id}>
                    <Td>{formatDate(p.paid_at)}</Td><Td mono>{p.bank_ref}</Td>
                    <Td>{collector ? `#${p.loan_id}` : <Link className="text-teal-800 hover:underline" to={`/loans/${p.loan_id}`}>#{p.loan_id}</Link>}</Td>
                    {!collector && <Td>{p.client_name}</Td>}
                    <Td num>{formatMoney2(p.amount_kzt)}</Td>
                  </Tr>
                ))}
                {page.results.length === 0 && <EmptyRow cols={collector ? 4 : 5} text={t("common.nothingFound")} />}
              </tbody>
            </Table>
            <Pager page={page.page} pages={page.pages} count={page.count} onPage={(p) => url.set({ page: String(p) })} />
          </>
        )}
      </QueryBoundary>
    </>
  );
}
