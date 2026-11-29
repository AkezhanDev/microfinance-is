import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";

import { Card } from "./Card";

const HOME = "inline-flex min-h-11 items-center rounded-md border border-slate-500 bg-white px-4 text-sm font-medium text-slate-800 hover:bg-slate-100";

function Box({ code, text, title, reload }: { code: string; text: string; title?: string; reload?: boolean }) {
  const { t } = useTranslation();
  return (
    <div className="mx-auto max-w-lg py-10">
      <Card>
        <h1 className="text-4xl font-bold text-slate-900">{code}</h1>
        {title && <h2 className="mt-1 text-lg font-semibold text-slate-900">{title}</h2>}
        <p className="mt-2 text-slate-700">{text}</p>
        <div className="mt-4 flex flex-wrap gap-2">
          {reload && (
            <button type="button" onClick={() => window.location.reload()} className="inline-flex min-h-11 items-center rounded-md bg-accent px-4 text-sm font-medium text-on-accent hover:bg-accent-hover">
              {t("common.retry")}
            </button>
          )}
          {reload ? (
            <a href="/" className={HOME}>{t("error.toDashboard")}</a>
          ) : (
            <Link to="/" className={HOME}>{t("error.toDashboard")}</Link>
          )}
        </div>
      </Card>
    </div>
  );
}

export function ForbiddenView() {
  const { t } = useTranslation();
  return <Box code="403" title={t("error.forbiddenTitle")} text={t("error.forbiddenText")} />;
}

export function NotFoundView() {
  const { t } = useTranslation();
  return <Box code="404" title={t("error.notFoundTitle")} text={t("error.notFoundText")} />;
}

/** Shown when the page itself failed to draw (a bug). The error text stays in the developer console. */
export function ServerErrorView() {
  const { t } = useTranslation();
  return <Box code="500" title={t("error.serverTitle")} text={t("error.serverText")} reload />;
}
