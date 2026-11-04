import { Plus } from "lucide-react";
import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { useClients } from "../api/hooks";
import { useAuth } from "../auth/AuthContext";
import { Button } from "../components/Button";
import { Input } from "../components/Input";
import { PageHeader } from "../components/PageHeader";
import { Pager } from "../components/Pager";
import { QueryBoundary } from "../components/States";
import { EmptyRow, Table, Td, THead, Th, Tr } from "../components/Table";
import { formatMoney } from "../lib/format";
import { useUrlParams } from "../lib/forms";

export default function ClientsPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const url = useUrlParams();
  const [q, setQ] = useState(url.get("q"));
  const query = useClients({ q: url.get("q"), page: url.page });

  function submit(event: FormEvent) {
    event.preventDefault();
    url.set({ q: q.trim(), page: "" });
  }

  return (
    <>
      <PageHeader
        title={t("client.listTitle")}
        action={user?.can_new_client && (
          <Link to="/clients/new"><Button icon={<Plus className="size-4" aria-hidden="true" />}>{t("client.new")}</Button></Link>
        )}
      />
      <form onSubmit={submit} role="search" className="mb-4 flex flex-wrap items-end gap-2">
        <Input label={t("common.search")} className="min-w-0 flex-1 sm:max-w-sm" type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("client.searchPlaceholder")} />
        <Button type="submit" variant="secondary">{t("common.search")}</Button>
      </form>
      <QueryBoundary query={query}>
        {(page) => (
          <>
            <Table label={t("client.listTitle")}>
              <THead>
                <tr>
                  <Th>#</Th><Th>{t("client.fullName")}</Th><Th>{t("client.iin")}</Th><Th>{t("client.phone")}</Th><Th>{t("client.city")}</Th><Th num>{t("client.income")}</Th>
                </tr>
              </THead>
              <tbody>
                {page.results.map((c) => (
                  <Tr key={c.id}>
                    <Td>{c.id}</Td>
                    <Td><Link className="font-medium text-teal-800 hover:underline" to={`/clients/${c.id}`}>{c.full_name}</Link></Td>
                    <Td mono>{c.masked_iin}</Td><Td>{c.phone}</Td><Td>{c.city}</Td><Td num>{formatMoney(c.monthly_income_kzt)}</Td>
                  </Tr>
                ))}
                {page.results.length === 0 && <EmptyRow cols={6} text={t("common.nothingFound")} />}
              </tbody>
            </Table>
            <Pager page={page.page} pages={page.pages} count={page.count} onPage={(p) => url.set({ page: String(p) })} />
          </>
        )}
      </QueryBoundary>
    </>
  );
}
