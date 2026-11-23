import { useTranslation } from "react-i18next";

/** "How is it calculated": one sentence, and three lines in a panel that opens on click (works with the keyboard). */
export function PayoffHowTo() {
  const { t } = useTranslation();
  return (
    <div className="mb-3 text-sm text-slate-700" data-testid="payoff-how">
      <p>{t("portal.how.one")}</p>
      <details className="mt-1">
        <summary className="cursor-pointer rounded text-teal-800 underline-offset-2 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2">
          {t("portal.how.title")}
        </summary>
        <ol className="mt-2 list-decimal space-y-1 pl-5">
          <li>{t("portal.how.l1")}</li>
          <li>{t("portal.how.l2")}</li>
          <li>{t("portal.how.l3")}</li>
        </ol>
      </details>
    </div>
  );
}
