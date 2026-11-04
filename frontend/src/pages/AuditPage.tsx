import { useTranslation } from "react-i18next";

import { useAudit } from "../api/hooks";
import { PageHeader } from "../components/PageHeader";
import { Pager } from "../components/Pager";
import { QueryBoundary } from "../components/States";
import { useUrlParams } from "../lib/forms";
import { AuditTable } from "./AuditTable";

export default function AuditPage() {
  const { t } = useTranslation();
  const url = useUrlParams();
  const query = useAudit({ page: url.page });
  return (
    <>
      <PageHeader title={t("audit.title")} subtitle={t("audit.help")} />
      <QueryBoundary query={query}>
        {(page) => (
          <>
            <AuditTable rows={page.results} />
            <Pager page={page.page} pages={page.pages} count={page.count} onPage={(p) => url.set({ page: String(p) })} />
          </>
        )}
      </QueryBoundary>
    </>
  );
}
