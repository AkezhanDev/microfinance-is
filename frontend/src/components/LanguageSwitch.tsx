import { useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";

import { LANGUAGES, setLanguage, type Language } from "../i18n";
import { cn } from "../lib/cn";

/** EN / RU / KK. The choice is saved in localStorage and sent to the API in Accept-Language. */
export function LanguageSwitch() {
  const { t, i18n } = useTranslation();
  const queryClient = useQueryClient();

  async function choose(language: Language) {
    await setLanguage(language);
    // Texts that the server translates (score reasons, import messages) must be asked again.
    await queryClient.invalidateQueries();
  }

  return (
    <div role="group" aria-label={t("nav.language")} className="switch inline-flex overflow-hidden rounded-xl border-[1.5px] border-brand bg-white">
      {LANGUAGES.map((code) => (
        <button
          key={code}
          type="button"
          onClick={() => void choose(code)}
          aria-pressed={i18n.language === code}
          className={cn(
            "min-h-11 min-w-11 px-2 text-xs font-semibold uppercase",
            i18n.language === code ? "bg-brand text-on-brand" : "text-brand hover:bg-teal-50",
          )}
        >
          {code}
        </button>
      ))}
    </div>
  );
}
