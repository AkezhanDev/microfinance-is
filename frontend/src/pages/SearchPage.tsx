import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { useSearch } from "../api/hooks";
import { StatusBadge } from "../components/Badge";
import { Button } from "../components/Button";
import { Input } from "../components/Input";
import { PageHeader } from "../components/PageHeader";
import { QueryBoundary } from "../components/States";
import { EmptyRow, Table, Td, Tr } from "../components/Table";
import { formatDate, formatMoney, formatMoney2 } from "../lib/format";
import { useUrlParams } from "../lib/forms";

export default function SearchPage() {
  const { t } = useTranslation();
  const url = useUrlParams();
  const [q, setQ] = useState(url.get("q"));
  const query = useSearch(url.get("q"));

  function submit(event: FormEvent) {
    event.preventDefault();
    url.set({ q: q.trim() });
  }

  return (
    <>
      <PageHeader title={t("search.title")} subtitle={t("search.help")} />
      <form onSubmit={submit} role="search" className="mb-4 flex flex-wrap items-end gap-2">
        <Input label={t("common.search")} className="min-w-0 flex-1 sm:max-w-lg" type="search" autoFocus value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("search.placeholder")} />
        <Button type="submit">{t("common.search")}</Button>
      </form>
      {url.get("q") && (
        <QueryBoundary query={query}>
          {(r) => (
            <div className="space-y-5">
              <section>
                <h2 className="mb-2 text-lg font-semibold">{t("search.clients")} ({r.clients.length})</h2>
                <Table label={t("search.clients")}>
                  <tbody>
                    {r.clients.map((c) => (
                      <Tr key={c.id}>
                        <Td><Link className="text-teal-800 hover:underline" to={`/clients/${c.id}`}>{c.full_name}</Link></Td>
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
                  <tbody>
                    {r.loans.map((l) => (
                      <Tr key={l.id}>
                        <Td><Link className="text-teal-800 hover:underline" to={`/loans/${l.id}`}>#{l.id}</Link></Td>
                        <Td>{l.client_name}</Td><Td num>{formatMoney(l.amount_kzt)} {t("common.kzt")}</Td><Td><StatusBadge status={l.status} /></Td>
                      </Tr>
                    ))}
                    {r.loans.length === 0 && <EmptyRow cols={4} text={t("common.nothingFound")} />}
                  </tbody>
                </Table>
              </section>
              <section>
                <h2 className="mb-2 text-lg font-semibold">{t("search.payments")} ({r.payments.length})</h2>
                <Table label={t("search.payments")}>
                  <tbody>
                    {r.payments.map((p) => (
                      <Tr key={p.id}>
                        <Td mono>{p.bank_ref}</Td>
                        <Td><Link className="text-teal-800 hover:underline" to={`/loans/${p.loan_id}`}>#{p.loan_id}</Link> · {p.client_name}</Td>
                        <Td>{formatDate(p.paid_at)}</Td><Td num>{formatMoney2(p.amount_kzt)} {t("common.kzt")}</Td>
                      </Tr>
                    ))}
                    {r.payments.length === 0 && <EmptyRow cols={4} text={t("common.nothingFound")} />}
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
