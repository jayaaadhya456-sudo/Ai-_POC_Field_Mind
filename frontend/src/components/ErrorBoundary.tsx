import { AlertTriangle } from "lucide-react";
import { Component, type ReactNode } from "react";

interface State {
  error: Error | null;
}

// Catches render-time errors so a single bad screen doesn't white-screen the app.
export class ErrorBoundary extends Component<{ children: ReactNode }, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error) {
    // In production this would ship to an error sink (Sentry / App Insights).
    console.error("UI error boundary caught:", error);
  }

  render() {
    if (this.state.error) {
      return (
        <div className="flex min-h-screen flex-col items-center justify-center bg-slate-100 p-6 text-center">
          <AlertTriangle className="mb-3 h-10 w-10 text-rose-500" />
          <h1 className="text-lg font-semibold text-slate-800">Something went wrong</h1>
          <p className="mt-1 max-w-md text-sm text-slate-500">{this.state.error.message}</p>
          <button
            onClick={() => this.setState({ error: null })}
            className="mt-4 rounded-lg bg-brand px-4 py-2 text-sm font-semibold text-white"
          >
            Try again
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
