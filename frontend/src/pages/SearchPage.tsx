import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { useSearch } from "../api/hooks";
import { StatusBadge } from "../components/Badge";
import { PageHeader } from "../components/PageHeader";
import { SearchForm } from "../components/SearchForm";
import { QueryBoundary } from "../components/States";
import { EmptyRow, Table, Td, THead, Th, Tr } from "../components/Table";
import { formatDate, formatMoney, formatMoney2 } from "../lib/format";
import { useUrlParams } from "../lib/forms";

const LINK = "font-medium text-teal-800 hover:underline"; // the same link look as in the other tables

export default function SearchPage() {
  const { t } = useTranslation();
  const url = useUrlParams();
  const q = url.get("q");
  const query = useSearch(q);

  return (
    <>
      <PageHeader title={t("search.title")} tip={t("search.help")} />
      <SearchForm key={q} value={q} placeholder={t("search.placeholder")} onSearch={(text) => url.set({ q: text })} primary autoFocus wide />
      {q && (
        <QueryBoundary query={query}>
          {(r) => (
            <div className="space-y-5">
              <section>
                <h2 className="mb-2 text-lg font-semibold">{t("search.clients")} ({r.clients.length})</h2>
                <Table label={t("search.clients")}>
                  <THead>
                    <tr><Th>{t("client.fullName")}</Th><Th>{t("client.iin")}</Th><Th>{t("client.phone")}</Th><Th>{t("client.city")}</Th></tr>
                  </THead>
                  <tbody>
                    {r.clients.map((c) => (
                      <Tr key={c.id}>
                        <Td><Link className={LINK} to={`/clients/${c.id}`}>{c.full_name}</Link></Td>
                        <Td mono>{c.masked_iin}</Td><Td>{c.phone}</Td><Td>{c.city}</Td>
                      </Tr>
                    ))}
                    {r.clients.length === 0 && <EmptyRow cols={4} text={t("common.nothingFound")} />}
                  </tbody>
                </Table>
              </section>
              <section>
                <h2 className="mb-2 text-lg font-semibold">{t("search.loans")} ({r.loans.length})</h2>
                <Table label={t("search.loans")}>
                  <THead>
                    <tr><Th>{t("common.loanHeader")}</Th><Th>{t("common.client")}</Th><Th num>{t("loan.amount")}</Th><Th>{t("common.status")}</Th></tr>
                  </THead>
                  <tbody>
                    {r.loans.map((l) => (
                      <Tr key={l.id}>
                        <Td><Link className={LINK} to={`/loans/${l.id}`}>#{l.id}</Link></Td>
                        <Td>{l.client_name}</Td><Td num>{formatMoney(l.amount_kzt)}</Td><Td><StatusBadge status={l.status} /></Td>
                      </Tr>
                    ))}
                    {r.loans.length === 0 && <EmptyRow cols={4} text={t("common.nothingFound")} />}
                  </tbody>
                </Table>
              </section>
              <section>
                <h2 className="mb-2 text-lg font-semibold">{t("search.payments")} ({r.payments.length})</h2>
                <Table label={t("search.payments")}>
                  <THead>
                    <tr><Th>{t("loan.bankRef")}</Th><Th>{t("common.loanHeader")}</Th><Th>{t("common.client")}</Th><Th>{t("loan.paidOn")}</Th><Th num>{t("payment.amount")}</Th></tr>
                  </THead>
                  <tbody>
                    {r.payments.map((p) => (
                      <Tr key={p.id}>
                        <Td mono>{p.bank_ref}</Td>
                        <Td><Link className={LINK} to={`/loans/${p.loan_id}`}>#{p.loan_id}</Link></Td>
                        <Td>{p.client_name}</Td>
                        <Td>{formatDate(p.paid_at)}</Td><Td num>{formatMoney2(p.amount_kzt)}</Td>
                      </Tr>
                    ))}
                    {r.payments.length === 0 && <EmptyRow cols={5} text={t("common.nothingFound")} />}
                  </tbody>
                </Table>
              </section>
            </div>
          )}
        </QueryBoundary>
      )}
    </>
  );
}
