/** The number in an address like /clients/12. "abc", "0", "-1" or "1.5" give null: the page shows "Not found". */
export function routeId(raw: string | undefined): number | null {
  if (!raw || !/^\d+$/.test(raw)) return null;
  const id = Number(raw);
  return id > 0 && Number.isSafeInteger(id) ? id : null;
}
