import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";

import { Card } from "./Card";

function Box({ code, text }: { code: string; text: string }) {
  const { t } = useTranslation();
  return (
    <div className="mx-auto max-w-lg py-10">
      <Card>
        <h1 className="text-4xl font-bold text-slate-900">{code}</h1>
        <p className="mt-2 text-slate-700">{text}</p>
        <Link to="/" className="mt-4 inline-flex min-h-10 items-center rounded-md border border-slate-500 bg-white px-4 text-sm font-medium text-slate-800 hover:bg-slate-100">
          {t("error.toDashboard")}
        </Link>
      </Card>
    </div>
  );
}

export function ForbiddenView() {
  const { t } = useTranslation();
  return <Box code="403" text={t("error.forbiddenText")} />;
}

export function NotFoundView() {
  const { t } = useTranslation();
  return <Box code="404" text={t("error.notFoundText")} />;
}
