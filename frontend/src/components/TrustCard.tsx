import { ShieldCheck } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import type { Trust } from "../api/types";
import { formatMoney } from "../lib/format";
import { Badge } from "./Badge";
import { Card, Facts } from "./Card";

/** Level, limit and discount of one client. The server calculates everything, this only shows it. */
export function TrustFacts({ trust }: { trust: Trust }) {
  const { t } = useTranslation();
  return (
    <>
      <p className="mb-3 flex flex-wrap items-center gap-2 text-sm">
        <ShieldCheck className="size-5 text-teal-700" aria-hidden="true" />
        <b>{t("trust.levelOf", { level: trust.level })}</b>
        <Badge tone="blue">{t(`trust.levels.${trust.name}`)}</Badge>
        {trust.paused && <Badge tone="red">{t("trust.paused")}</Badge>}
      </p>
      <Facts rows={[
        [t("trust.cleanLoans"), trust.clean_loans],
        [t("trust.limit"), formatMoney(trust.limit_kzt)],
        [t("trust.discount"), t("trust.discountValue", { value: trust.discount_percent })],
      ]} />
      {trust.paused && <p role="status" className="mt-3 text-sm text-red-800">{t("trust.pausedHelp")}</p>}
    </>
  );
}

/** The small card on the client dashboard and on the staff client page. */
export function TrustCard({ trust, title, link }: { trust: Trust; title: string; link?: string }) {
  const { t } = useTranslation();
  return (
    <Card title={title}>
      <TrustFacts trust={trust} />
      {link && <Link className="mt-3 inline-block text-sm font-medium text-teal-800 underline-offset-2 hover:underline" to={link}>{t("trust.open")}</Link>}
    </Card>
  );
}
