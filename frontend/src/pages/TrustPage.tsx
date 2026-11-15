import { useState } from "react";
import { useTranslation } from "react-i18next";

import { useMyTrust } from "../api/hooks";
import type { Trust } from "../api/types";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { PageHeader } from "../components/PageHeader";
import { QueryBoundary } from "../components/States";
import { TrustFacts } from "../components/TrustCard";
import { cn } from "../lib/cn";
import { formatMoney } from "../lib/format";

function Ladder({ trust }: { trust: Trust }) {
  const { t } = useTranslation();
  return (
    <ol className="space-y-2" aria-label={t("trust.ladder")}>
      {[...trust.ladder].reverse().map((step) => {
        const here = step.level === trust.level;
        return (
          <li
            key={step.level}
            aria-current={here ? "step" : undefined}
            className={cn(
              "flex flex-wrap items-center justify-between gap-2 rounded-md border px-3 py-2 text-sm",
              here ? "border-teal-700 bg-teal-50 font-semibold" : "border-slate-200 bg-white",
            )}
          >
            <span>{t("trust.levelOf", { level: step.level })} · {t(`trust.levels.${step.name}`)}</span>
            <span className="flex flex-wrap items-center gap-2">
              {formatMoney(step.limit_kzt)} {t("common.kzt")} · {t("trust.discountValue", { value: step.discount_percent })}
              {here && <Badge tone="green">{t("trust.here")}</Badge>}
            </span>
          </li>
        );
      })}
    </ol>
  );
}

function WhatIf({ now }: { now: Trust }) {
  const { t } = useTranslation();
  const [extra, setExtra] = useState(1);
  const query = useMyTrust(extra);
  const guess = query.data;
  return (
    <Card title={t("trust.whatIf")}>
      <div role="group" aria-label={t("trust.whatIfLabel")} className="flex flex-wrap items-center gap-2">
        <span className="text-sm text-slate-700">{t("trust.whatIfLabel")}:</span>
        {[0, 1, 2, 3, 4].map((n) => (
          <Button key={n} size="sm" variant={n === extra ? "primary" : "secondary"} aria-pressed={n === extra} onClick={() => setExtra(n)}>
            {n}
          </Button>
        ))}
      </div>
      <p role="status" className="mt-3 text-sm">
        {guess
          ? t("trust.whatIfResult", {
              level: guess.level, name: t(`trust.levels.${guess.name}`), limit: formatMoney(guess.limit_kzt), discount: guess.discount_percent,
            })
          : t("common.loading")}
      </p>
      {extra === 0 && now.paused && <p className="mt-1 text-sm text-red-800">{t("trust.pausedHelp")}</p>}
    </Card>
  );
}

export default function TrustPage() {
  const { t } = useTranslation();
  const query = useMyTrust(0);
  return (
    <QueryBoundary query={query}>
      {(trust) => (
        <>
          <PageHeader title={t("trust.title")} subtitle={t("trust.intro")} />
          <div className="grid gap-4 lg:grid-cols-2">
            <Card title={t("trust.progress")}>
              <TrustFacts trust={trust} />
              <div className="mt-4"><Ladder trust={trust} /></div>
              <p className="mt-3 text-xs text-slate-600">{t("trust.advice")}</p>
            </Card>
            <div className="space-y-4">
              <Card title={t("trust.why")}>
                <ul className="list-disc space-y-1 pl-5 text-sm">
                  {trust.lines.map((line) => <li key={line}>{line}</li>)}
                </ul>
              </Card>
              <WhatIf now={trust} />
            </div>
          </div>
        </>
      )}
    </QueryBoundary>
  );
}
