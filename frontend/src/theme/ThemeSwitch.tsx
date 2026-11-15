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
    <div role="group" aria-label={t("theme.label")} className="inline-flex overflow-hidden rounded-md border border-slate-500 bg-white">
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
              "inline-flex min-h-9 min-w-10 items-center justify-center px-2",
              mode === code ? "bg-accent text-on-accent" : "text-slate-700 hover:bg-slate-100",
            )}
          >
            <Icon className="size-4" aria-hidden="true" />
          </button>
        );
      })}
    </div>
  );
}
