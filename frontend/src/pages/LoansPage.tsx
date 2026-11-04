import { Plus } from "lucide-react";
import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { useLoans } from "../api/hooks";
import { useAuth } from "../auth/AuthContext";
import { Button } from "../components/Button";
import { Input, Select } from "../components/Input";
import { PageHeader } from "../components/PageHeader";
import { Pager } from "../components/Pager";
import { QueryBoundary } from "../components/States";
import { useUrlParams } from "../lib/forms";
import { LoansTable } from "./LoansTable";

const STATUSES = ["applied", "approved", "rejected", "disbursed", "closed"];

export default function LoansPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const url = useUrlParams();
  const [q, setQ] = useState(url.get("q"));
  const [status, setStatus] = useState(url.get("status"));
  const query = useLoans({ q: url.get("q"), status: url.get("status"), page: url.page });

  function submit(event: FormEvent) {
    event.preventDefault();
    url.set({ q: q.trim(), status, page: "" });
  }

  return (
    <>
      <PageHeader
        title={t("loan.listTitle")}
        action={user?.can_new_loan && (
          <Link to="/loans/new"><Button icon={<Plus className="size-4" aria-hidden="true" />}>{t("loan.new")}</Button></Link>
        )}
      />
      <form onSubmit={submit} role="search" className="mb-4 flex flex-wrap items-end gap-2">
        <Input label={t("common.search")} className="min-w-0 flex-1 sm:max-w-sm" type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("loan.searchPlaceholder")} />
        <Select label={t("common.status")} value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">{t("loan.allStatuses")}</option>
          {STATUSES.map((s) => <option key={s} value={s}>{t(`status.${s}`)}</option>)}
        </Select>
        <Button type="submit" variant="secondary">{t("common.search")}</Button>
      </form>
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
