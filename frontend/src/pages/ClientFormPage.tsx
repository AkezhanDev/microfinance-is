// "New client" (officer, admin) and "Edit client" (admin).
import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate, useParams } from "react-router-dom";

import type { FieldErrors } from "../api/client";
import { useClient, useCreateClient, useUpdateClient } from "../api/hooks";
import type { ClientInput } from "../api/types";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { Input } from "../components/Input";
import { NotFoundView } from "../components/ErrorViews";
import { PageHeader } from "../components/PageHeader";
import { QueryBoundary } from "../components/States";
import { runForm } from "../lib/forms";
import { routeId } from "../lib/routeId";
import { showToast } from "../lib/toast";

const EMPTY: ClientInput = { iin: "", full_name: "", phone: "", city: "", monthly_income_kzt: "" };

export default function ClientFormPage() {
  const raw = useParams().id; // no id: "/clients/new"
  const id = routeId(raw) ?? 0;
  const existing = useClient(id);
  if (raw === undefined) return <ClientForm id={0} initial={EMPTY} />;
  if (id === 0) return <NotFoundView />; // "/clients/abc/edit" must not open an empty "New client" form
  return <QueryBoundary query={existing}>{(c) => <ClientForm id={id} initial={c} />}</QueryBoundary>;
}

function ClientForm({ id, initial }: { id: number; initial: ClientInput }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const editing = id > 0;
  const create = useCreateClient();
  const update = useUpdateClient(id);
  const [form, setForm] = useState<ClientInput>({
    iin: initial.iin, full_name: initial.full_name, phone: initial.phone, city: initial.city,
    monthly_income_kzt: initial.monthly_income_kzt,
  });
  const [fields, setFields] = useState<FieldErrors>({});
  const set = (name: keyof ClientInput) => (e: { target: { value: string } }) => setForm({ ...form, [name]: e.target.value });

  async function submit(event: FormEvent) {
    event.preventDefault();
    let savedId = id;
    const ok = await runForm(async () => {
      const saved = editing ? await update.mutateAsync(form) : await create.mutateAsync(form);
      savedId = saved.id;
    }, setFields);
    if (ok) {
      showToast("success", editing ? t("client.saved") : t("client.added"));
      navigate(`/clients/${savedId}`);
    }
  }

  return (
    <>
      <PageHeader title={editing ? t("client.edit") : t("client.new")} />
      <Card className="max-w-xl">
        <form onSubmit={(e) => void submit(e)} className="space-y-4" noValidate>
          <Input label={t("client.iin")} value={form.iin} onChange={set("iin")} error={fields.iin} inputMode="numeric" />
          <Input label={t("client.fullName")} value={form.full_name} onChange={set("full_name")} error={fields.full_name} />
          <Input label={t("client.phone")} value={form.phone} onChange={set("phone")} error={fields.phone} inputMode="tel" />
          <Input label={t("client.city")} value={form.city} onChange={set("city")} error={fields.city} />
          <Input label={t("client.income")} value={form.monthly_income_kzt} onChange={set("monthly_income_kzt")} error={fields.monthly_income_kzt} inputMode="decimal" />
          <div className="flex flex-wrap gap-2">
            <Button type="submit" loading={create.isPending || update.isPending}>{t("common.save")}</Button>
            <Button variant="secondary" onClick={() => navigate(-1)}>{t("common.cancel")}</Button>
          </div>
        </form>
      </Card>
    </>
  );
}
