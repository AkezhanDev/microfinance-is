import { Monitor, Moon, Sun, type LucideIcon } from "lucide-react";
import { useTranslation } from "react-i18next";

import { cn } from "../lib/cn";
import { MODES, type Mode } from "./theme";
import { useTheme } from "./useTheme";

const ICONS: Record<Mode, LucideIcon> = { light: Sun, dark: Moon, system: Monitor };

/** Light / Dark / System. Looks like the language switch. Use it with no props. */
export function ThemeSwitch() {
  const { t } = useTranslation();
  const { mode, setMode } = useTheme();
  return (
    <div role="group" aria-label={t("theme.label")} className="switch inline-flex overflow-hidden rounded-xl border-[1.5px] border-brand bg-white">
      {MODES.map((code) => {
        const Icon = ICONS[code];
        return (
          <button
            key={code}
            type="button"
            onClick={() => setMode(code)}
            aria-pressed={mode === code}
            aria-label={t(`theme.${code}`)}
            title={t(`theme.${code}`)}
            className={cn(
              "inline-flex min-h-11 min-w-11 items-center justify-center px-2",
              mode === code ? "bg-brand text-on-brand" : "text-brand hover:bg-teal-50",
            )}
          >
            <Icon className="size-4" aria-hidden="true" />
          </button>
        );
      })}
    </div>
  );
}
