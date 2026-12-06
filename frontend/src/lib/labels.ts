// Names that come from the database in English. The screen shows them in the page language.
import type { TFunction } from "i18next";

/** "Business" -> "Бизнес". A product that has no translation keeps its own name. */
export function productName(t: TFunction, name: string): string {
  return t(`product.names.${name}`, { defaultValue: name });
}

/** The type of object in the audit log: "Loan" -> "Кредит". An unknown type is shown as it is. */
export function objectTypeName(t: TFunction, type: string): string {
  return type ? t(`audit.objectType.${type}`, { defaultValue: type }) : "";
}
