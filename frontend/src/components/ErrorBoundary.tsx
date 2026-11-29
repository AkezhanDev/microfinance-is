import { Component, type ErrorInfo, type ReactNode } from "react";

import { ServerErrorView } from "./ErrorViews";

/** A crash while drawing a page shows a friendly 500 page, not a blank screen. */
export class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error(error, info.componentStack); // for the developer console only, never shown to the person
  }

  render() {
    return this.state.failed ? <ServerErrorView /> : this.props.children;
  }
}
