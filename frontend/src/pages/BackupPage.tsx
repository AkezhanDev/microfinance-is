import { Download } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { useBackupInfo, useDownloadBackup } from "../api/hooks";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { PageHeader } from "../components/PageHeader";
import { QueryBoundary } from "../components/States";
import { formatDateTime } from "../lib/format";
import { showToast } from "../lib/toast";
import { AuditTable } from "./AuditTable";
import { InfoTip } from "../components/InfoTip";

export default function BackupPage() {
  const { t } = useTranslation();
  const info = useBackupInfo();
  const download = useDownloadBackup();

  async function run() {
    try {
      await download.mutateAsync();
      showToast("success", t("backup.done"));
    } catch {
      /* the error is shown as a toast */
    }
  }

  return (
    <>
      <PageHeader title={t("backup.title")} />
      <div className="grid gap-4 md:grid-cols-2">
        <Card title={t("backup.download")}>
          <InfoTip className="mb-3" text={t("backup.downloadHelp")} />
          {/* a div, not a p: the loading and error views inside are blocks */}
          <div className="mb-3 text-sm font-medium text-slate-800" data-testid="last-backup">
            <QueryBoundary query={info}>
              {(d) => <>{d.last_backup ? t("backup.lastBackup", { when: formatDateTime(d.last_backup.created_at), who: d.last_backup.user ?? "-" }) : t("backup.noBackup")}</>}
            </QueryBoundary>
          </div>
          <Button loading={download.isPending} icon={<Download className="size-4" aria-hidden="true" />} onClick={() => void run()}>{t("backup.button")}</Button>
        </Card>
        <Card title={t("backup.restore")}>
          <InfoTip className="mb-3" text={t("backup.restoreHelp")} />
          <pre tabIndex={0} className="overflow-x-auto rounded-xl bg-slate-100 p-2 font-mono text-xs">{"python manage.py backup\npython manage.py restore backups/FILE.json"}</pre>
        </Card>
      </div>
      <h2 className="mt-6 mb-2 text-lg font-semibold">{t("backup.last")}</h2>
      <QueryBoundary query={info}>{(d) => <AuditTable rows={d.audit_rows} />}</QueryBoundary>
      <p className="mt-3"><Link className="font-medium text-teal-800 hover:underline" to="/audit">{t("backup.fullLog")}</Link></p>
    </>
  );
}
