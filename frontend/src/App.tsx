import { Navigate, Route, Routes } from "react-router-dom";

import { RequireAuth, RequireFlag, RequireMenu } from "./auth/guards";
import { Layout } from "./components/Layout";
import { NotFoundView } from "./components/ErrorViews";
import { usePageTitle } from "./lib/pageTitle";
import AccountPage from "./pages/AccountPage";
import AiRunsPage from "./pages/AiRunsPage";
import AuditPage from "./pages/AuditPage";
import BackupPage from "./pages/BackupPage";
import ClientDetailPage from "./pages/ClientDetailPage";
import ClientFormPage from "./pages/ClientFormPage";
import ClientsPage from "./pages/ClientsPage";
import CollectionsPage from "./pages/CollectionsPage";
import DashboardPage from "./pages/DashboardPage";
import ImportPage from "./pages/ImportPage";
import LoanDetailPage from "./pages/LoanDetailPage";
import LoanNewPage from "./pages/LoanNewPage";
import LoansPage from "./pages/LoansPage";
import LoginPage from "./pages/LoginPage";
import MockBankPage from "./pages/MockBankPage";
import PaymentsPage from "./pages/PaymentsPage";
import ProductsPage from "./pages/ProductsPage";
import ReportsPage from "./pages/ReportsPage";
import SearchPage from "./pages/SearchPage";
import TrustPage from "./pages/TrustPage";
import UnmatchedPage from "./pages/UnmatchedPage";
import UsersPage from "./pages/UsersPage";

export default function App() {
  usePageTitle();
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<RequireAuth />}>
        <Route element={<Layout />}>
          <Route index element={<DashboardPage />} />
          <Route path="loans/:id" element={<LoanDetailPage />} />
          <Route path="account" element={<AccountPage />} />
          <Route element={<RequireMenu item="trust" />}>
            <Route path="trust" element={<TrustPage />} />
            <Route path="mock-bank/:code" element={<MockBankPage />} />
          </Route>

          <Route element={<RequireMenu item="clients" />}>
            <Route path="clients" element={<ClientsPage />} />
            <Route path="clients/:id" element={<ClientDetailPage />} />
          </Route>
          <Route element={<RequireFlag flag="can_new_client" />}>
            <Route path="clients/new" element={<ClientFormPage />} />
          </Route>
          <Route element={<RequireMenu item="users" />}>
            <Route path="clients/:id/edit" element={<ClientFormPage />} />
            <Route path="users" element={<UsersPage />} />
          </Route>

          <Route element={<RequireMenu item="loans" />}>
            <Route path="loans" element={<LoansPage />} />
          </Route>
          <Route element={<RequireFlag flag="can_new_loan" />}>
            <Route path="loans/new" element={<LoanNewPage />} />
          </Route>

          <Route element={<RequireMenu item="payments" />}>
            <Route path="payments" element={<PaymentsPage />} />
          </Route>
          <Route element={<RequireMenu item="import" />}>
            <Route path="payments/import" element={<ImportPage />} />
            <Route path="payments/unmatched" element={<UnmatchedPage />} />
          </Route>
          <Route element={<RequireMenu item="airuns" />}>
            <Route path="ai-runs" element={<AiRunsPage />} />
          </Route>
          <Route element={<RequireMenu item="collections" />}>
            <Route path="collections" element={<CollectionsPage />} />
          </Route>
          <Route element={<RequireMenu item="search" />}>
            <Route path="search" element={<SearchPage />} />
          </Route>
          <Route element={<RequireMenu item="reports" />}>
            <Route path="reports" element={<ReportsPage />} />
          </Route>
          <Route element={<RequireMenu item="backup" />}>
            <Route path="backup" element={<BackupPage />} />
          </Route>
          <Route element={<RequireMenu item="audit" />}>
            <Route path="audit" element={<AuditPage />} />
          </Route>
          <Route element={<RequireMenu item="products" />}>
            <Route path="products" element={<ProductsPage />} />
          </Route>
          <Route path="*" element={<NotFoundView />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
