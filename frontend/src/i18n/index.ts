import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import en from "./en.json";
import kk from "./kk.json";
import ru from "./ru.json";

export const LANGUAGES = ["en", "ru", "kk"] as const;
export type Language = (typeof LANGUAGES)[number];
const KEY = "mf_language";

export function savedLanguage(): Language {
  try {
    const value = localStorage.getItem(KEY);
    if (value && (LANGUAGES as readonly string[]).includes(value)) return value as Language;
  } catch {
    /* storage can be blocked: use English */
  }
  return "en";
}

export function setLanguage(language: Language) {
  try {
    localStorage.setItem(KEY, language);
  } catch {
    /* ignore */
  }
  document.documentElement.lang = language;
  return i18n.changeLanguage(language);
}

void i18n.use(initReactI18next).init({
  resources: { en: { translation: en }, ru: { translation: ru }, kk: { translation: kk } },
  lng: savedLanguage(),
  fallbackLng: "en",
  interpolation: { escapeValue: false },
});
document.documentElement.lang = savedLanguage();

export default i18n;
