import { AlertTriangle, Download } from "lucide-react";
import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";

import { useCollections, useDownloadLateCsv } from "../api/hooks";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Input } from "../components/Input";
import { PageHeader } from "../components/PageHeader";
import { QueryBoundary } from "../components/States";
import { EmptyRow, Table, Td, THead, Th, Tr } from "../components/Table";
import { formatMoney } from "../lib/format";
import { useUrlParams } from "../lib/forms";

/** "Min days late". It starts from the address; the key on it brings the old value back after Back. */
function MinDaysForm({ value, onFilter }: { value: string; onFilter: (minDays: string) => void }) {
  const { t } = useTranslation();
  const [minDays, setMinDays] = useState(value);
  function submit(event: FormEvent) {
    event.preventDefault();
    onFilter(minDays);
  }
  return (
    <form onSubmit={submit} className="mb-4 flex flex-wrap items-end gap-2">
      <Input label={t("collections.minDays")} type="number" min={0} className="w-40" value={minDays} onChange={(e) => setMinDays(e.target.value)} />
      <Button type="submit" variant="secondary">{t("common.filter")}</Button>
    </form>
  );
}

export default function CollectionsPage() {
  const { t } = useTranslation();
  const url = useUrlParams();
  const query = useCollections({ min_days: url.get("min_days") });
  const csv = useDownloadLateCsv();

  return (
    <>
      <PageHeader
        title={t("collections.title")}
        tip={t("collections.help")}
        action={<Button variant="secondary" loading={csv.isPending} icon={<Download className="size-4" aria-hidden="true" />} onClick={() => csv.mutate(url.get("min_days"))}>{t("collections.csv")}</Button>}
      />
      <MinDaysForm key={url.get("min_days")} value={url.get("min_days")} onFilter={(minDays) => url.set({ min_days: minDays })} />
      <QueryBoundary query={query}>
        {({ results }) => (
          <Table label={t("collections.title")}>
            <THead>
              <tr>
                <Th>{t("common.client")}</Th><Th>{t("client.phone")}</Th><Th>{t("common.loanHeader")}</Th>
                <Th num>{t("collections.overdue")}</Th><Th num>{t("collections.daysLate")}</Th>
              </tr>
            </THead>
            <tbody>
              {results.map((r) => (
                <Tr key={r.loan_id} late={r.days_past_due > 30}>
                  <Td>{r.full_name}</Td><Td>{r.phone}</Td><Td>#{r.loan_id}</Td>
                  <Td num>{formatMoney(r.overdue_amount)}</Td><Td num><Badge tone="red" icon={AlertTriangle}>{String(r.days_past_due)}</Badge></Td>
                </Tr>
              ))}
              {results.length === 0 && <EmptyRow cols={5} text={t("collections.noLate")} />}
            </tbody>
          </Table>
        )}
      </QueryBoundary>
    </>
  );
}
