import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate, useSearchParams } from "react-router-dom";

import type { FieldErrors } from "../api/client";
import { useClientOptions, useClientTrust, useCreateLoan, useProducts } from "../api/hooks";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { Input, Select } from "../components/Input";
import { PageHeader } from "../components/PageHeader";
import { ErrorBox, QueryBoundary } from "../components/States";
import { EmptyRow, Table, Td, THead, Th, Tr } from "../components/Table";
import { formatMoney } from "../lib/format";
import { runForm } from "../lib/forms";
import { productName } from "../lib/labels";
import { showToast } from "../lib/toast";
import { InfoTip } from "../components/InfoTip";

export default function LoanNewPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const clients = useClientOptions();
  const products = useProducts(true);
  const create = useCreateLoan();
  const [client, setClient] = useState(params.get("client") ?? "");
  const [product, setProduct] = useState("");
  const [amount, setAmount] = useState("");
  const [term, setTerm] = useState("");
  const [fields, setFields] = useState<FieldErrors>({});
  const chosen = products.data?.find((p) => String(p.id) === product);
  const trust = useClientTrust(Number(client));
  // Advice only: the server never blocks a loan because of the limit. React just shows the warning.
  const overLimit = !!trust.data && /^\d+$/.test(amount) && Number(amount) > Number(trust.data.limit_kzt);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!client || !product) {  // nothing chosen yet: show the message here, not an error of the server for id 0
      setFields({ ...(client ? {} : { client: t("common.required") }), ...(product ? {} : { product: t("common.required") }) });
      return;
    }
    let newId = 0;
    const ok = await runForm(async () => {
      const loan = await create.mutateAsync({ client: Number(client), product: Number(product), amount_kzt: amount, term_months: Number(term) });
      newId = loan.id;
    }, setFields);
    if (ok) {
      showToast("success", t("loan.created"));
      navigate(`/loans/${newId}`); // the score and its reasons are shown on the loan page
    }
  }

  // While a list loads, its select says so and is disabled. If the client list fails, a message with "Try again" is shown
  // above the form; the product list shows its own message in the product card.
  return (
    <>
      <PageHeader title={t("loan.new")} />
      {clients.isError && (
        <div className="mb-4">
          <ErrorBox error={clients.error} onRetry={() => void clients.refetch()} />
        </div>
      )}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <form onSubmit={(e) => void submit(e)} className="space-y-4" noValidate>
            <Select label={t("common.client")} value={client} onChange={(e) => setClient(e.target.value)} error={fields.client}
              disabled={clients.isPending} aria-busy={clients.isPending}>
              <option value="">{clients.isPending ? t("common.loading") : t("loan.selectClient")}</option>
              {clients.data?.map((c) => <option key={c.id} value={c.id}>{c.full_name}</option>)}
            </Select>
            <Select label={t("loan.product")} value={product} onChange={(e) => setProduct(e.target.value)} error={fields.product}
              disabled={products.isPending} aria-busy={products.isPending}>
              <option value="">{products.isPending ? t("common.loading") : t("loan.selectProduct")}</option>
              {products.data?.map((p) => <option key={p.id} value={p.id}>{productName(t, p.name)}</option>)}
            </Select>
            {chosen && (
              <p className="-mt-2 text-sm text-slate-600">
                {chosen.description} {t("product.feeNote", { fee: chosen.early_repayment_fee_percent })}
              </p>
            )}
            {trust.data && (
              <p className="-mt-2 text-sm text-slate-700" data-testid="trust-line">
                {t("trust.newLoanLine", {
                  level: trust.data.level, name: t(`trust.levels.${trust.data.name}`),
                  limit: formatMoney(trust.data.limit_kzt), discount: trust.data.discount_percent,
                })}
                {trust.data.paused && <> {t("trust.pausedStaff")}</>}
              </p>
            )}
            <Input label={t("loan.amount")} value={amount} onChange={(e) => setAmount(e.target.value)} error={fields.amount_kzt} inputMode="decimal" />
            {overLimit && trust.data && (
              <p role="status" className="-mt-2 text-sm font-medium text-amber-900" data-testid="over-limit">
                {t("trust.overLimit", { limit: formatMoney(trust.data.limit_kzt) })}
              </p>
            )}
            <Input label={t("loan.term")} value={term} onChange={(e) => setTerm(e.target.value)} error={fields.term_months} inputMode="numeric" />
            <div className="flex flex-wrap gap-2">
              <Button type="submit" loading={create.isPending}>{t("common.save")}</Button>
              <Button variant="secondary" onClick={() => navigate(-1)}>{t("common.cancel")}</Button>
            </div>
          </form>
        </Card>
        <Card title={t("loan.products")}>
          <QueryBoundary query={products}>
            {(list) => (
              <Table bare label={t("loan.products")}>
                <THead><tr><Th>{t("common.name")}</Th><Th num>{t("product.ratePercent")}</Th><Th num>{t("loan.amount")}</Th><Th num>{t("loan.term")}</Th></tr></THead>
                <tbody>
                  {list.map((p) => (
                    <Tr key={p.id}>
                      <Td>{productName(t, p.name)}</Td><Td num>{p.rate_percent}</Td>
                      <Td num>{formatMoney(p.min_amount_kzt)} – {formatMoney(p.max_amount_kzt)}</Td>
                      <Td num>{p.min_term_months} – {p.max_term_months}</Td>
                    </Tr>
                  ))}
                  {list.length === 0 && <EmptyRow cols={4} text={t("common.nothingFound")} />}
                </tbody>
              </Table>
            )}
          </QueryBoundary>
          <InfoTip text={t("loan.rateFromProduct")} />
        </Card>
      </div>
    </>
  );
}
