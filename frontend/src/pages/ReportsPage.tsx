import { useTranslation } from "react-i18next";

import { useReports } from "../api/hooks";
import { StatusBadge } from "../components/Badge";
import { Card, Stat } from "../components/Card";
import { PageHeader } from "../components/PageHeader";
import { QueryBoundary } from "../components/States";
import { EmptyRow, Table, Td, THead, Th, Tr } from "../components/Table";
import { formatMoney, withUnit } from "../lib/format";

export default function ReportsPage() {
  const { t } = useTranslation();
  const query = useReports();
  return (
    <>
      <PageHeader title={t("reports.title")} tip={t("reports.help")} />
      <QueryBoundary query={query}>
        {(r) => {
          const max = Math.max(1, ...r.by_status.map((row) => row.count));
          return (
            <>
              <div className="mb-5 grid grid-cols-2 gap-3 lg:grid-cols-4">
                <Stat value={r.summary.active_loans} label={t("reports.activeLoans")} />
                <Stat value={withUnit(formatMoney(r.summary.outstanding), t("common.kzt"))} label={t("reports.outstanding")} />
                <Stat value={r.summary.late_loans} label={t("reports.lateLoans")} />
                <Stat value={`${r.summary.par30_percent}%`} label={`${t("reports.par30")} · ${withUnit(formatMoney(r.summary.par30_amount), t("common.kzt"))}`} />
              </div>
              <div className="grid gap-4 md:grid-cols-2">
                <Card title={t("reports.byStatus")}>
                  <Table bare label={t("reports.byStatus")}>
                    <THead><tr><Th>{t("common.status")}</Th><Th>{t("reports.loans")}</Th><Th num>{t("reports.amount")}</Th></tr></THead>
                    <tbody>
                      {r.by_status.map((row) => (
                        <Tr key={row.status}>
                          <Td><StatusBadge status={row.status} /></Td>
                          <Td>
                            <div className="flex items-center gap-2">
                              <div className="h-2 w-28 rounded bg-slate-200" aria-hidden="true"><div className="h-2 rounded bg-teal-700" style={{ width: `${(row.count / max) * 100}%` }} /></div>
                              {row.count}
                            </div>
                          </Td>
                          <Td num>{formatMoney(row.total)}</Td>
                        </Tr>
                      ))}
                      {r.by_status.length === 0 && <EmptyRow cols={3} text={t("common.noData")} />}
                    </tbody>
                  </Table>
                </Card>
                <Card title={t("reports.byOfficer")}>
                  <Table bare label={t("reports.byOfficer")}>
                    <THead><tr><Th>{t("reports.officer")}</Th><Th num>{t("reports.loans")}</Th><Th num>{t("reports.amount")}</Th></tr></THead>
                    <tbody>
                      {r.by_officer.map((row) => <Tr key={row.officer}><Td>{row.officer}</Td><Td num>{row.count}</Td><Td num>{formatMoney(row.total)}</Td></Tr>)}
                      {r.by_officer.length === 0 && <EmptyRow cols={3} text={t("common.noData")} />}
                    </tbody>
                  </Table>
                </Card>
              </div>
              <Card className="mt-4" title={t("reports.lateByOfficer")}>
                <Table bare label={t("reports.lateByOfficer")}>
                  <THead><tr><Th>{t("reports.officer")}</Th><Th num>{t("reports.lateLoans")}</Th><Th num>{t("reports.overdue")}</Th></tr></THead>
                  <tbody>
                    {r.late_by_officer.map((row) => <Tr key={row.officer}><Td>{row.officer}</Td><Td num>{row.count}</Td><Td num>{formatMoney(row.late)}</Td></Tr>)}
                    {r.late_by_officer.length === 0 && <EmptyRow cols={3} text={t("collections.noLate")} />}
                  </tbody>
                </Table>
              </Card>
            </>
          );
        }}
      </QueryBoundary>
    </>
  );
}
