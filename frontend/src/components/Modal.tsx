import { useEffect, useRef, type ReactNode } from "react";
import { useTranslation } from "react-i18next";

import { Button } from "./Button";

/** A dialog on the native <dialog> element: it traps the focus and closes with Esc. */
export function Modal({ open, title, onClose, children }: { open: boolean; title: string; onClose: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal?.();
    if (!open && dialog.open) dialog.close?.();
  }, [open]);
  return (
    <dialog
      ref={ref}
      aria-label={title}
      onClose={onClose}
      onClick={(event) => event.target === ref.current && onClose()}
      className="m-auto w-[min(92vw,28rem)] rounded-2xl border border-slate-300 bg-white p-0 text-slate-800 shadow-xl"
    >
      {open && (
        <div className="p-5">
          <h2 className="mb-3 text-lg font-semibold text-slate-900">{title}</h2>
          {children}
        </div>
      )}
    </dialog>
  );
}

/** "Are you sure?" before an action that cannot be undone. The text names the object and the amount. */
export function ConfirmModal({ open, title, text, loading, confirmLabel, tone = "danger", onConfirm, onCancel }: {
  open: boolean; title: string; text: string; loading?: boolean;
  /** The words on the confirm button. Default: "Delete". */
  confirmLabel?: string;
  /** "primary" for a normal action (approve, post), "danger" for delete or reject. */
  tone?: "primary" | "danger";
  onConfirm: () => void; onCancel: () => void;
}) {
  const { t } = useTranslation();
  return (
    <Modal open={open} title={title} onClose={onCancel}>
      <p className="mb-4 text-sm text-slate-700">{text}</p>
      <div className="flex flex-wrap justify-end gap-2">
        <Button variant="secondary" onClick={onCancel}>{t("common.cancel")}</Button>
        <Button variant={tone} loading={loading} onClick={onConfirm}>{confirmLabel ?? t("common.delete")}</Button>
      </div>
    </Modal>
  );
}
