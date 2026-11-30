import { useTranslation } from "react-i18next";

import type { LoanDetail } from "../../api/types";
import { StatusBadge } from "../../components/Badge";
import { Table, Td, THead, Th, Tr } from "../../components/Table";
import { ColumnsMenu } from "../../components/ColumnsMenu";
import { useColumns } from "../../lib/columns";
import { formatDate, formatMoney2 } from "../../lib/format";

export function PlanTable({ loan }: { loan: LoanDetail }) {
  const { t } = useTranslation();
  const cols = useColumns("plan");
  const split = cols.has("split");
  if (loan.installments.length === 0) return null;
  return (
    <>
      <h2 className="mt-6 mb-2 text-lg font-semibold">{t("loan.plan")}</h2>
      <ColumnsMenu has={cols.has} toggle={cols.toggle} options={[{ id: "split", label: `${t("loan.principal")} / ${t("loan.interest")}` }]} />
      <Table label={t("loan.plan")}>
        <THead>
          <tr>
            <Th>#</Th><Th>{t("loan.dueDate")}</Th>{split && <><Th num>{t("loan.principal")}</Th><Th num>{t("loan.interest")}</Th></>}
            <Th num>{t("loan.amountDue")}</Th><Th num>{t("loan.paidKzt")}</Th><Th>{t("common.status")}</Th>
          </tr>
        </THead>
        <tbody>
          {loan.installments.map((i) => (
            <Tr key={i.number} late={i.status === "late"}>
              <Td>{i.number}</Td><Td>{formatDate(i.due_date)}</Td>
              {split && <><Td num>{formatMoney2(i.principal_kzt)}</Td><Td num>{formatMoney2(i.interest_kzt)}</Td></>}
              <Td num>{formatMoney2(i.amount_due_kzt)}</Td><Td num>{formatMoney2(i.paid_kzt)}</Td>
              <Td><StatusBadge status={i.status} /></Td>
            </Tr>
          ))}
        </tbody>
      </Table>
    </>
  );
}

export function PaymentsTable({ loan }: { loan: LoanDetail }) {
  const { t } = useTranslation();
  if (loan.payments.length === 0) return null;
  return (
    <>
      <h2 className="mt-6 mb-2 text-lg font-semibold">{t("loan.payments")}</h2>
      <Table label={t("loan.payments")}>
        <THead><tr><Th>{t("loan.paidOn")}</Th><Th>{t("loan.bankRef")}</Th><Th num>{t("loan.amount")}</Th></tr></THead>
        <tbody>
          {loan.payments.map((p) => (
            <Tr key={p.id}><Td>{formatDate(p.paid_at)}</Td><Td mono>{p.bank_ref}</Td><Td num>{formatMoney2(p.amount_kzt)}</Td></Tr>
          ))}
        </tbody>
      </Table>
    </>
  );
}
