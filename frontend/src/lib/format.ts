// Money and date formatting. Money arrives from the API as text ("1111613.60"), so we never use float math.

/** "1111613.60" -> "1 111 614" (no cents, half rounds up). Empty -> "-". */
export function formatMoney(value: string | number | null | undefined): string {
  const parsed = parseMoney(value);
  if (!parsed) return "-";
  const { negative, whole, cents } = parsed;
  const rounded = cents >= 50 ? whole + 1n : whole;
  return (negative && rounded !== 0n ? "-" : "") + group(rounded.toString());
}

/** "1111613.6" -> "1 111 613.60" (with cents). */
export function formatMoney2(value: string | number | null | undefined): string {
  const parsed = parseMoney(value);
  if (!parsed) return "-";
  const { negative, whole, cents } = parsed;
  return `${negative ? "-" : ""}${group(whole.toString())}.${String(cents).padStart(2, "0")}`;
}

/** Adds money texts without float math: ["10.50", "0.25", null] -> "10.75". */
export function sumMoney(values: Array<string | number | null | undefined>): string {
  let cents = 0n;
  for (const value of values) {
    const parsed = parseMoney(value);
    if (!parsed) continue;
    const part = parsed.whole * 100n + BigInt(parsed.cents);
    cents += parsed.negative ? -part : part;
  }
  const negative = cents < 0n;
  const abs = negative ? -cents : cents;
  return `${negative ? "-" : ""}${abs / 100n}.${String(abs % 100n).padStart(2, "0")}`;
}

function parseMoney(value: string | number | null | undefined) {
  if (value === null || value === undefined || value === "") return null;
  const text = String(value).trim();
  const match = /^(-?)(\d+)(?:\.(\d+))?$/.exec(text);
  if (!match) return null;
  const [, sign, whole, fraction = ""] = match;
  const cents = Number(fraction.padEnd(2, "0").slice(0, 2));
  return { negative: sign === "-", whole: BigInt(whole), cents };
}

function group(digits: string): string {
  return digits.replace(/\B(?=(\d{3})+(?!\d))/g, " ");
}

/** "2026-11-05" or "2026-11-05T10:30:00+05:00" -> "05.11.2026". */
export function formatDate(value: string | null | undefined): string {
  if (!value) return "-";
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(value);
  return match ? `${match[3]}.${match[2]}.${match[1]}` : value;
}

/** "2026-11-05T10:30+05:00" -> "05.11.2026 10:30" (the server already sends Almaty time). */
export function formatDateTime(value: string | null | undefined): string {
  if (!value) return "-";
  const match = /^\d{4}-\d{2}-\d{2}T(\d{2}:\d{2})/.exec(value);
  return match ? `${formatDate(value)} ${match[1]}` : formatDate(value);
}

/** "378 238" + "KZT" -> "378 238 KZT" with a no-break space before the unit, so the unit never stands alone on a line. */
export function withUnit(value: string, unit: string): string {
  return `${value}\u00a0${unit}`;
}

/**
 * The amount of a bank row, for the screen only: "45 000 tg" -> "45 000.00".
 * Only a plain number (spaces, a currency word and up to 2 decimals after a dot) is formatted.
 * Anything else ("1.000,50", "45,000") returns null and the screen shows the bank text as it is.
 * The server decides what the amount really is when the row is posted.
 */
export function bankAmount(raw: string | null | undefined): string | null {
  const text = (raw ?? "").replace(/\u00a0/g, " ").trim().replace(/\s*(kzt|tg|тг|₸)$/i, "").replace(/ /g, "");
  return /^\d+(\.\d{1,2})?$/.test(text) ? formatMoney2(text) : null;
}
