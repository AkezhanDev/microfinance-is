import { MutationCache, QueryCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";

import { ApiError } from "./api/client";
import App from "./App";
import { AuthProvider } from "./auth/AuthContext";
import { ConnectionBanner } from "./components/ConnectionBanner";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { ToastHost } from "./components/Toast";
import i18n from "./i18n";
import "./index.css";
import { markSessionExpired } from "./lib/session";
import { showToast } from "./lib/toast";
import { ThemeProvider } from "./theme/ThemeProvider";

// Central error handling: the server text ("detail") becomes a toast.
// Field errors ("fields") are shown by each form under its inputs.
function onMutationError(error: unknown) {
  if (isSessionEnd(error)) return endSession(); // the login page explains it
  if (error instanceof ApiError) showToast("error", error.message || i18n.t("error.generic"));
  else showToast("error", i18n.t("error.generic"));
}

/** The server says the session is over (401). */
function isSessionEnd(error: unknown) {
  return error instanceof ApiError && error.code === "not_authenticated";
}

/** One way out for queries and mutations: remember why, go to the login page (the guard does the redirect). */
function endSession() {
  if (queryClient.getQueryData(["me"])) {
    markSessionExpired();
    queryClient.setQueryData(["me"], null);
  }
}

const queryClient: QueryClient = new QueryClient({
  queryCache: new QueryCache({
    onError: (error, query) => {
      // The session ended while the page was open: go back to the login page.
      if (isSessionEnd(error) && query.queryKey[0] !== "me") endSession();
    },
  }),
  mutationCache: new MutationCache({ onError: onMutationError }),
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: (count, error) => !(error instanceof ApiError && error.status >= 400 && error.status < 500) && count < 1,
    },
  },
});

// The browser is online again: ask the server again for what failed.
window.addEventListener("online", () => void queryClient.refetchQueries({ predicate: (q) => q.state.status === "error" }));

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <ThemeProvider>
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <ErrorBoundary>
            <AuthProvider>
              <ConnectionBanner />
              <App />
              <ToastHost />
            </AuthProvider>
          </ErrorBoundary>
        </BrowserRouter>
      </QueryClientProvider>
    </ThemeProvider>
  </StrictMode>,
);
