import { Loader2, WifiOff } from "lucide-react";
import { useTranslation } from "react-i18next";

import { useConnection } from "../lib/connection";

/** One calm bar at the top of every screen: "the server is waking up" or "you are offline". Never a raw error. */
export function ConnectionBanner() {
  const { t } = useTranslation();
  const { waking, offline } = useConnection();
  if (!waking && !offline) return null;
  return (
    <div
      role="status"
      aria-live="polite"
      data-testid="connection-banner"
      className="sticky top-0 z-40 flex items-center justify-center gap-2 border-b border-sky-300 bg-sky-50 px-4 py-2 text-center text-sm text-sky-900"
    >
      {offline ? <WifiOff className="size-4 shrink-0" aria-hidden="true" /> : <Loader2 className="size-4 shrink-0 animate-spin" aria-hidden="true" />}
      <span>{offline ? t("connection.offline") : t("connection.waking")}</span>
    </div>
  );
}
