import { useTranslation } from "react-i18next";

import type { AuditRow } from "../api/types";
import { EmptyRow, Table, Td, THead, Th, Tr } from "../components/Table";
import { formatDateTime } from "../lib/format";
import { objectTypeName } from "../lib/labels";

/** A translated label for an action code. The raw code stays in the tooltip. Unknown code: show the code. */
export function ActionLabel({ code }: { code: string }) {
  const { t } = useTranslation();
  return <span title={code}>{t(`audit.action.${code}`, { defaultValue: code })}</span>;
}

export function AuditTable({ rows }: { rows: AuditRow[] }) {
  const { t } = useTranslation();
  return (
    <Table label={t("audit.title")}>
      <THead>
        <tr><Th>{t("common.time")}</Th><Th>{t("common.user")}</Th><Th>{t("audit.actionHeader")}</Th><Th>{t("audit.object")}</Th><Th>{t("common.details")}</Th></tr>
      </THead>
      <tbody>
        {rows.map((a) => (
          <Tr key={a.id}>
            <Td className="whitespace-nowrap">{formatDateTime(a.created_at)}</Td><Td>{a.user ?? "-"}</Td><Td><ActionLabel code={a.action} /></Td>
            <Td><span title={a.object_type || undefined}>{objectTypeName(t, a.object_type)}</span> {a.object_id}</Td><Td>{a.detail}</Td>
          </Tr>
        ))}
        {rows.length === 0 && <EmptyRow cols={5} text={t("common.nothingYet")} />}
      </tbody>
    </Table>
  );
}
