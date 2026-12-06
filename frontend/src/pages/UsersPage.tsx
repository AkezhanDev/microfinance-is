import { Pencil, Plus, Trash2 } from "lucide-react";
import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";

import type { FieldErrors } from "../api/client";
import { useDeleteUser, useSaveUser, useUsers } from "../api/hooks";
import { useAuth } from "../auth/AuthContext";
import type { UserRow } from "../api/types";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Checkbox, Input, Select } from "../components/Input";
import { ConfirmModal, Modal } from "../components/Modal";
import { PageHeader } from "../components/PageHeader";
import { QueryBoundary } from "../components/States";
import { EmptyRow, Table, Td, THead, Th, Tr } from "../components/Table";
import { runForm } from "../lib/forms";
import { showToast } from "../lib/toast";

const ROLES = ["loan_officer", "risk_manager", "collector", "admin"];

function UserForm({ user, onDone }: { user: UserRow | null; onDone: () => void }) {
  const { t } = useTranslation();
  const save = useSaveUser(user?.id);
  const [form, setForm] = useState({ username: user?.username ?? "", full_name: user?.full_name ?? "", role: user?.role ?? "loan_officer", password: "", is_active: user?.is_active ?? true });
  const [fields, setFields] = useState<FieldErrors>({});
  const text = (name: "username" | "full_name" | "role" | "password") => (e: { target: { value: string } }) => setForm({ ...form, [name]: e.target.value });

  async function submit(event: FormEvent) {
    event.preventDefault();
    const body = { ...form, password: form.password || undefined };
    if (await runForm(() => save.mutateAsync(body), setFields)) {
      showToast("success", user ? t("user.saved") : t("user.created"));
      onDone();
    }
  }

  return (
    <form onSubmit={(e) => void submit(e)} className="space-y-3" noValidate>
      <Input label={t("user.login")} value={form.username} onChange={text("username")} error={fields.username} autoComplete="off" />
      <Input label={t("user.fullName")} value={form.full_name} onChange={text("full_name")} error={fields.full_name} />
      <Select label={t("user.role")} value={form.role} onChange={text("role")} error={fields.role}>
        {ROLES.map((r) => <option key={r} value={r}>{t(`role.${r}`)}</option>)}
      </Select>
      <Input label={t("user.password")} type="password" value={form.password} onChange={text("password")} error={fields.password}
        hint={user ? t("user.passwordKeep") : undefined} autoComplete="new-password" />
      <Checkbox label={t("user.active")} checked={form.is_active} onChange={(e) => setForm({ ...form, is_active: e.target.checked })} />
      <div className="flex justify-end gap-2">
        <Button variant="secondary" onClick={onDone}>{t("common.cancel")}</Button>
        <Button type="submit" loading={save.isPending}>{t("common.save")}</Button>
      </div>
    </form>
  );
}

export default function UsersPage() {
  const { t } = useTranslation();
  const { user: me } = useAuth();
  const query = useUsers();
  const remove = useDeleteUser();
  const [editing, setEditing] = useState<UserRow | "new" | null>(null);
  const [deleting, setDeleting] = useState<UserRow | null>(null);

  async function confirmDelete() {
    try {
      await remove.mutateAsync(deleting!.id);
      showToast("success", t("user.deleted"));
    } catch {
      /* the database text is shown as a toast */
    }
    setDeleting(null);
  }

  return (
    <>
      <PageHeader title={t("user.title")} tip={t("user.help")}
        action={<Button icon={<Plus className="size-4" aria-hidden="true" />} onClick={() => setEditing("new")}>{t("user.new")}</Button>} />
      <QueryBoundary query={query}>
        {(list) => (
          <Table label={t("user.title")}>
            <THead><tr><Th>{t("user.login")}</Th><Th>{t("user.fullName")}</Th><Th>{t("user.role")}</Th><Th>{t("common.status")}</Th><Th>{t("common.actions")}</Th></tr></THead>
            <tbody>
              {list.map((u) => (
                <Tr key={u.id}>
                  <Td mono>{u.username}</Td><Td>{u.full_name}</Td><Td>{u.role ? t(`role.${u.role}`) : "-"}</Td>
                  <Td><Badge tone={u.is_active ? "green" : "slate"}>{u.is_active ? t("user.active") : t("user.locked")}</Badge></Td>
                  <Td>
                    <div className="flex flex-wrap gap-2">
                      {u.role !== "client" && (
                        <Button size="sm" variant="secondary" aria-label={`${t("common.edit")} ${u.username}`} icon={<Pencil className="size-3.5" aria-hidden="true" />} onClick={() => setEditing(u)}>{t("common.edit")}</Button>
                      )}
                      {/* The server refuses to delete a client login or your own account, so there is no button for them. */}
                      {u.role !== "client" && u.username !== me?.username && (
                        <Button size="sm" variant="dangerOutline" aria-label={`${t("common.delete")} ${u.username}`} icon={<Trash2 className="size-3.5" aria-hidden="true" />} onClick={() => setDeleting(u)}>{t("common.delete")}</Button>
                      )}
                    </div>
                  </Td>
                </Tr>
              ))}
              {list.length === 0 && <EmptyRow cols={5} text={t("common.nothingFound")} />}
            </tbody>
          </Table>
        )}
      </QueryBoundary>
      <Modal open={editing !== null} title={editing && editing !== "new" ? t("user.edit") : t("user.new")} onClose={() => setEditing(null)}>
        {editing !== null && <UserForm user={editing === "new" ? null : editing} onDone={() => setEditing(null)} />}
      </Modal>
      <ConfirmModal open={deleting !== null} title={t("common.delete")} text={t("user.deleteAskName", { name: deleting?.username ?? "" })} loading={remove.isPending}
        onConfirm={() => confirmDelete()} onCancel={() => setDeleting(null)} />
    </>
  );
}
