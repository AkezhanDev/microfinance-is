import { MutationCache, QueryCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";

import { ApiError } from "./api/client";
import App from "./App";
import { AuthProvider } from "./auth/AuthContext";
import { ToastHost } from "./components/Toast";
import i18n from "./i18n";
import "./index.css";
import { showToast } from "./lib/toast";
import { ThemeProvider } from "./theme/ThemeProvider";

// Central error handling: the server text ("detail") becomes a toast.
// Field errors ("fields") are shown by each form under its inputs.
function onMutationError(error: unknown) {
  if (error instanceof ApiError) showToast("error", error.message || i18n.t("error.generic"));
  else showToast("error", i18n.t("error.generic"));
}

const queryClient: QueryClient = new QueryClient({
  queryCache: new QueryCache({
    onError: (error, query) => {
      // The session ended while the page was open: go back to the login page.
      if (error instanceof ApiError && error.code === "not_authenticated" && query.queryKey[0] !== "me") {
        queryClient.setQueryData(["me"], null);
        showToast("info", i18n.t("error.session"));
      }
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

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <ThemeProvider>
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <AuthProvider>
            <App />
            <ToastHost />
          </AuthProvider>
        </BrowserRouter>
      </QueryClientProvider>
    </ThemeProvider>
  </StrictMode>,
);
