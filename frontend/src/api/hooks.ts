// Typed hooks. One small function per API call. Every successful change reloads the data on screen.
import { useTranslation } from "react-i18next";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, downloadGet, downloadPost, qs, saveFile } from "./client";
import type * as T from "./types";

type Params = Record<string, string | number | undefined | null>;

export function useDashboard() {
  return useQuery({ queryKey: ["dashboard"], queryFn: () => api.get<T.Dashboard>("/dashboard/") });
}

// ---- clients
export function useClients(params: Params) {
  return useQuery({ queryKey: ["clients", params], queryFn: () => api.get<T.Page<T.ClientShort>>("/clients/" + qs(params)) });
}
export function useClientOptions() {
  return useQuery({ queryKey: ["client-options"], queryFn: () => api.get<Array<{ id: number; full_name: string }>>("/clients/options/") });
}
export function useClient(id: number) {
  return useQuery({ queryKey: ["client", id], queryFn: () => api.get<T.ClientDetail>(`/clients/${id}/`), enabled: id > 0 });
}

// ---- loans
export function useLoans(params: Params) {
  return useQuery({ queryKey: ["loans", params], queryFn: () => api.get<T.Page<T.LoanRow>>("/loans/" + qs(params)) });
}
export function useLoan(id: number) {
  return useQuery({ queryKey: ["loan", id], queryFn: () => api.get<T.LoanDetail>(`/loans/${id}/`), enabled: id > 0 });
}

export function useAiReview(id: number, enabled: boolean) {
  const { i18n } = useTranslation();
  // The language is part of the key: the texts come from the server in the language of the page. Nothing is saved on the server.
  return useQuery({ queryKey: ["ai-review", id, i18n.language], queryFn: () => api.get<T.LoanAiReview>(`/loans/${id}/ai-review/`), enabled, staleTime: Infinity, refetchOnWindowFocus: false, retry: false });
}

export const useChat = () =>
  useMutation({ mutationFn: (b: { message: string; history: T.ChatTurn[] }) => api.post<T.ChatReply>("/assistant/chat/", b) });

// ---- trust ladder and demo bank
export function useMyTrust(extra: number) {
  return useQuery({ queryKey: ["my-trust", extra], queryFn: () => api.get<T.Trust>("/my/trust/" + qs({ extra })) });
}
export function useClientTrust(id: number) {
  return useQuery({ queryKey: ["client-trust", id], queryFn: () => api.get<T.Trust>(`/clients/${id}/trust/`), enabled: id > 0 });
}
export function useMockBank(code: string) {
  return useQuery({ queryKey: ["mock-bank", code], queryFn: () => api.get<T.PaymentIntent>(`/mock-bank/${code}/`), retry: false });
}

// ---- payments
export function usePayments(params: Params) {
  return useQuery({ queryKey: ["payments", params], queryFn: () => api.get<T.Page<T.PaymentRow>>("/payments/" + qs(params)) });
}
export function useUnmatched(params: Params) {
  return useQuery({ queryKey: ["unmatched", params], queryFn: () => api.get<T.Page<T.UnmatchedRow>>("/payments/unmatched/" + qs(params)) });
}

// ---- reports and lists
export function useCollections(params: Params) {
  return useQuery({ queryKey: ["collections", params], queryFn: () => api.get<{ results: T.LateRow[] }>("/collections/" + qs(params)) });
}
export function useSearch(q: string) {
  return useQuery({ queryKey: ["search", q], queryFn: () => api.get<T.SearchResult>("/search/" + qs({ q })), enabled: q.length > 0 });
}
export function useReports() {
  return useQuery({ queryKey: ["reports"], queryFn: () => api.get<T.Reports>("/reports/") });
}
export function useBackupInfo() {
  return useQuery({ queryKey: ["backup"], queryFn: () => api.get<{ audit_rows: T.AuditRow[]; last_backup: T.AuditRow | null }>("/backup/") });
}
export function useAudit(params: Params) {
  return useQuery({ queryKey: ["audit", params], queryFn: () => api.get<T.Page<T.AuditRow>>("/audit/" + qs(params)) });
}

// ---- admin
export function useProducts(activeOnly = false) {
  return useQuery({ queryKey: ["products", activeOnly], queryFn: () => api.get<T.Product[]>("/products/" + qs({ active: activeOnly ? 1 : undefined })) });
}
export function useUsers() {
  return useQuery({ queryKey: ["users"], queryFn: () => api.get<T.UserRow[]>("/users/") });
}

// ---- changes. They all reload the data on screen when they succeed.
// The AI review is not reloaded: it is read once per loan and language, and after a decision it is not shown any more.
function useChange<In, Out>(run: (input: In) => Promise<Out>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: run,
    onSuccess: () => client.invalidateQueries({ predicate: (query) => query.queryKey[0] !== "ai-review" }),
  });
}

export const useCreateClient = () => useChange((b: T.ClientInput) => api.post<T.ClientFull>("/clients/", b));
export const useUpdateClient = (id: number) => useChange((b: Partial<T.ClientInput>) => api.patch<T.ClientFull>(`/clients/${id}/`, b));
export const useDeleteClient = () => useChange((id: number) => api.delete(`/clients/${id}/`));

export const useCreateLoan = () => useChange((b: T.LoanInput) => api.post<T.LoanDetail>("/loans/", b));
export const useDecide = (id: number) =>
  useChange((b: { decision: "approve" | "reject"; comment: string }) => api.post<T.LoanDetail>(`/loans/${id}/decide/`, b));
export const useDisburse = (id: number) => useChange(() => api.post<T.LoanDetail>(`/loans/${id}/disburse/`));
export const useRequestRestructure = (id: number) =>
  useChange((b: { new_term_months: number; comment: string }) => api.post<T.LoanDetail>(`/loans/${id}/restructure/`, b));
export const useCloseEarly = (id: number) =>
  useChange((b: { amount_kzt: string; bank_ref: string }) => api.post<T.LoanDetail>(`/loans/${id}/close-early/`, b));
export const useDecideRestructure = () =>
  useChange((b: { id: number; decision: "approve" | "reject" }) =>
    api.post<T.LoanDetail>(`/restructure/${b.id}/decide/`, { decision: b.decision }));

export const usePayIntent = (id: number) =>
  useChange((kind: T.PaymentIntent["kind"]) => api.post<T.PaymentIntent>(`/loans/${id}/pay-intent/`, { kind }));
export const useConfirmIntent = (code: string) => useChange(() => api.post<T.IntentResult>(`/mock-bank/${code}/confirm/`));
export const useCancelIntent = (code: string) => useChange(() => api.post<T.PaymentIntent>(`/mock-bank/${code}/cancel/`));
export const useChangePassword = () =>
  useMutation({
    mutationFn: (b: { current_password: string; new_password: string; repeat: string }) =>
      api.post<{ detail: string }>("/auth/change-password/", b),
  });

export const useImportCsv = () =>
  useChange((file: File) => {
    const form = new FormData();
    form.append("file", file);
    return api.post<T.ImportResult>("/payments/import/", form);
  });
export const useResolve = () =>
  useChange((b: { id: number; loan_id: number }) => api.post(`/payments/unmatched/${b.id}/resolve/`, { loan_id: b.loan_id }));
export const useAiSuggest = () =>
  useChange((b: { id: number; force?: boolean }) =>
    api.post<{ suggestion: T.AiSuggestion }>(`/payments/unmatched/${b.id}/ai-suggest/`, { force: !!b.force }));
export const useAiSummary = () =>
  useQuery({ queryKey: ["ai-summary"], queryFn: () => api.get<T.AiSummary>("/payments/unmatched/ai-summary/") });
export const useAiRuns = (params: Params) =>
  useQuery({ queryKey: ["ai-runs", params], queryFn: () => api.get<T.AiRunPage>("/ai-runs/" + qs(params)) });
export const useDismiss = () =>
  useChange((b: { id: number; note: string }) => api.post(`/payments/unmatched/${b.id}/dismiss/`, { note: b.note }));

export const useSaveProduct = (id?: number) =>
  useChange((b: Partial<T.ProductInput>) => (id ? api.patch<T.Product>(`/products/${id}/`, b) : api.post<T.Product>("/products/", b)));
export const useDeleteProduct = () => useChange((id: number) => api.delete(`/products/${id}/`));
export const useSaveUser = (id?: number) =>
  useChange((b: Partial<T.UserInput>) => (id ? api.patch<T.UserRow>(`/users/${id}/`, b) : api.post<T.UserRow>("/users/", b)));
export const useDeleteUser = () => useChange((id: number) => api.delete(`/users/${id}/`));

export function useDownloadBackup() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async () => {
      const { blob, filename } = await downloadPost("/backup/download/");
      saveFile(blob, filename);
    },
    onSuccess: () => client.invalidateQueries(),
  });
}
export function useDownloadLateCsv() {
  return useMutation({
    // The same filter as the list on screen: the file has the same rows.
    mutationFn: async (minDays: string) => {
      const { blob, filename } = await downloadGet("/collections/export.csv" + qs({ min_days: minDays }));
      saveFile(blob, filename);
    },
  });
}
