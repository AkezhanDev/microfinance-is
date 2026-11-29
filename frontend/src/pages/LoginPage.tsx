import { Clock } from "lucide-react";
import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";
import { Navigate, useLocation, useNavigate } from "react-router-dom";

import { ApiError } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { Input } from "../components/Input";
import { Logo } from "../components/Layout";
import { LanguageSwitch } from "../components/LanguageSwitch";
import { Loading } from "../components/States";
import { clearSessionExpired, sessionExpired } from "../lib/session";
import { showToast } from "../lib/toast";
import { ThemeSwitch } from "../theme/ThemeSwitch";

export default function LoginPage() {
  const { t } = useTranslation();
  const { user, loading, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [expired] = useState(sessionExpired);
  const from = (location.state as { from?: string } | null)?.from ?? "/";

  if (loading) return <Loading />;
  if (user) return <Navigate to={from} replace />;

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    try {
      await login(username, password);
      clearSessionExpired();
      navigate(from, { replace: true });
    } catch (error) {
      showToast("error", error instanceof ApiError ? error.message : t("error.generic"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-2">
      <div className="hero tex hidden p-12 lg:block" aria-hidden="true">
        <div className="relative"><Logo /></div>
        <img src="/logo-mark-light.svg" alt="" className="absolute left-1/2 top-1/2 size-72 -translate-x-1/2 -translate-y-1/2 opacity-95" />
      </div>
      <main className="mx-auto flex min-h-screen w-full max-w-md flex-col justify-center gap-4 px-4 py-10 lg:max-w-lg">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="lg:hidden"><Logo dark /></span>
        <div className="ml-auto flex items-center gap-2">
          <LanguageSwitch />
          <ThemeSwitch />
        </div>
      </div>
      <Card className="p-8 shadow-lg">
        <h1 className="font-display text-3xl font-semibold uppercase tracking-wide text-slate-900">{t("login.title")}</h1>
        {expired && (
          <p role="status" data-testid="session-expired" className="mt-2 flex items-center gap-2 rounded-md border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
            <Clock className="size-4 shrink-0" aria-hidden="true" />
            {t("error.sessionExpired")}
          </p>
        )}
        <p className="mt-1 mb-4 text-sm text-slate-600">{t("login.hint")}</p>
        <form onSubmit={(event) => void submit(event)} className="space-y-4">
          <Input label={t("login.username")} value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" autoFocus required />
          <Input label={t("login.password")} type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
          <Button type="submit" loading={busy} className="w-full">
            {t("login.submit")}
          </Button>
        </form>
      </Card>
      {/* A public server is built with VITE_HIDE_DEMO_HINT=1: then the demo password is not shown. */}
      {import.meta.env.VITE_HIDE_DEMO_HINT !== "1" && (
        <p className="text-center text-xs text-slate-500">{t("login.demo")}</p>
      )}
      </main>
    </div>
  );
}
