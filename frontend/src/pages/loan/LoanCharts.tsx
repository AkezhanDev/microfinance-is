import { useTranslation } from "react-i18next";

import type { LoanDetail } from "../../api/types";
import { Card } from "../../components/Card";
import { ProgressChart } from "../../components/charts/ProgressChart";
import { ScheduleChart } from "../../components/charts/ScheduleChart";

/** Two charts for the client: how much principal is paid, and the payment schedule. Only for a loan that has a plan. */
export function LoanCharts({ loan }: { loan: LoanDetail }) {
  const { t } = useTranslation();
  if (!loan.principal || loan.installments.length === 0) return null;
  return (
    <div className="mt-4 grid gap-4 md:grid-cols-2">
      <Card title={t("charts.progressTitle")}><ProgressChart principal={loan.principal} /></Card>
      <Card title={t("charts.scheduleTitle")}><ScheduleChart installments={loan.installments} /></Card>
    </div>
  );
}
