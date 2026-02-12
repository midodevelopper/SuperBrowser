import axios, { AxiosError, AxiosResponse, InternalAxiosRequestConfig } from 'axios';
import { generateRequestId, logAPIRequest, logAPIResponse, getCorrelationId } from './gui-logger';

// Extend config to include timing metadata
interface RequestConfigWithTiming extends InternalAxiosRequestConfig {
  metadata?: {
    requestId: string;
    startTime: number;
  };
}

// API client configured for the Super Browser backend
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8765/api/v1',
  headers: {
    'Content-Type': 'application/json',
    'X-Local-Token': import.meta.env.VITE_API_TOKEN || 'local-token-placeholder',
  },
  timeout: 30000, // 30 seconds timeout
});

// Request interceptor for timing and logging
api.interceptors.request.use((config: RequestConfigWithTiming) => {
  const requestId = generateRequestId();
  const correlationId = getCorrelationId();

  // Store timing metadata
  config.metadata = {
    requestId,
    startTime: Date.now(),
  };

  // Add correlation headers for tracing
  config.headers['X-Request-ID'] = requestId;
  config.headers['X-Correlation-ID'] = correlationId;

  // Log API request - but omit body for log upload endpoints to prevent recursive logging
  const endpoint = config.url || 'unknown';
  const isLogEndpoint = endpoint.includes('/gui-logs') || endpoint.includes('/observability');
  logAPIRequest(
    config.method?.toUpperCase() || 'GET',
    endpoint,
    requestId,
    isLogEndpoint ? undefined : config.data  // Don't log the body for log endpoints
  );

  // Dev console logging - omit body for log endpoints or large payloads to prevent recursion
  if (import.meta.env.DEV) {
    const hasBody = config.data !== undefined;
    const bodySize = hasBody ? JSON.stringify(config.data).length : 0;
    const hideBody = isLogEndpoint || bodySize > 1000;
    if (hideBody) {
      console.log(`[API] ${config.method?.toUpperCase()} ${config.url} [body omitted, ${bodySize} bytes]`);
    } else if (hasBody) {
      console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`, config.data);
    } else {
      console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`);
    }
  }

  return config;
});

// Response interceptor for error handling and logging
api.interceptors.response.use(
  (response: AxiosResponse) => {
    // Log successful response timing
    const config = response.config as RequestConfigWithTiming;
    if (config.metadata) {
      const duration = Date.now() - config.metadata.startTime;
      logAPIResponse(
        config.method?.toUpperCase() || 'GET',
        config.url || 'unknown',
        config.metadata.requestId,
        response.status,
        duration
      );
    }
    return response;
  },
  (error: AxiosError) => {
    // Calculate duration
    const config = error.config as RequestConfigWithTiming | undefined;
    const duration = config?.metadata
      ? Date.now() - config.metadata.startTime
      : 0;
    const requestId = config?.metadata?.requestId || 'unknown';

    // Log API error
    logAPIResponse(
      config?.method?.toUpperCase() || 'GET',
      config?.url || 'unknown',
      requestId,
      error.response?.status || 0,
      duration,
      error
    );

    // Extract error details
    const errorResponse = error.response?.data as {
      detail?: { code?: string; message?: string } | string;
    };

    let errorMessage = 'An unexpected error occurred';
    let errorCode = 'UNKNOWN_ERROR';

    if (errorResponse?.detail) {
      if (typeof errorResponse.detail === 'string') {
        errorMessage = errorResponse.detail;
      } else if (errorResponse.detail.message) {
        errorMessage = errorResponse.detail.message;
        errorCode = errorResponse.detail.code || errorCode;
      }
    } else if (error.message) {
      errorMessage = error.message;
    }

    // Create enhanced error with request ID for tracing
    const enhancedError = new Error(errorMessage) as Error & {
      code: string;
      status: number | undefined;
      originalError: AxiosError;
      requestId: string;
    };
    enhancedError.code = errorCode;
    enhancedError.status = error.response?.status;
    enhancedError.originalError = error;
    enhancedError.requestId = requestId;

    return Promise.reject(enhancedError);
  }
);

export type ApiError = Error & {
  code: string;
  status?: number;
  originalError: AxiosError;
  requestId: string;
};

export default api;
