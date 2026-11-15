import { useEffect, useState, type ReactNode } from "react";

import { applyTheme, resolve, saveMode, savedMode, systemQuery, type Mode } from "./theme";
import { ThemeContext } from "./useTheme";

/** Keeps the colour mode, follows the device when the mode is "system", and writes data-theme on <html>. */
export function ThemeProvider({ children }: { children: ReactNode }) {
  const [mode, setModeState] = useState<Mode>(savedMode);
  const [systemDark, setSystemDark] = useState(() => systemQuery()?.matches ?? false);

  // The device can change its theme while the page is open (for example at sunset).
  useEffect(() => {
    const query = systemQuery();
    if (!query) return;
    const onChange = (event: MediaQueryListEvent) => setSystemDark(event.matches);
    query.addEventListener("change", onChange);
    return () => query.removeEventListener("change", onChange);
  }, []);

  const resolved = resolve(mode, systemDark);
  useEffect(() => applyTheme(mode, resolved), [mode, resolved]);

  function setMode(next: Mode) {
    saveMode(next);
    setModeState(next);
  }

  return <ThemeContext.Provider value={{ mode, resolved, setMode }}>{children}</ThemeContext.Provider>;
}
