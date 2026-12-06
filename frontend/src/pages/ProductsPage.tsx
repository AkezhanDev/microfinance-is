import { Pencil, Plus, Trash2 } from "lucide-react";
import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";

import type { FieldErrors } from "../api/client";
import { useDeleteProduct, useProducts, useSaveProduct } from "../api/hooks";
import type { Product, ProductInput } from "../api/types";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Checkbox, Input } from "../components/Input";
import { ConfirmModal, Modal } from "../components/Modal";
import { ColumnsMenu } from "../components/ColumnsMenu";
import { useColumns } from "../lib/columns";
import { PageHeader } from "../components/PageHeader";
import { QueryBoundary } from "../components/States";
import { EmptyRow, Table, Td, THead, Th, Tr } from "../components/Table";
import { formatMoney } from "../lib/format";
import { runForm } from "../lib/forms";
import { productName } from "../lib/labels";
import { showToast } from "../lib/toast";

const EMPTY: ProductInput = { name: "", rate_percent: "", min_amount_kzt: "", max_amount_kzt: "", min_term_months: 1, max_term_months: 12, is_active: true, description: "", description_ru: "", description_kk: "", early_repayment_fee_percent: "0" };

function ProductForm({ product, onDone }: { product: Product | null; onDone: () => void }) {
  const { t } = useTranslation();
  const save = useSaveProduct(product?.id);
  const [form, setForm] = useState<ProductInput>(product ? { ...product, description: product.description_en } : EMPTY); // `description` is saved as the English text
  const [fields, setFields] = useState<FieldErrors>({});
  const text = (name: keyof ProductInput) => (e: { target: { value: string } }) => setForm({ ...form, [name]: e.target.value });

  async function submit(event: FormEvent) {
    event.preventDefault();
    const body = { ...form, min_term_months: Number(form.min_term_months), max_term_months: Number(form.max_term_months) };
    if (await runForm(() => save.mutateAsync(body), setFields)) {
      showToast("success", product ? t("product.saved") : t("product.created"));
      onDone();
    }
  }

  return (
    <form onSubmit={(e) => void submit(e)} className="space-y-3" noValidate>
      <Input label={t("product.name")} value={form.name} onChange={text("name")} error={fields.name} />
      <Input label={t("product.rate")} value={form.rate_percent} onChange={text("rate_percent")} error={fields.rate_percent} inputMode="decimal" />
      <div className="grid grid-cols-1 gap-3">
        <Input label={t("product.minAmount")} value={form.min_amount_kzt} onChange={text("min_amount_kzt")} error={fields.min_amount_kzt} inputMode="decimal" />
        <Input label={t("product.maxAmount")} value={form.max_amount_kzt} onChange={text("max_amount_kzt")} error={fields.max_amount_kzt} inputMode="decimal" />
        <Input label={t("product.minTerm")} value={form.min_term_months} onChange={text("min_term_months")} error={fields.min_term_months} inputMode="numeric" />
        <Input label={t("product.maxTerm")} value={form.max_term_months} onChange={text("max_term_months")} error={fields.max_term_months} inputMode="numeric" />
      </div>
      <Input label={t("product.descriptionEn")} value={form.description} onChange={text("description")} error={fields.description} maxLength={300} />
      <Input label={t("product.descriptionRu")} value={form.description_ru} onChange={text("description_ru")} error={fields.description_ru} maxLength={300} />
      <Input label={t("product.descriptionKk")} value={form.description_kk} onChange={text("description_kk")} error={fields.description_kk} maxLength={300} hint={t("product.descriptionHint")} />
      <Input label={t("product.earlyFee")} value={form.early_repayment_fee_percent} onChange={text("early_repayment_fee_percent")} error={fields.early_repayment_fee_percent} inputMode="decimal" />
      <Checkbox label={t("product.active")} checked={form.is_active} onChange={(e) => setForm({ ...form, is_active: e.target.checked })} />
      <div className="flex justify-end gap-2">
        <Button variant="secondary" onClick={onDone}>{t("common.cancel")}</Button>
        <Button type="submit" loading={save.isPending}>{t("common.save")}</Button>
      </div>
    </form>
  );
}

export default function ProductsPage() {
  const { t } = useTranslation();
  const cols = useColumns("products");
  const fee = cols.has("fee");
  const query = useProducts();
  const remove = useDeleteProduct();
  const [editing, setEditing] = useState<Product | "new" | null>(null);
  const [deleting, setDeleting] = useState<Product | null>(null);

  async function confirmDelete() {
    try {
      await remove.mutateAsync(deleting!.id);
      showToast("success", t("product.deleted"));
    } catch {
      /* the database text is shown as a toast */
    }
    setDeleting(null);
  }

  return (
    <>
      <PageHeader title={t("product.title")} tip={t("product.help")}
        action={<Button icon={<Plus className="size-4" aria-hidden="true" />} onClick={() => setEditing("new")}>{t("product.new")}</Button>} />
      <QueryBoundary query={query}>
        {(list) => (
          <>
          <ColumnsMenu has={cols.has} toggle={cols.toggle} options={[{ id: "fee", label: t("product.earlyFee") }]} />
          <Table label={t("product.title")}>
            <THead>
              <tr><Th>{t("product.name")}</Th><Th num>{t("product.ratePercent")}</Th><Th num>{t("product.amountRange")}</Th><Th num>{t("product.termRange")}</Th>{fee && <Th num>{t("product.earlyFee")}</Th>}<Th>{t("common.status")}</Th><Th>{t("common.actions")}</Th></tr>
            </THead>
            <tbody>
              {list.map((p) => (
                <Tr key={p.id}>
                  <Td className="min-w-40">
                    <span title={p.name}>{productName(t, p.name)}</span>
                    {p.description && <div className="max-w-xs text-xs font-normal text-slate-500">{p.description}</div>}
                  </Td>
                  <Td num>{p.rate_percent}</Td>
                  {/* the range may wrap after the dash, so the table fits a 1024 px screen */}
                  <Td num className="whitespace-normal"><span className="whitespace-nowrap">{formatMoney(p.min_amount_kzt)} –</span> <span className="whitespace-nowrap">{formatMoney(p.max_amount_kzt)}</span></Td>
                  <Td num>{p.min_term_months} – {p.max_term_months}</Td>
                  {fee && <Td num>{p.early_repayment_fee_percent}</Td>}
                  <Td><Badge tone={p.is_active ? "green" : "slate"}>{p.is_active ? t("product.active") : t("product.inactive")}</Badge></Td>
                  <Td>
                    <div className="flex flex-wrap gap-2">
                      <Button size="sm" variant="secondary" aria-label={`${t("common.edit")} ${p.name}`} icon={<Pencil className="size-3.5" aria-hidden="true" />} onClick={() => setEditing(p)}>{t("common.edit")}</Button>
                      <Button size="sm" variant="dangerOutline" aria-label={`${t("common.delete")} ${p.name}`} icon={<Trash2 className="size-3.5" aria-hidden="true" />} onClick={() => setDeleting(p)}>{t("common.delete")}</Button>
                    </div>
                  </Td>
                </Tr>
              ))}
              {list.length === 0 && <EmptyRow cols={6 + Number(fee)} text={t("common.nothingFound")} />}
            </tbody>
          </Table>
          </>
        )}
      </QueryBoundary>
      <Modal open={editing !== null} title={editing && editing !== "new" ? t("product.edit") : t("product.new")} onClose={() => setEditing(null)}>
        {editing !== null && <ProductForm product={editing === "new" ? null : editing} onDone={() => setEditing(null)} />}
      </Modal>
      <ConfirmModal open={deleting !== null} title={t("common.delete")} text={t("product.deleteAskName", { name: deleting ? productName(t, deleting.name) : "" })} loading={remove.isPending}
        onConfirm={() => confirmDelete()} onCancel={() => setDeleting(null)} />
    </>
  );
}
