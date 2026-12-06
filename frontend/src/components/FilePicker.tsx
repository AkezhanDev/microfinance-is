import { FileUp } from "lucide-react";
import { useId } from "react";
import { useTranslation } from "react-i18next";

import { linkButtonClass } from "../lib/buttonStyle";
import { cn } from "../lib/cn";

/**
 * A file field in the page language. The browser's own "Choose File / No file chosen" is always English,
 * so the real input is hidden for the eye (not for the keyboard) and a button-like label opens it.
 */
export function FilePicker({ label, accept, file, error, onChange }: {
  label: string; accept?: string; file: File | null; error?: string; onChange: (file: File | null) => void;
}) {
  const { t } = useTranslation();
  const id = useId();
  return (
    <div>
      <p id={id + "-label"} className="mb-1 block text-sm font-medium text-slate-700">{label}</p>
      <div className="flex flex-wrap items-center gap-3">
        <input
          id={id}
          type="file"
          accept={accept}
          className="file-input sr-only"
          aria-labelledby={id + "-label"}
          aria-describedby={error ? id + "-error" : id + "-name"}
          aria-invalid={error ? true : undefined}
          onChange={(e) => onChange(e.target.files?.[0] ?? null)}
        />
        <label
          htmlFor={id}
          className={cn(linkButtonClass("secondary", "sm"), "file-button cursor-pointer")}
        >
          <FileUp className="size-4" aria-hidden="true" />
          {t("import.chooseButton")}
        </label>
        <span id={id + "-name"} className={cn("min-w-0 text-sm [overflow-wrap:anywhere]", file ? "font-medium text-slate-900" : "text-slate-500")} data-testid="file-name">
          {file ? file.name : t("import.noFile")}
        </span>
      </div>
      {error && (
        <p id={id + "-error"} role="alert" className="mt-1 text-xs font-medium text-red-700">
          {error}
        </p>
      )}
    </div>
  );
}
