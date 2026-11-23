import { describe, expect, it } from "vitest";

import en from "../i18n/en.json";
import kk from "../i18n/kk.json";
import ru from "../i18n/ru.json";

function keys(data: Record<string, unknown>, prefix = ""): string[] {
  return Object.entries(data).flatMap(([key, value]) =>
    value !== null && typeof value === "object" ? keys(value as Record<string, unknown>, `${prefix}${key}.`) : [`${prefix}${key}`],
  );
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
      const text = (key: string) => key.split(".").reduce<unknown>((o, k) => (o as Record<string, unknown>)[k], data);
      expect(keys(data).filter((k) => text(k) === "")).toEqual([]);
    }
  });
});
