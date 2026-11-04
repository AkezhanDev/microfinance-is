import { describe, expect, it } from "vitest";

import { formatDate, formatDateTime, formatMoney, formatMoney2 } from "../lib/format";

describe("money", () => {
  it("groups thousands with spaces and rounds to whole tenge", () => {
    expect(formatMoney("1111613.60")).toBe("1 111 614");
    expect(formatMoney("1111613.49")).toBe("1 111 613");
    expect(formatMoney("999.50")).toBe("1 000");
    expect(formatMoney("0")).toBe("0");
    expect(formatMoney("12345678")).toBe("12 345 678");
  });
  it("keeps cents when asked", () => {
    expect(formatMoney2("12345.5")).toBe("12 345.50");
    expect(formatMoney2("0.05")).toBe("0.05");
    expect(formatMoney2("1000000")).toBe("1 000 000.00");
  });
  it("shows a dash for empty values and keeps the sign", () => {
    expect(formatMoney(null)).toBe("-");
    expect(formatMoney("")).toBe("-");
    expect(formatMoney("-1500.00")).toBe("-1 500");
  });
});

describe("dates", () => {
  it("shows dd.mm.yyyy", () => {
    expect(formatDate("2026-11-05")).toBe("05.11.2026");
    expect(formatDate(null)).toBe("-");
  });
  it("shows the time of the server without changing the zone", () => {
    expect(formatDateTime("2026-11-05T23:30+05:00")).toBe("05.11.2026 23:30");
  });
});
