import { Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

/** Shown while the agent works: the real elapsed seconds, nothing invented (no fake steps). It counts only while it is on screen. */
export function AiWorking() {
  const { t } = useTranslation();
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, []);
  return (
    <p role="status" data-testid="ai-working" className="flex items-center gap-1.5 text-xs text-slate-700">
      <Loader2 className="size-3.5 animate-spin" aria-hidden="true" />
      {t("ai.working", { sec: seconds })}
    </p>
  );
}
