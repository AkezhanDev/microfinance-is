import { Pencil, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate, useParams } from "react-router-dom";

import { useClient, useClientTrust, useDeleteClient } from "../api/hooks";
import { useAuth } from "../auth/AuthContext";
import { Button } from "../components/Button";
import { ButtonLink } from "../components/ButtonLink";
import { Card, Facts, Money } from "../components/Card";
import { NotFoundView } from "../components/ErrorViews";
import { ConfirmModal } from "../components/Modal";
import { PageHeader } from "../components/PageHeader";
import { QueryBoundary } from "../components/States";
import { TrustCard } from "../components/TrustCard";
import { formatDate, formatMoney } from "../lib/format";
import { routeId } from "../lib/routeId";
import { showToast } from "../lib/toast";
import { LoansTable } from "./LoansTable";

export default function ClientDetailPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const navigate = useNavigate();
  const id = routeId(useParams().id) ?? 0;
  const query = useClient(id);
  const remove = useDeleteClient();
  const trust = useClientTrust(id);
  const [asking, setAsking] = useState(false);
  const isAdmin = user?.role === "admin";
  if (id === 0) return <NotFoundView />; // "/clients/abc" or "/clients/0": no request, a clear 404

  async function confirmDelete() {
    try {
      await remove.mutateAsync(id);
      showToast("success", t("client.deleted"));
      navigate("/clients");
    } catch {
      setAsking(false); // the error text from the database is shown as a toast
    }
  }

  return (
    <QueryBoundary query={query}>
      {(c) => (
        <>
          <PageHeader
            title={c.full_name}
            subtitle={`${t("client.number")} #${c.id}`}
            action={
              <div className="flex flex-wrap gap-2">
                {user?.can_new_loan && (
                  <ButtonLink to={`/loans/new?client=${c.id}`} icon={<Plus className="size-4" aria-hidden="true" />}>{t("loan.new")}</ButtonLink>
                )}
                {isAdmin && (
                  <>
                    <ButtonLink to={`/clients/${c.id}/edit`} variant="secondary" icon={<Pencil className="size-4" aria-hidden="true" />}>{t("common.edit")}</ButtonLink>
                    <Button variant="dangerOutline" icon={<Trash2 className="size-4" aria-hidden="true" />} onClick={() => setAsking(true)}>{t("common.delete")}</Button>
                  </>
                )}
              </div>
            }
          />
          <div className="mb-5 grid gap-4 md:grid-cols-2">
          <Card>
            <Facts rows={[
              [t("client.iin"), <span className="font-mono" key="iin">{c.iin}</span>],
              [t("client.phone"), c.phone],
              [t("client.city"), c.city],
              [t("client.incomeFact"), <Money key="m" value={formatMoney(c.monthly_income_kzt)} unit={t("common.kzt")} />],
              [t("client.created"), formatDate(c.created_at)],
            ]} />
          </Card>
          {trust.data && <TrustCard trust={trust.data} title={t("trust.staffTitle")} />}
          </div>
          <h2 className="mb-2 text-lg font-semibold">{t("common.loans")}</h2>
          <LoansTable loans={c.loans} />
          <ConfirmModal open={asking} title={t("common.delete")} text={t("client.deleteAskName", { name: c.full_name })} loading={remove.isPending}
            onConfirm={() => confirmDelete()} onCancel={() => setAsking(false)} />
        </>
      )}
    </QueryBoundary>
  );
}
