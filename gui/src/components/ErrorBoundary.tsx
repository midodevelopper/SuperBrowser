/**
 * Error Boundary Component
 *
 * Catches React component errors and logs them with memory information.
 * Provides a fallback UI when errors occur.
 * Enhanced with correlation IDs and error categorization.
 */

import { Component, ErrorInfo, ReactNode } from 'react';
import {
  guiLog,
  getMemoryStatus,
  flushGUILogs,
  logComponentError,
  getCorrelationId,
  getErrorHint,
} from '@/lib/gui-logger';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { AlertTriangle, RefreshCw, Home, Copy, Check } from 'lucide-react';

interface Props {
  children: ReactNode;
  componentName?: string;  // Name of the component for better error tracking
  fallback?: ReactNode;
  onError?: (error: Error, errorInfo: ErrorInfo) => void;
}

interface State {
  hasError: boolean;
  error: Error | null;
  errorInfo: ErrorInfo | null;
  memoryStatus: ReturnType<typeof getMemoryStatus> | null;
  correlationId: string | null;
  copied: boolean;
}

export class ErrorBoundary extends Component<Props, State> {
  public state: State = {
    hasError: false,
    error: null,
    errorInfo: null,
    memoryStatus: null,
    correlationId: null,
    copied: false,
  };

  public static getDerivedStateFromError(error: Error): Partial<State> {
    return {
      hasError: true,
      error,
      correlationId: getCorrelationId(),
    };
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo): void {
    const memoryStatus = getMemoryStatus();
    const componentName = this.props.componentName || 'UnknownComponent';

    this.setState({
      errorInfo,
      memoryStatus,
    });

    // Use enhanced component error logging
    logComponentError(componentName, error, {
      componentStack: errorInfo.componentStack || undefined,
    });

    // Also log with memory context for detailed analysis
    guiLog('error', `React Error Boundary caught error: ${error.message}`, {
      componentName,
      errorName: error.name,
      errorMessage: error.message,
      componentStack: errorInfo.componentStack,
      stackTrace: error.stack,
      correlationId: this.state.correlationId,
      resolutionHint: getErrorHint(error.message),
      memoryStatus: memoryStatus.available ? {
        used: memoryStatus.used,
        total: memoryStatus.total,
        limit: memoryStatus.limit,
        usagePercent: memoryStatus.usagePercent?.toFixed(1) + '%',
        status: memoryStatus.status,
      } : 'Memory API not available',
      url: window.location.href,
      timestamp: new Date().toISOString(),
      possibleCause: memoryStatus.status === 'CRITICAL'
        ? 'OUT_OF_MEMORY'
        : memoryStatus.status === 'WARNING'
          ? 'HIGH_MEMORY_USAGE'
          : 'COMPONENT_ERROR',
    });

    // Immediately flush the error log
    flushGUILogs();

    // Call optional error handler
    this.props.onError?.(error, errorInfo);
  }

  private handleReload = (): void => {
    window.location.reload();
  };

  private handleGoHome = (): void => {
    window.location.href = '/';
  };

  private handleCopyCorrelationId = (): void => {
    if (this.state.correlationId) {
      navigator.clipboard.writeText(this.state.correlationId);
      this.setState({ copied: true });
      setTimeout(() => this.setState({ copied: false }), 2000);
    }
  };

  public render(): ReactNode {
    if (this.state.hasError) {
      // Custom fallback provided
      if (this.props.fallback) {
        return this.props.fallback;
      }

      const { error, memoryStatus, correlationId, copied } = this.state;
      const isMemoryIssue = memoryStatus?.status === 'CRITICAL' || memoryStatus?.status === 'WARNING';
      const errorHint = error ? getErrorHint(error.message) : 'Check the error details for more information.';

      // Default error UI
      return (
        <div className="min-h-screen flex items-center justify-center p-4 bg-background">
          <Card className="max-w-lg w-full">
            <CardHeader>
              <div className="flex items-center gap-3">
                <div className={`p-2 rounded-full ${isMemoryIssue ? 'bg-red-500/10' : 'bg-yellow-500/10'}`}>
                  <AlertTriangle className={`h-6 w-6 ${isMemoryIssue ? 'text-red-500' : 'text-yellow-500'}`} />
                </div>
                <div>
                  <CardTitle>
                    {isMemoryIssue ? 'Out of Memory Error' : 'Something went wrong'}
                  </CardTitle>
                  <CardDescription>
                    {isMemoryIssue
                      ? 'The application ran out of memory and crashed.'
                      : this.props.componentName
                        ? `An error occurred in the ${this.props.componentName} component.`
                        : 'An unexpected error occurred in the application.'}
                  </CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              {/* Error Details */}
              <div className="p-3 bg-muted rounded-lg">
                <p className="text-sm font-medium text-destructive">
                  {error?.name}: {error?.message}
                </p>
              </div>

              {/* Resolution Hint */}
              <div className="p-3 bg-blue-500/10 rounded-lg">
                <p className="text-sm font-medium mb-1">Suggested Fix:</p>
                <p className="text-sm text-muted-foreground">{errorHint}</p>
              </div>

              {/* Memory Status */}
              {memoryStatus?.available && (
                <div className="p-3 bg-muted rounded-lg">
                  <p className="text-sm font-medium mb-2">Memory Status at Crash:</p>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <span className="text-muted-foreground">Used:</span>
                    <span className="font-mono">{memoryStatus.used}</span>
                    <span className="text-muted-foreground">Limit:</span>
                    <span className="font-mono">{memoryStatus.limit}</span>
                    <span className="text-muted-foreground">Usage:</span>
                    <span className={`font-mono ${
                      memoryStatus.status === 'CRITICAL' ? 'text-red-500' :
                      memoryStatus.status === 'WARNING' ? 'text-yellow-500' : ''
                    }`}>
                      {memoryStatus.usagePercent?.toFixed(1)}%
                    </span>
                  </div>
                </div>
              )}

              {/* Correlation ID for debugging */}
              {correlationId && (
                <div className="p-3 bg-muted rounded-lg">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-xs text-muted-foreground">Error Reference ID:</p>
                      <p className="text-xs font-mono">{correlationId}</p>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={this.handleCopyCorrelationId}
                      className="h-8 px-2"
                    >
                      {copied ? (
                        <Check className="h-4 w-4 text-green-500" />
                      ) : (
                        <Copy className="h-4 w-4" />
                      )}
                    </Button>
                  </div>
                </div>
              )}

              {/* Suggestions */}
              {isMemoryIssue && (
                <div className="text-sm text-muted-foreground">
                  <p className="font-medium mb-1">Suggestions:</p>
                  <ul className="list-disc list-inside space-y-1">
                    <li>Close other browser profiles</li>
                    <li>Reduce the number of open tabs</li>
                    <li>Restart the application</li>
                  </ul>
                </div>
              )}

              {/* Actions */}
              <div className="flex gap-2">
                <Button onClick={this.handleReload} className="flex-1">
                  <RefreshCw className="h-4 w-4 mr-2" />
                  Reload Page
                </Button>
                <Button variant="outline" onClick={this.handleGoHome} className="flex-1">
                  <Home className="h-4 w-4 mr-2" />
                  Go to Dashboard
                </Button>
              </div>

              <p className="text-xs text-muted-foreground text-center">
                This error has been logged for debugging purposes.
                {correlationId && ' Share the Error Reference ID when reporting this issue.'}
              </p>
            </CardContent>
          </Card>
        </div>
      );
    }

    return this.props.children;
  }
}

/**
 * Higher-order component to wrap any component with error boundary
 */
export function withErrorBoundary<P extends object>(
  WrappedComponent: React.ComponentType<P>,
  componentName?: string
): React.FC<P> {
  return function WithErrorBoundary(props: P) {
    return (
      <ErrorBoundary componentName={componentName || WrappedComponent.displayName || WrappedComponent.name}>
        <WrappedComponent {...props} />
      </ErrorBoundary>
    );
  };
}

export default ErrorBoundary;
