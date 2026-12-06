import { type FormEvent, type ReactNode, useState } from "react";
import { useTranslation } from "react-i18next";

import { Button } from "./Button";
import { Input } from "./Input";

/**
 * One search field and a button. The text starts from the address (?q=...).
 * The page gives it `key={q}`: after Back the address changes and the field shows the old text again.
 */
export function SearchForm({ value, placeholder, onSearch, primary, autoFocus, wide, children }: {
  value: string; placeholder: string; onSearch: (q: string) => void; primary?: boolean; autoFocus?: boolean; wide?: boolean;
  /** More filters between the field and the button. */
  children?: ReactNode;
}) {
  const { t } = useTranslation();
  const [q, setQ] = useState(value);
  function submit(event: FormEvent) {
    event.preventDefault();
    onSearch(q.trim());
  }
  return (
    <form onSubmit={submit} role="search" className="mb-4 flex flex-wrap items-end gap-2">
      {/* On a phone the field takes the whole row; the other filters and the button go below it. */}
      <Input
        label={t("common.search")} type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={placeholder} autoFocus={autoFocus}
        className={wide ? "w-full sm:w-auto sm:min-w-64 sm:max-w-lg sm:flex-1" : "w-full sm:w-auto sm:min-w-64 sm:max-w-sm sm:flex-1"}
      />
      {children}
      <Button type="submit" variant={primary ? "primary" : "secondary"}>{t("common.search")}</Button>
    </form>
  );
}
