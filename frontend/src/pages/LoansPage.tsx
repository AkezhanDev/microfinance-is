import { Plus } from "lucide-react";
import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";

import { useLoans } from "../api/hooks";
import { useAuth } from "../auth/AuthContext";
import { Button } from "../components/Button";
import { ButtonLink } from "../components/ButtonLink";
import { Input, Select } from "../components/Input";
import { PageHeader } from "../components/PageHeader";
import { Pager } from "../components/Pager";
import { QueryBoundary } from "../components/States";
import { useUrlParams } from "../lib/forms";
import { LoansTable } from "./LoansTable";

const STATUSES = ["applied", "approved", "rejected", "disbursed", "closed"];

/** Text and status. It starts from the address; the page gives it a key, so Back shows the old filter again. */
function Filters({ q: startQ, status: startStatus, onSearch }: { q: string; status: string; onSearch: (q: string, status: string) => void }) {
  const { t } = useTranslation();
  const [q, setQ] = useState(startQ);
  const [status, setStatus] = useState(startStatus);
  function submit(event: FormEvent) {
    event.preventDefault();
    onSearch(q.trim(), status);
  }
  return (
    <form onSubmit={submit} role="search" className="mb-4 flex flex-wrap items-end gap-2">
      <Input label={t("common.search")} className="w-full sm:w-auto sm:min-w-64 sm:max-w-sm sm:flex-1" type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("loan.searchPlaceholder")} />
      <Select label={t("common.status")} value={status} onChange={(e) => setStatus(e.target.value)}>
        <option value="">{t("loan.allStatuses")}</option>
        {STATUSES.map((s) => <option key={s} value={s}>{t(`status.${s}`)}</option>)}
      </Select>
      <Button type="submit" variant="secondary">{t("common.search")}</Button>
    </form>
  );
}

export default function LoansPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const url = useUrlParams();
  const query = useLoans({ q: url.get("q"), status: url.get("status"), page: url.page });

  return (
    <>
      <PageHeader
        title={t("loan.listTitle")}
        action={user?.can_new_loan && (
          <ButtonLink to="/loans/new" icon={<Plus className="size-4" aria-hidden="true" />}>{t("loan.new")}</ButtonLink>
        )}
      />
      <Filters key={`${url.get("q")}|${url.get("status")}`} q={url.get("q")} status={url.get("status")}
        onSearch={(q, status) => url.set({ q, status, page: "" })} />
      <QueryBoundary query={query}>
        {(page) => (
          <>
            <LoansTable loans={page.results} />
            <Pager page={page.page} pages={page.pages} count={page.count} onPage={(p) => url.set({ page: String(p) })} />
          </>
        )}
      </QueryBoundary>
    </>
  );
}
