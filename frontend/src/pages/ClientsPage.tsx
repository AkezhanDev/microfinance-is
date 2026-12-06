import { Plus } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { useClients } from "../api/hooks";
import { useAuth } from "../auth/AuthContext";
import { ButtonLink } from "../components/ButtonLink";
import { PageHeader } from "../components/PageHeader";
import { SearchForm } from "../components/SearchForm";
import { Pager } from "../components/Pager";
import { QueryBoundary } from "../components/States";
import { EmptyRow, Table, Td, THead, Th, Tr } from "../components/Table";
import { formatMoney } from "../lib/format";
import { useUrlParams } from "../lib/forms";

export default function ClientsPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const url = useUrlParams();
  const query = useClients({ q: url.get("q"), page: url.page });

  return (
    <>
      <PageHeader
        title={t("client.listTitle")}
        action={user?.can_new_client && (
          <ButtonLink to="/clients/new" icon={<Plus className="size-4" aria-hidden="true" />}>{t("client.new")}</ButtonLink>
        )}
      />
      <SearchForm key={url.get("q")} value={url.get("q")} placeholder={t("client.searchPlaceholder")} onSearch={(q) => url.set({ q, page: "" })} />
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
