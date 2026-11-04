import { useSearchParams } from "react-router-dom";

import { ApiError, type FieldErrors } from "../api/client";

/** Runs a save call. Field errors from the server go to `setFields`. Returns true when it worked. */
export async function runForm(call: () => Promise<unknown>, setFields: (fields: FieldErrors) => void): Promise<boolean> {
  setFields({});
  try {
    await call();
    return true;
  } catch (error) {
    if (error instanceof ApiError) setFields(error.fields);
    return false;
  }
}

/** Filters and page number live in the address (?q=...&page=2), so the Back button works. */
export function useUrlParams() {
  const [params, setParams] = useSearchParams();
  const get = (name: string) => params.get(name) ?? "";
  const set = (changes: Record<string, string>) => {
    const next = new URLSearchParams(params);
    for (const [key, value] of Object.entries(changes)) {
      if (value) next.set(key, value);
      else next.delete(key);
    }
    setParams(next);
  };
  return { get, set, page: Number(params.get("page")) || 1 };
}
