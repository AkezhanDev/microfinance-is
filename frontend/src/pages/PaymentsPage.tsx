import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { usePayments } from "../api/hooks";
import { useAuth } from "../auth/AuthContext";
import { ButtonLink } from "../components/ButtonLink";
import { PageHeader } from "../components/PageHeader";
import { SearchForm } from "../components/SearchForm";
import { Pager } from "../components/Pager";
import { QueryBoundary } from "../components/States";
import { EmptyRow, Table, Td, THead, Th, Tr } from "../components/Table";
import { formatDate, formatMoney2 } from "../lib/format";
import { useUrlParams } from "../lib/forms";

export default function PaymentsPage() {
  const { t } = useTranslation();
  const { can, user } = useAuth();
  const url = useUrlParams();
  const query = usePayments({ q: url.get("q"), page: url.page });
  const collector = user?.role === "collector"; // the collector sees no client names and no loan links

  return (
    <>
      <PageHeader
        title={t("payment.title")}
        tip={t("payment.help")}
        action={can("import") && <ButtonLink to="/payments/import">{t("import.title")}</ButtonLink>}
      />
      <SearchForm key={url.get("q")} value={url.get("q")} placeholder={t("payment.searchPlaceholder")} onSearch={(q) => url.set({ q, page: "" })} />
      <QueryBoundary query={query}>
        {(page) => (
          <>
            <Table label={t("payment.title")}>
              <THead>
                <tr>
                  <Th>{t("loan.paidOn")}</Th><Th>{t("loan.bankRef")}</Th><Th>{t("common.loanHeader")}</Th>
                  {!collector && <Th>{t("common.client")}</Th>}
                  <Th num>{t("payment.amount")}</Th>
                </tr>
              </THead>
              <tbody>
                {page.results.map((p) => (
                  <Tr key={p.id}>
                    <Td>{formatDate(p.paid_at)}</Td><Td mono>{p.bank_ref}</Td>
                    <Td>{collector ? `#${p.loan_id}` : <Link className="font-medium text-teal-800 hover:underline" to={`/loans/${p.loan_id}`}>#{p.loan_id}</Link>}</Td>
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
