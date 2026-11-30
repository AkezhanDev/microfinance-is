import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import type { LoanRow } from "../api/types";
import { StatusBadge } from "../components/Badge";
import { EmptyRow, Table, Td, THead, Th, Tr } from "../components/Table";
import { ColumnsMenu } from "../components/ColumnsMenu";
import { useColumns } from "../lib/columns";
import { formatMoney } from "../lib/format";

/** The loan table used by the loan list and the client page. */
export function LoansTable({ loans }: { loans: LoanRow[] }) {
  const { t } = useTranslation();
  const cols = useColumns("loans");
  const product = cols.has("product"), term = cols.has("term");
  return (
    <>
    <ColumnsMenu has={cols.has} toggle={cols.toggle} options={[{ id: "product", label: t("loan.product") }, { id: "term", label: t("loan.term") }]} />
    <Table label={t("loan.listTitle")}>
      <THead>
        <tr>
          <Th>#</Th><Th>{t("common.client")}</Th>{product && <Th>{t("loan.product")}</Th>}<Th num>{t("loan.amount")}</Th>{term && <Th num>{t("loan.term")}</Th>}
          <Th>{t("common.status")}</Th><Th num>{t("loan.balance")}</Th><Th num>{t("loan.daysLate")}</Th>
        </tr>
      </THead>
      <tbody>
        {loans.map((loan) => (
          <Tr key={loan.id} late={!!loan.days_past_due && loan.status === "disbursed"}>
            <Td><Link className="font-medium text-teal-800 hover:underline" to={`/loans/${loan.id}`}>#{loan.id}</Link></Td>
            <Td>{loan.client_name}</Td>{product && <Td>{loan.product}</Td>}
            <Td num>{formatMoney(loan.amount_kzt)}</Td>{term && <Td num>{loan.term_months}</Td>}
            <Td><StatusBadge status={loan.status} /></Td>
            <Td num>{formatMoney(loan.balance)}</Td>
            <Td num>{loan.days_past_due ?? "-"}</Td>
          </Tr>
        ))}
        {loans.length === 0 && <EmptyRow cols={6 + Number(product) + Number(term)} text={t("common.nothingFound")} />}
      </tbody>
    </Table>
    </>
  );
}
