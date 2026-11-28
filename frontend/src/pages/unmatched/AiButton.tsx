import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { ApiError } from "../../api/client";
import { useAiSuggest } from "../../api/hooks";
import type { UnmatchedRow } from "../../api/types";
import { Button } from "../../components/Button";
import { AiWorking } from "./AiWorking";

/** The button of one row: ask for a suggestion (or ask again). After a 429 it counts the seconds until a new try. */
export function AiButton({ row }: { row: UnmatchedRow }) {
  const { t } = useTranslation();
  const suggest = useAiSuggest();
  const [busy, setBusy] = useState(false);
  const [wait, setWait] = useState(0);
  useEffect(() => {
    if (wait <= 0) return;
    const timer = setTimeout(() => setWait((seconds) => seconds - 1), 1000);
    return () => clearTimeout(timer);
  }, [wait]);
  async function run() {
    setBusy(true);
    try {
      await suggest.mutateAsync({ id: row.id, force: row.suggestion !== null });
    } catch (error) {
      // The error text (for example of a 429) is shown as a toast; here only the seconds are counted.
      if (error instanceof ApiError && error.status === 429 && error.retryAfter) setWait(error.retryAfter);
    } finally {
      setBusy(false); // whatever happened, the spinner goes away
    }
  }
  const label = busy ? t("ai.running") : wait > 0 ? t("ai.waitSeconds", { sec: wait }) : row.suggestion ? t("ai.again") : t("ai.button");
  return (
    <div className="space-y-1">
      <Button size="sm" variant="secondary" loading={busy} disabled={wait > 0} onClick={() => void run()}>
        {label}
      </Button>
      {busy && <AiWorking />}
    </div>
  );
}
