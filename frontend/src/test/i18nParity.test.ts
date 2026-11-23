import { describe, expect, it } from "vitest";

import en from "../i18n/en.json";
import kk from "../i18n/kk.json";
import ru from "../i18n/ru.json";

/** Plural forms depend on the language (Russian has one, few, many; English has one, other): compare the base key. */
const PLURAL = /_(zero|one|two|few|many|other)$/;

function keys(data: Record<string, unknown>, prefix = ""): string[] {
  const all = Object.entries(data).flatMap(([key, value]) =>
    value !== null && typeof value === "object" ? keys(value as Record<string, unknown>, `${prefix}${key}.`) : [`${prefix}${key.replace(PLURAL, "")}`],
  );
  return [...new Set(all)];
}

describe("language files", () => {
  const base = keys(en).sort();
  it.each([["ru", ru], ["kk", kk]])("%s has exactly the keys of en", (_name, data) => {
    const other = keys(data).sort();
    expect(other.filter((k) => !base.includes(k)), "keys only in this language").toEqual([]);
    expect(base.filter((k) => !other.includes(k)), "keys missing in this language").toEqual([]);
  });

  it("no text is empty", () => {
    for (const data of [en, ru, kk]) {
      const empty: string[] = [];
      const walk = (node: Record<string, unknown>, path: string) => {
        for (const [key, value] of Object.entries(node)) {
          if (value !== null && typeof value === "object") walk(value as Record<string, unknown>, `${path}${key}.`);
          else if (value === "") empty.push(path + key);
        }
      };
      walk(data, "");
      expect(empty).toEqual([]);
    }
  });
});
