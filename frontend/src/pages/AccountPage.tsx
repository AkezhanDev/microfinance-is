import { Check, X } from "lucide-react";
import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";

import type { FieldErrors } from "../api/client";
import { useChangePassword } from "../api/hooks";
import { useAuth } from "../auth/AuthContext";
import { Button } from "../components/Button";
import { Card, Facts } from "../components/Card";
import { Input } from "../components/Input";
import { LanguageSwitch } from "../components/LanguageSwitch";
import { PageHeader } from "../components/PageHeader";
import { ThemeSwitch } from "../theme/ThemeSwitch";
import { runForm } from "../lib/forms";
import { showToast } from "../lib/toast";
import { InfoTip } from "../components/InfoTip";

/** The live checklist. It only helps the person; the server makes the real check. */
function Checklist({ password, repeat }: { password: string; repeat: string }) {
  const { t } = useTranslation();
  const rules: Array<[string, boolean]> = [
    [t("account.ruleLength"), password.length >= 10],
    [t("account.ruleLetter"), /\p{L}/u.test(password)],
    [t("account.ruleDigit"), /\d/.test(password)],
    [t("account.ruleMatch"), password !== "" && password === repeat],
  ];
  return (
    <div>
      <p className="mb-1 text-sm font-medium text-slate-700">{t("account.checklist")}</p>
      <ul className="space-y-1 text-sm">
        {rules.map(([text, ok]) => (
          <li key={text} className={ok ? "text-emerald-800" : "text-slate-600"}>
            {ok ? <Check className="mr-1.5 inline size-4" aria-hidden="true" /> : <X className="mr-1.5 inline size-4" aria-hidden="true" />}
            {text}
          </li>
        ))}
      </ul>
      <InfoTip text={t("account.checklistNote")} />
    </div>
  );
}

function PasswordForm() {
  const { t } = useTranslation();
  const change = useChangePassword();
  const [current, setCurrent] = useState("");
  const [password, setPassword] = useState("");
  const [repeat, setRepeat] = useState("");
  const [fields, setFields] = useState<FieldErrors>({});

  async function submit(event: FormEvent) {
    event.preventDefault();
    const ok = await runForm(
      () => change.mutateAsync({ current_password: current, new_password: password, repeat }),
      setFields,
    );
    if (ok) {
      setCurrent(""); setPassword(""); setRepeat("");
      showToast("success", t("account.done")); // never the password itself
    }
  }

  return (
    <form onSubmit={(e) => void submit(e)} className="max-w-md space-y-3" noValidate>
      <Input label={t("account.current")} type="password" autoComplete="current-password" value={current}
        onChange={(e) => setCurrent(e.target.value)} error={fields.current_password} />
      <Input label={t("account.new")} type="password" autoComplete="new-password" value={password}
        onChange={(e) => setPassword(e.target.value)} error={fields.new_password} />
      <Input label={t("account.repeat")} type="password" autoComplete="new-password" value={repeat}
        onChange={(e) => setRepeat(e.target.value)} error={fields.repeat} />
      <Checklist password={password} repeat={repeat} />
      <Button type="submit" loading={change.isPending}>{t("account.submit")}</Button>
    </form>
  );
}

export default function AccountPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  if (!user) return null;
  return (
    <>
      <PageHeader title={t("account.title")} />
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title={user.display_name}>
          <Facts rows={[
            [t("account.name"), user.display_name],
            [t("account.login"), user.username],
            [t("account.role"), t(`role.${user.role}`)],
          ]} />
          <h2 className="mt-5 mb-2 text-base font-semibold">{t("account.prefs")}</h2>
          <div className="flex flex-wrap items-center gap-3">
            <LanguageSwitch />
            <ThemeSwitch />
          </div>
        </Card>
        <Card title={t("account.passwordTitle")}><PasswordForm /></Card>
      </div>
    </>
  );
}
