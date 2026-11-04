import { Upload } from "lucide-react";
import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import type { FieldErrors } from "../api/client";
import { useImportCsv } from "../api/hooks";
import type { ImportResult } from "../api/types";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Card, Stat } from "../components/Card";
import { Input } from "../components/Input";
import { PageHeader } from "../components/PageHeader";
import { Table, Td, THead, Th, Tr } from "../components/Table";
import { runForm } from "../lib/forms";
import { showToast } from "../lib/toast";

const SAMPLE = `bank_ref,loan_id,amount_kzt,paid_at
KASPI-0101,101,90000,2026-10-01
HALYK-0102,102,45 000 tg,2026-10-02`;

const tone = { posted: "green", duplicate: "slate", unmatched: "amber", invalid: "red" } as const;

export default function ImportPage() {
  const { t } = useTranslation();
  const upload = useImportCsv();
  const [file, setFile] = useState<File | null>(null);
  const [fields, setFields] = useState<FieldErrors>({});
  const [result, setResult] = useState<ImportResult | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!file) {
      setFields({ file: t("import.chooseFile") });
      return;
    }
    const ok = await runForm(async () => setResult(await upload.mutateAsync(file)), setFields);
    if (ok) showToast("success", t("import.processed"));
  }

  return (
    <>
      <PageHeader title={t("import.title")} />
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <form onSubmit={(e) => void submit(e)} className="space-y-4" noValidate>
            <Input
              label={t("import.file")}
              type="file"
              accept=".csv,text/csv"
              error={fields.file}
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
            <Button type="submit" loading={upload.isPending} icon={<Upload className="size-4" aria-hidden="true" />}>{t("import.submit")}</Button>
          </form>
        </Card>
        <Card title={t("import.format")}>
          <pre className="overflow-x-auto rounded bg-slate-100 p-2 font-mono text-xs text-slate-700">{SAMPLE}</pre>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-600">
            <li>{t("import.noDouble")}</li>
            <li>{t("import.problems")}</li>
          </ul>
        </Card>
      </div>

      {result && (
        <section aria-live="polite">
          <h2 className="mt-6 mb-2 text-lg font-semibold">{t("import.result")}</h2>
          <div className="mb-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat value={result.posted} label={t("import.posted")} />
            <Stat value={result.duplicates} label={t("import.duplicates")} />
            <Stat value={result.unmatched} label={t("import.unmatched")} />
            <Stat value={result.invalid} label={t("import.invalid")} />
          </div>
          <Table label={t("import.result")}>
            <THead><tr><Th>{t("import.line")}</Th><Th>{t("import.outcome")}</Th><Th>{t("common.details")}</Th></tr></THead>
            <tbody>
              {result.lines.map((line) => (
                <Tr key={line.line}>
                  <Td>{line.line}</Td>
                  <Td><Badge tone={tone[line.outcome]}>{t(`import.outcomes.${line.outcome}`)}</Badge></Td>
                  <Td mono>{line.message}</Td>
                </Tr>
              ))}
            </tbody>
          </Table>
          {result.unmatched > 0 && (
            <Link to="/payments/unmatched" className="mt-3 inline-block"><Button variant="secondary">{t("import.openUnmatched")}</Button></Link>
          )}
        </section>
      )}
    </>
  );
}
