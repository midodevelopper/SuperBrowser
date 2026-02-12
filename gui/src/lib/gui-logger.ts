/**
 * GUI Browser Logger
 *
 * Captures all browser activity and sends to backend:
 * - Console logs (log, info, warn, error, debug)
 * - JavaScript errors (window.onerror)
 * - Unhandled promise rejections
 * - Network requests (via PerformanceObserver)
 * - CSP violations
 * - Memory pressure and out of memory events
 * - Page crashes and recovery
 * - User actions (clicks, navigation, form interactions)
 * - API request/response details
 * - Performance metrics
 */

import { api } from './axios';

// Error categories for better classification and debugging
export const ERROR_CATEGORIES = {
  NETWORK: 'network',           // Network/API errors
  VALIDATION: 'validation',     // Form validation errors
  AUTH: 'auth',                 // Authentication/authorization errors
  RUNTIME: 'runtime',           // JavaScript runtime errors
  MEMORY: 'memory',             // Memory-related issues
  RENDER: 'render',             // React rendering errors
  STATE: 'state',               // State management errors
  NAVIGATION: 'navigation',     // Router/navigation errors
  RESOURCE: 'resource',         // Resource loading errors (images, scripts)
  UNKNOWN: 'unknown',           // Uncategorized errors
} as const;

export type ErrorCategory = typeof ERROR_CATEGORIES[keyof typeof ERROR_CATEGORIES];

// Error severity levels
export const ERROR_SEVERITY = {
  CRITICAL: 'critical',   // App-breaking, needs immediate attention
  HIGH: 'high',           // Major functionality impacted
  MEDIUM: 'medium',       // Some functionality affected
  LOW: 'low',             // Minor issues, cosmetic
  INFO: 'info',           // Informational, not an error
} as const;

export type ErrorSeverity = typeof ERROR_SEVERITY[keyof typeof ERROR_SEVERITY];

// User action types
export const USER_ACTIONS = {
  CLICK: 'click',
  NAVIGATION: 'navigation',
  FORM_SUBMIT: 'form_submit',
  FORM_INPUT: 'form_input',
  KEYBOARD: 'keyboard',
  SCROLL: 'scroll',
  API_CALL: 'api_call',
  PROFILE_ACTION: 'profile_action',
  SESSION_ACTION: 'session_action',
} as const;

export type UserAction = typeof USER_ACTIONS[keyof typeof USER_ACTIONS];

// Types
interface GUILogEntry {
  level: 'error' | 'warn' | 'info' | 'debug';
  source: 'console' | 'error' | 'unhandledrejection' | 'network' | 'csp' | 'memory' | 'crash' | 'user_action' | 'api' | 'performance' | 'component';
  message: string;
  stack_trace?: string;
  url?: string;
  line_number?: number;
  column_number?: number;
  user_agent?: string;
  details?: Record<string, unknown>;
  // Enhanced fields
  correlation_id?: string;
  error_category?: ErrorCategory;
  error_severity?: ErrorSeverity;
  user_action?: UserAction;
  component_name?: string;
  profile_id?: string;
  request_id?: string;
  duration_ms?: number;
  resolution_hint?: string;
}

// Memory info interface (Chrome/Edge specific)
interface PerformanceMemory {
  jsHeapSizeLimit: number;
  totalJSHeapSize: number;
  usedJSHeapSize: number;
}

interface PerformanceWithMemory extends Performance {
  memory?: PerformanceMemory;
}

// Configuration
const CONFIG = {
  // Buffer logs and send in batches
  batchSize: 10,
  batchIntervalMs: 5000,
  // Max logs to keep in buffer if offline
  maxBufferSize: 100,
  // Enable/disable specific log types
  captureConsole: true,
  captureErrors: true,
  captureNetwork: true,
  captureCSP: true,
  captureMemory: true,
  captureUserActions: true,
  captureAPIDetails: true,
  capturePerformance: true,
  // Minimum log level to capture (debug < info < warn < error)
  minLevel: 'debug' as const,
  // Memory monitoring settings
  memoryCheckIntervalMs: 10000, // Check memory every 10 seconds
  memoryWarningThreshold: 0.85, // Warn at 85% heap usage
  memoryCriticalThreshold: 0.95, // Critical at 95% heap usage
  // User action tracking
  trackClicks: true,
  trackNavigation: true,
  trackFormSubmits: true,
  // Performance thresholds
  slowApiThresholdMs: 2000, // Log API calls slower than this
  slowRenderThresholdMs: 100, // Log renders slower than this
};

// Session correlation ID (unique per page load)
let sessionCorrelationId: string = '';

/**
 * Generate a unique correlation ID
 */
function generateCorrelationId(): string {
  return `${Date.now().toString(36)}-${Math.random().toString(36).substr(2, 9)}`;
}

/**
 * Get or create session correlation ID
 */
function getSessionCorrelationId(): string {
  if (!sessionCorrelationId) {
    sessionCorrelationId = generateCorrelationId();
  }
  return sessionCorrelationId;
}

/**
 * Extract profile_id from current URL pathname
 * Matches /profiles/{uuid} pattern
 */
function getProfileIdFromUrl(): string | undefined {
  if (typeof window === 'undefined') return undefined;
  const match = window.location.pathname.match(
    /profiles\/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})/i
  );
  return match ? match[1] : undefined;
}

/**
 * Generate a request-specific correlation ID
 */
export function generateRequestId(): string {
  return `${getSessionCorrelationId()}-${generateCorrelationId()}`;
}

// Error pattern matching for categorization
const ERROR_PATTERNS: Array<{ pattern: RegExp; category: ErrorCategory; severity: ErrorSeverity; hint: string }> = [
  // Crash detection (check early - important)
  { pattern: /crash|abnormal\s*termination/i, category: 'runtime', severity: 'high', hint: 'Application crashed. Check memory usage and recent actions.' },
  // Slow API / Performance warnings (informational)
  { pattern: /slow\s*api/i, category: 'network', severity: 'low', hint: 'API response was slow. Check backend performance or network.' },
  // CSP Violations
  { pattern: /csp\s*violation|content\s*security\s*policy/i, category: 'resource', severity: 'low', hint: 'Content Security Policy blocked a resource. Review CSP settings.' },
  // XHR/Network errors (most common - check first)
  { pattern: /xmlhttprequest.*localhost/i, category: 'network', severity: 'medium', hint: 'Backend server may be down or restarting. Wait and retry.' },
  { pattern: /network\s*error|failed\s*to\s*fetch|net::/i, category: 'network', severity: 'high', hint: 'Check if backend server is running and accessible' },
  { pattern: /timeout|timed?\s*out/i, category: 'network', severity: 'medium', hint: 'Request took too long. Check network connection or server load' },
  { pattern: /cors|cross-origin/i, category: 'network', severity: 'high', hint: 'CORS policy issue. Check server CORS configuration' },
  // HTTP status codes
  { pattern: /401|unauthorized/i, category: 'auth', severity: 'high', hint: 'Authentication failed. Check API token or re-login' },
  { pattern: /403|forbidden/i, category: 'auth', severity: 'high', hint: 'Access denied. Check user permissions' },
  { pattern: /404|not\s*found/i, category: 'network', severity: 'medium', hint: 'Resource not found. Check URL or if resource exists' },
  { pattern: /409|conflict/i, category: 'validation', severity: 'medium', hint: 'Resource conflict. Profile may already be running or locked' },
  // API Error patterns with 400 status (profile state errors)
  { pattern: /api\s*error:.*\/stop.*-?\s*400/i, category: 'validation', severity: 'low', hint: 'Profile is not running. Nothing to stop.' },
  { pattern: /api\s*error:.*\/cookie.*-?\s*400/i, category: 'validation', severity: 'low', hint: 'Profile must be running to access cookies. Start it first.' },
  { pattern: /api\s*error:.*\/session.*-?\s*400/i, category: 'validation', severity: 'low', hint: 'Profile must be running for session operations. Start it first.' },
  { pattern: /api\s*error:.*\/export.*-?\s*400/i, category: 'validation', severity: 'low', hint: 'Profile must be running for export operations. Start it first.' },
  { pattern: /api\s*error:.*-?\s*400/i, category: 'validation', severity: 'low', hint: 'Bad request. Check if profile is in the correct state.' },
  { pattern: /400.*stop|stop.*400/i, category: 'validation', severity: 'low', hint: 'Profile is not running. Nothing to stop.' },
  { pattern: /400.*cookie|cookie.*400/i, category: 'validation', severity: 'low', hint: 'Profile must be running to access cookies. Start it first.' },
  { pattern: /400.*session|session.*400|export.*400/i, category: 'validation', severity: 'low', hint: 'Profile must be running for session operations. Start it first.' },
  { pattern: /status\s*code\s*400/i, category: 'validation', severity: 'low', hint: 'Bad request. Check if profile is in the correct state.' },
  { pattern: /500|internal\s*server/i, category: 'network', severity: 'critical', hint: 'Server error. Check backend logs for details' },
  // Memory errors
  { pattern: /out\s*of\s*memory|heap|allocation/i, category: 'memory', severity: 'critical', hint: 'Memory exhausted. Try closing other tabs or refreshing' },
  { pattern: /memory\s*leak/i, category: 'memory', severity: 'high', hint: 'Possible memory leak detected. Report to developers' },
  // Render errors
  { pattern: /react|render|component|jsx/i, category: 'render', severity: 'high', hint: 'React rendering error. Check component props and state' },
  { pattern: /hydration/i, category: 'render', severity: 'medium', hint: 'SSR hydration mismatch. Check server and client rendering' },
  // Validation errors
  { pattern: /validation|invalid|required|format/i, category: 'validation', severity: 'low', hint: 'Input validation error. Check form data' },
  { pattern: /type\s*error|cannot\s*read|undefined/i, category: 'runtime', severity: 'high', hint: 'JavaScript type error. Check variable initialization' },
  // Profile-related errors (specific patterns)
  { pattern: /PROFILE_NOT_RUNNING/i, category: 'validation', severity: 'low', hint: 'Profile must be running for this action. Start it first.' },
  { pattern: /PROFILE_LOCKED/i, category: 'validation', severity: 'medium', hint: 'Profile is in use by another process. Wait or force stop.' },
  { pattern: /PROFILE_ALREADY_RUNNING/i, category: 'validation', severity: 'low', hint: 'Profile is already running. Stop it first or use existing session.' },
  { pattern: /profile.*locked|locked.*profile/i, category: 'validation', severity: 'medium', hint: 'Profile is in use. Wait or stop the profile first' },
  { pattern: /profile.*running|running.*profile/i, category: 'validation', severity: 'low', hint: 'Profile must be stopped first for this action' },
  { pattern: /profile.*not.*running/i, category: 'validation', severity: 'low', hint: 'Profile must be running for this action. Start it first' },
  { pattern: /failed\s*to\s*stop\s*profile/i, category: 'validation', severity: 'low', hint: 'Profile is not running. Nothing to stop.' },
  { pattern: /failed\s*to\s*export\s*cookie/i, category: 'validation', severity: 'low', hint: 'Profile must be running to export cookies.' },
  { pattern: /failed\s*to\s*export\s*session/i, category: 'validation', severity: 'low', hint: 'Profile must be running to export session.' },
];

/**
 * Categorize an error based on its message
 */
function categorizeError(message: string, stack?: string): { category: ErrorCategory; severity: ErrorSeverity; hint: string } {
  const fullText = `${message} ${stack || ''}`;

  for (const { pattern, category, severity, hint } of ERROR_PATTERNS) {
    if (pattern.test(fullText)) {
      return { category, severity, hint };
    }
  }

  return { category: 'unknown', severity: 'medium', hint: 'Unknown error. Check console for more details' };
}

// Log buffer
let logBuffer: GUILogEntry[] = [];
let batchTimer: ReturnType<typeof setInterval> | null = null;
let memoryTimer: ReturnType<typeof setInterval> | null = null;
let isInitialized = false;
let networkObserver: PerformanceObserver | null = null;
// Track recent network URLs to avoid duplicate logging
const recentNetworkUrls = new Set<string>();
const MAX_RECENT_URLS = 100;
// Memory monitoring state
let lastMemoryWarningTime = 0;
const MEMORY_WARNING_COOLDOWN_MS = 30000; // Don't spam warnings
// Session storage keys for crash detection
const CRASH_DETECTION_KEY = 'sb_gui_session_active';
const LAST_PAGE_KEY = 'sb_gui_last_page';
const LAST_MEMORY_KEY = 'sb_gui_last_memory';

// Original console methods (saved before override)
const originalConsole = {
  log: console.log.bind(console),
  info: console.info.bind(console),
  warn: console.warn.bind(console),
  error: console.error.bind(console),
  debug: console.debug.bind(console),
};

/**
 * Add a log entry to the buffer
 */
function addLog(entry: GUILogEntry): void {
  // Add user agent
  entry.user_agent = navigator.userAgent;

  // Add correlation ID if not present
  if (!entry.correlation_id) {
    entry.correlation_id = getSessionCorrelationId();
  }

  // Add profile_id from URL if not already set
  if (!entry.profile_id) {
    entry.profile_id = getProfileIdFromUrl();
  }

  // Auto-categorize errors if not already categorized
  if (entry.level === 'error' && !entry.error_category) {
    const { category, severity, hint } = categorizeError(entry.message, entry.stack_trace);
    entry.error_category = category;
    entry.error_severity = severity;
    entry.resolution_hint = hint;
  }

  // Add to buffer
  logBuffer.push(entry);

  // Trim buffer if too large
  if (logBuffer.length > CONFIG.maxBufferSize) {
    logBuffer = logBuffer.slice(-CONFIG.maxBufferSize);
  }

  // Send immediately if buffer is full or if critical error
  if (logBuffer.length >= CONFIG.batchSize || entry.error_severity === 'critical') {
    flushLogs();
  }
}

/**
 * Send buffered logs to backend
 */
async function flushLogs(): Promise<void> {
  if (logBuffer.length === 0) return;

  const logsToSend = [...logBuffer];
  logBuffer = [];

  try {
    await api.post('/gui-logs/batch', { logs: logsToSend });
  } catch (error) {
    // Put logs back in buffer on failure (at the front)
    logBuffer = [...logsToSend, ...logBuffer].slice(0, CONFIG.maxBufferSize);
    // Use original console to avoid recursion
    originalConsole.debug('[GUILogger] Failed to send logs, will retry', error);
  }
}

/**
 * Format console arguments to string
 */
function formatArgs(args: unknown[]): string {
  return args.map(arg => {
    if (typeof arg === 'string') return arg;
    if (arg instanceof Error) return arg.message;
    try {
      return JSON.stringify(arg, null, 2);
    } catch {
      return String(arg);
    }
  }).join(' ');
}

/**
 * Override console methods to capture logs
 */
function setupConsoleCapture(): void {
  if (!CONFIG.captureConsole) return;

  const levels = ['log', 'info', 'warn', 'error', 'debug'] as const;

  levels.forEach(level => {
    const original = originalConsole[level];

    console[level] = (...args: unknown[]) => {
      // Call original
      original(...args);

      // Skip internal logger messages
      if (args[0] === '[GUILogger]') return;

      // Map console levels to our levels
      const logLevel = level === 'log' ? 'info' : level;

      // Add to log buffer
      addLog({
        level: logLevel as GUILogEntry['level'],
        source: 'console',
        message: formatArgs(args),
        url: window.location.href,
      });
    };
  });
}

/**
 * Setup error handlers
 */
function setupErrorCapture(): void {
  if (!CONFIG.captureErrors) return;

  // Global error handler
  window.onerror = (message, source, lineno, colno, error) => {
    addLog({
      level: 'error',
      source: 'error',
      message: String(message),
      stack_trace: error?.stack,
      url: source || window.location.href,
      line_number: lineno,
      column_number: colno,
    });
    return false; // Don't prevent default handling
  };

  // Unhandled promise rejections
  window.addEventListener('unhandledrejection', (event) => {
    const error = event.reason;
    addLog({
      level: 'error',
      source: 'unhandledrejection',
      message: error?.message || String(error),
      stack_trace: error?.stack,
      url: window.location.href,
    });
  });
}

/**
 * Setup network request capture using PerformanceObserver
 */
function setupNetworkCapture(): void {
  if (!CONFIG.captureNetwork) return;

  // Check if PerformanceObserver is available
  if (typeof PerformanceObserver === 'undefined') {
    originalConsole.debug('[GUILogger] PerformanceObserver not available');
    return;
  }

  try {
    networkObserver = new PerformanceObserver((list) => {
      const entries = list.getEntries();

      for (const entry of entries) {
        if (entry.entryType === 'resource') {
          const resourceEntry = entry as PerformanceResourceTiming;

          // Skip if we've already logged this URL recently (deduplication)
          const urlKey = `${resourceEntry.initiatorType}:${resourceEntry.name}`;
          if (recentNetworkUrls.has(urlKey)) {
            continue;
          }

          // Determine if it's an error (no transferSize usually means blocked or failed)
          const isError = resourceEntry.transferSize === 0 &&
                          resourceEntry.decodedBodySize === 0 &&
                          resourceEntry.encodedBodySize === 0;

          // Only log errors (not slow requests - they're usually fine)
          // Skip common polling endpoints that fail when backend is down
          const isPollingEndpoint = resourceEntry.name.includes('/status') ||
                                    resourceEntry.name.includes('/gui-logs');

          if (isError && !isPollingEndpoint) {
            // Track this URL to avoid duplicates
            recentNetworkUrls.add(urlKey);
            if (recentNetworkUrls.size > MAX_RECENT_URLS) {
              // Clear oldest entries (convert to array, slice, convert back)
              const urlArray = Array.from(recentNetworkUrls);
              recentNetworkUrls.clear();
              urlArray.slice(-MAX_RECENT_URLS / 2).forEach(u => recentNetworkUrls.add(u));
            }

            addLog({
              level: 'error',
              source: 'network',
              message: `${resourceEntry.initiatorType}: ${resourceEntry.name}`,
              url: resourceEntry.name,
              details: {
                initiatorType: resourceEntry.initiatorType,
                duration: Math.round(resourceEntry.duration),
                transferSize: resourceEntry.transferSize,
                decodedBodySize: resourceEntry.decodedBodySize,
                startTime: Math.round(resourceEntry.startTime),
                failed: true,
              },
            });
          }
        }
      }

      // Clear the performance buffer to prevent memory accumulation
      try {
        performance.clearResourceTimings();
      } catch {
        // Ignore if not supported
      }
    });

    // Set a resource timing buffer size limit
    try {
      performance.setResourceTimingBufferSize(50);
    } catch {
      // Ignore if not supported
    }

    networkObserver.observe({ entryTypes: ['resource'] });
  } catch (error) {
    originalConsole.debug('[GUILogger] Failed to setup network capture', error);
  }
}

/**
 * Setup CSP violation capture
 */
function setupCSPCapture(): void {
  if (!CONFIG.captureCSP) return;

  document.addEventListener('securitypolicyviolation', (event) => {
    addLog({
      level: 'error',
      source: 'csp',
      message: `CSP Violation: ${event.violatedDirective} - ${event.blockedURI}`,
      url: event.documentURI,
      details: {
        violatedDirective: event.violatedDirective,
        effectiveDirective: event.effectiveDirective,
        blockedURI: event.blockedURI,
        originalPolicy: event.originalPolicy,
        disposition: event.disposition,
        statusCode: event.statusCode,
        sourceFile: event.sourceFile,
        lineNumber: event.lineNumber,
        columnNumber: event.columnNumber,
      },
    });
  });
}

/**
 * Get current memory usage information
 */
function getMemoryInfo(): { used: number; total: number; limit: number; usagePercent: number } | null {
  const perf = performance as PerformanceWithMemory;
  if (!perf.memory) {
    return null;
  }

  const { usedJSHeapSize, totalJSHeapSize, jsHeapSizeLimit } = perf.memory;
  return {
    used: usedJSHeapSize,
    total: totalJSHeapSize,
    limit: jsHeapSizeLimit,
    usagePercent: usedJSHeapSize / jsHeapSizeLimit,
  };
}

/**
 * Format bytes to human-readable string
 */
function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

/**
 * Check for previous crash/abnormal termination
 */
function checkForPreviousCrash(): void {
  try {
    const wasActive = sessionStorage.getItem(CRASH_DETECTION_KEY);
    const lastPage = sessionStorage.getItem(LAST_PAGE_KEY);
    const lastMemory = sessionStorage.getItem(LAST_MEMORY_KEY);

    if (wasActive === 'true') {
      // Session was active but page reloaded - likely a crash
      const memoryInfo = lastMemory ? JSON.parse(lastMemory) : null;

      addLog({
        level: 'error',
        source: 'crash',
        message: `Possible crash/abnormal termination detected. Previous page: ${lastPage || 'unknown'}`,
        url: window.location.href,
        details: {
          previousPage: lastPage,
          lastKnownMemory: memoryInfo ? {
            used: formatBytes(memoryInfo.used),
            total: formatBytes(memoryInfo.total),
            limit: formatBytes(memoryInfo.limit),
            usagePercent: `${(memoryInfo.usagePercent * 100).toFixed(1)}%`,
          } : null,
          recoveredAt: new Date().toISOString(),
          reason: memoryInfo && memoryInfo.usagePercent > CONFIG.memoryCriticalThreshold
            ? 'LIKELY_OUT_OF_MEMORY'
            : 'UNKNOWN_CRASH',
        },
      });

      // Immediately flush this critical log
      flushLogs();
    }

    // Clear the flags
    sessionStorage.removeItem(CRASH_DETECTION_KEY);
    sessionStorage.removeItem(LAST_PAGE_KEY);
    sessionStorage.removeItem(LAST_MEMORY_KEY);
  } catch (e) {
    // sessionStorage might not be available
    originalConsole.debug('[GUILogger] Could not check for previous crash', e);
  }
}

/**
 * Mark session as active (for crash detection)
 */
function markSessionActive(): void {
  try {
    sessionStorage.setItem(CRASH_DETECTION_KEY, 'true');
    sessionStorage.setItem(LAST_PAGE_KEY, window.location.href);
  } catch {
    // Ignore if sessionStorage not available
  }
}

/**
 * Update last known memory state (for crash analysis)
 */
function updateLastMemoryState(memInfo: { used: number; total: number; limit: number; usagePercent: number }): void {
  try {
    sessionStorage.setItem(LAST_MEMORY_KEY, JSON.stringify(memInfo));
  } catch {
    // Ignore if sessionStorage not available
  }
}

/**
 * Clear crash detection flags (called on clean exit)
 */
function clearCrashDetection(): void {
  try {
    sessionStorage.removeItem(CRASH_DETECTION_KEY);
    sessionStorage.removeItem(LAST_PAGE_KEY);
    sessionStorage.removeItem(LAST_MEMORY_KEY);
  } catch {
    // Ignore
  }
}

/**
 * Monitor memory and log warnings/errors
 */
function checkMemory(): void {
  const memInfo = getMemoryInfo();
  if (!memInfo) return;

  // Store memory state in sessionStorage for crash analysis
  updateLastMemoryState(memInfo);

  const now = Date.now();
  const canLogWarning = now - lastMemoryWarningTime > MEMORY_WARNING_COOLDOWN_MS;

  // Critical memory usage (>95%)
  if (memInfo.usagePercent > CONFIG.memoryCriticalThreshold) {
    if (canLogWarning) {
      lastMemoryWarningTime = now;
      addLog({
        level: 'error',
        source: 'memory',
        message: `CRITICAL: Memory usage at ${(memInfo.usagePercent * 100).toFixed(1)}% - Out of Memory imminent!`,
        url: window.location.href,
        details: {
          status: 'CRITICAL',
          usedHeap: formatBytes(memInfo.used),
          totalHeap: formatBytes(memInfo.total),
          heapLimit: formatBytes(memInfo.limit),
          usagePercent: `${(memInfo.usagePercent * 100).toFixed(1)}%`,
          currentPage: window.location.pathname,
          timestamp: new Date().toISOString(),
          possibleCauses: [
            'Too many profiles loaded',
            'Large data sets in memory',
            'Memory leak in component',
            'Too many React re-renders',
          ],
        },
      });
      // Immediately flush critical logs
      flushLogs();
    }
  }
  // High memory usage warning (>85%)
  else if (memInfo.usagePercent > CONFIG.memoryWarningThreshold) {
    if (canLogWarning) {
      lastMemoryWarningTime = now;
      addLog({
        level: 'warn',
        source: 'memory',
        message: `WARNING: Memory usage at ${(memInfo.usagePercent * 100).toFixed(1)}% - approaching limit`,
        url: window.location.href,
        details: {
          status: 'WARNING',
          usedHeap: formatBytes(memInfo.used),
          totalHeap: formatBytes(memInfo.total),
          heapLimit: formatBytes(memInfo.limit),
          usagePercent: `${(memInfo.usagePercent * 100).toFixed(1)}%`,
          currentPage: window.location.pathname,
          timestamp: new Date().toISOString(),
        },
      });
    }
  }
}

/**
 * Setup memory monitoring
 */
function setupMemoryMonitoring(): void {
  if (!CONFIG.captureMemory) return;

  const perf = performance as PerformanceWithMemory;
  if (!perf.memory) {
    originalConsole.debug('[GUILogger] Performance.memory API not available (Chrome/Edge only)');
    return;
  }

  // Check for previous crash first
  checkForPreviousCrash();

  // Mark this session as active
  markSessionActive();

  // Initial memory check
  checkMemory();

  // Log initial memory state
  const memInfo = getMemoryInfo();
  if (memInfo) {
    addLog({
      level: 'info',
      source: 'memory',
      message: `Memory monitoring started. Current usage: ${(memInfo.usagePercent * 100).toFixed(1)}%`,
      url: window.location.href,
      details: {
        status: 'INITIALIZED',
        usedHeap: formatBytes(memInfo.used),
        totalHeap: formatBytes(memInfo.total),
        heapLimit: formatBytes(memInfo.limit),
        usagePercent: `${(memInfo.usagePercent * 100).toFixed(1)}%`,
      },
    });
  }

  // Periodic memory checks
  memoryTimer = setInterval(checkMemory, CONFIG.memoryCheckIntervalMs);

  // Also check memory on visibility change (returning to tab)
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') {
      checkMemory();
    }
  });

  // Update page location on navigation
  window.addEventListener('popstate', () => {
    try {
      sessionStorage.setItem(LAST_PAGE_KEY, window.location.href);
    } catch {
      // Ignore
    }
  });

  originalConsole.info('[GUILogger] Memory monitoring enabled');
}

/**
 * Initialize the GUI logger
 */
export function initGUILogger(options?: Partial<typeof CONFIG>): void {
  if (isInitialized) {
    originalConsole.debug('[GUILogger] Already initialized');
    return;
  }

  // Merge options
  Object.assign(CONFIG, options);

  originalConsole.info('[GUILogger] Initializing...');

  // Setup capture handlers
  setupConsoleCapture();
  setupErrorCapture();
  setupNetworkCapture();
  setupCSPCapture();
  setupMemoryMonitoring();
  setupUserActionTracking();
  initObservability();

  // Start batch timer
  batchTimer = setInterval(flushLogs, CONFIG.batchIntervalMs);

  // Flush on page unload and clear crash detection (clean exit)
  window.addEventListener('beforeunload', () => {
    clearCrashDetection();
    flushLogs();
  });

  // Flush on visibility change (when tab becomes hidden)
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') {
      flushLogs();
    }
  });

  isInitialized = true;
  originalConsole.info('[GUILogger] Initialized successfully');

  // Log initialization
  addLog({
    level: 'info',
    source: 'console',
    message: 'GUI Logger initialized',
    url: window.location.href,
  });
}

/**
 * Stop the GUI logger
 */
export function stopGUILogger(): void {
  if (!isInitialized) return;

  // Stop batch timer
  if (batchTimer) {
    clearInterval(batchTimer);
    batchTimer = null;
  }

  // Stop memory timer
  if (memoryTimer) {
    clearInterval(memoryTimer);
    memoryTimer = null;
  }

  // Disconnect network observer
  if (networkObserver) {
    networkObserver.disconnect();
    networkObserver = null;
  }

  // Clear recent URLs set
  recentNetworkUrls.clear();

  // Clear crash detection (clean shutdown)
  clearCrashDetection();

  // Flush remaining logs
  flushLogs();

  // Restore original console methods
  Object.assign(console, originalConsole);

  isInitialized = false;
  originalConsole.info('[GUILogger] Stopped');
}

/**
 * Manually log a message
 */
export function guiLog(
  level: GUILogEntry['level'],
  message: string,
  details?: Record<string, unknown>
): void {
  addLog({
    level,
    source: 'console',
    message,
    url: window.location.href,
    details,
  });
}

/**
 * Force flush logs immediately
 */
export function flushGUILogs(): Promise<void> {
  return flushLogs();
}

/**
 * Get current memory status (for display in UI)
 */
export function getMemoryStatus(): {
  available: boolean;
  used?: string;
  total?: string;
  limit?: string;
  usagePercent?: number;
  status?: 'OK' | 'WARNING' | 'CRITICAL';
} {
  const memInfo = getMemoryInfo();
  if (!memInfo) {
    return { available: false };
  }

  let status: 'OK' | 'WARNING' | 'CRITICAL' = 'OK';
  if (memInfo.usagePercent > CONFIG.memoryCriticalThreshold) {
    status = 'CRITICAL';
  } else if (memInfo.usagePercent > CONFIG.memoryWarningThreshold) {
    status = 'WARNING';
  }

  return {
    available: true,
    used: formatBytes(memInfo.used),
    total: formatBytes(memInfo.total),
    limit: formatBytes(memInfo.limit),
    usagePercent: memInfo.usagePercent * 100,
    status,
  };
}

/**
 * Force a memory check and log (for debugging)
 */
export function forceMemoryCheck(): void {
  checkMemory();
}

/**
 * Log a user action (click, navigation, form interaction)
 */
export function logUserAction(
  action: UserAction,
  target: string,
  details?: Record<string, unknown>
): void {
  if (!CONFIG.captureUserActions) return;

  addLog({
    level: 'info',
    source: 'user_action',
    message: `User action: ${action} on ${target}`,
    url: window.location.href,
    user_action: action,
    details: {
      action,
      target,
      timestamp: new Date().toISOString(),
      ...details,
    },
  });
}

/**
 * Log an API request with full details
 */
export function logAPIRequest(
  method: string,
  endpoint: string,
  requestId: string,
  requestBody?: unknown
): void {
  if (!CONFIG.captureAPIDetails) return;

  addLog({
    level: 'debug',
    source: 'api',
    message: `API Request: ${method} ${endpoint}`,
    url: endpoint,
    request_id: requestId,
    details: {
      method,
      endpoint,
      requestId,
      requestBody: requestBody ? JSON.stringify(requestBody).substring(0, 500) : undefined,
      timestamp: new Date().toISOString(),
    },
  });
}

/**
 * Log an API response with timing
 */
export function logAPIResponse(
  method: string,
  endpoint: string,
  requestId: string,
  status: number,
  durationMs: number,
  error?: unknown
): void {
  if (!CONFIG.captureAPIDetails) return;

  const isError = status >= 400;
  const isSlow = durationMs > CONFIG.slowApiThresholdMs;

  // Always log errors, only log slow responses if not an error
  if (!isError && !isSlow) {
    // Skip logging successful fast requests at debug level
    return;
  }

  const { category, severity, hint } = isError
    ? categorizeError(`HTTP ${status} ${endpoint}`)
    : { category: 'network' as ErrorCategory, severity: 'low' as ErrorSeverity, hint: 'Slow API response' };

  addLog({
    level: isError ? 'error' : 'warn',
    source: 'api',
    message: isError
      ? `API Error: ${method} ${endpoint} - ${status}`
      : `Slow API: ${method} ${endpoint} - ${durationMs}ms`,
    url: endpoint,
    request_id: requestId,
    duration_ms: durationMs,
    error_category: category,
    error_severity: severity,
    resolution_hint: hint,
    details: {
      method,
      endpoint,
      requestId,
      status,
      durationMs,
      isSlow,
      error: error ? String(error) : undefined,
      timestamp: new Date().toISOString(),
    },
  });
}

/**
 * Log a component error (for React Error Boundaries)
 */
export function logComponentError(
  componentName: string,
  error: Error,
  errorInfo?: { componentStack?: string }
): void {
  const { category, severity, hint } = categorizeError(error.message, error.stack);

  addLog({
    level: 'error',
    source: 'component',
    message: `Component Error in ${componentName}: ${error.message}`,
    stack_trace: error.stack,
    url: window.location.href,
    component_name: componentName,
    error_category: category,
    error_severity: severity,
    resolution_hint: hint,
    details: {
      componentName,
      errorMessage: error.message,
      componentStack: errorInfo?.componentStack,
      timestamp: new Date().toISOString(),
    },
  });

  // Immediately flush critical component errors
  flushLogs();
}

/**
 * Log a profile-related action for audit trail
 */
export function logProfileAction(
  action: string,
  profileId: string,
  profileName?: string,
  details?: Record<string, unknown>
): void {
  addLog({
    level: 'info',
    source: 'user_action',
    message: `Profile action: ${action} - ${profileName || profileId}`,
    url: window.location.href,
    user_action: 'profile_action',
    profile_id: profileId,
    details: {
      action,
      profileId,
      profileName,
      timestamp: new Date().toISOString(),
      ...details,
    },
  });
}

/**
 * Log performance metrics
 */
export function logPerformanceMetric(
  metric: string,
  value: number,
  unit: string,
  details?: Record<string, unknown>
): void {
  if (!CONFIG.capturePerformance) return;

  addLog({
    level: 'debug',
    source: 'performance',
    message: `Performance: ${metric} = ${value}${unit}`,
    url: window.location.href,
    duration_ms: unit === 'ms' ? value : undefined,
    details: {
      metric,
      value,
      unit,
      timestamp: new Date().toISOString(),
      ...details,
    },
  });
}

/**
 * Create an error with enhanced context for logging
 */
export function createEnhancedError(
  message: string,
  category: ErrorCategory,
  severity: ErrorSeverity,
  context?: Record<string, unknown>
): Error & { category: ErrorCategory; severity: ErrorSeverity; context?: Record<string, unknown> } {
  const error = new Error(message) as Error & { category: ErrorCategory; severity: ErrorSeverity; context?: Record<string, unknown> };
  error.category = category;
  error.severity = severity;
  error.context = context;
  return error;
}

/**
 * Setup user action tracking (click events)
 */
function setupUserActionTracking(): void {
  if (!CONFIG.captureUserActions) return;

  // Track clicks on interactive elements
  if (CONFIG.trackClicks) {
    document.addEventListener('click', (event) => {
      const target = event.target as HTMLElement;
      if (!target) return;

      // Only track clicks on interactive elements
      const isInteractive = target.matches('button, a, [role="button"], input[type="submit"], input[type="button"], [data-track]');
      if (!isInteractive) return;

      const targetDesc = target.getAttribute('data-track') ||
        target.getAttribute('aria-label') ||
        target.innerText?.substring(0, 50) ||
        target.tagName;

      logUserAction('click', targetDesc, {
        tagName: target.tagName,
        className: target.className,
        id: target.id,
      });
    }, { passive: true });
  }

  // Track navigation
  if (CONFIG.trackNavigation) {
    window.addEventListener('popstate', () => {
      logUserAction('navigation', window.location.pathname, {
        fullUrl: window.location.href,
        type: 'popstate',
      });
    });

    // Track programmatic navigation (React Router)
    const originalPushState = history.pushState.bind(history);
    history.pushState = (...args) => {
      originalPushState(...args);
      logUserAction('navigation', window.location.pathname, {
        fullUrl: window.location.href,
        type: 'pushState',
      });
    };
  }

  // Track form submissions
  if (CONFIG.trackFormSubmits) {
    document.addEventListener('submit', (event) => {
      const form = event.target as HTMLFormElement;
      logUserAction('form_submit', form.id || form.name || 'unnamed_form', {
        action: form.action,
        method: form.method,
      });
    }, { passive: true });
  }

  originalConsole.info('[GUILogger] User action tracking enabled');
}

/**
 * Get current session correlation ID (for external use)
 */
export function getCorrelationId(): string {
  return getSessionCorrelationId();
}

/**
 * Get profile ID from current URL (for external use)
 */
export function getProfileId(): string | undefined {
  return getProfileIdFromUrl();
}

/**
 * Get error resolution hint based on error message
 */
export function getErrorHint(message: string): string {
  const { hint } = categorizeError(message);
  return hint;
}

// ============================================================================
// Observability Functions - Send metrics to backend
// ============================================================================

/**
 * Send session event to observability endpoint
 */
export async function sendSessionEvent(
  eventType: 'start' | 'page_view' | 'action' | 'error' | 'end',
  data?: {
    pageUrl?: string;
    action?: string;
    isError?: boolean;
    profileStarted?: boolean;
    profileStopped?: boolean;
  }
): Promise<void> {
  try {
    await api.post('/observability/sessions', {
      session_id: getSessionCorrelationId(),
      event_type: eventType,
      page_url: data?.pageUrl,
      action: data?.action,
      user_agent: navigator.userAgent,
      is_error: data?.isError || false,
      profile_started: data?.profileStarted || false,
      profile_stopped: data?.profileStopped || false,
    });
  } catch {
    // Don't log errors for observability failures
  }
}

/**
 * Send performance metric to observability endpoint
 */
export async function sendPerformanceMetric(
  metricType: string,
  metricName: string,
  value: number,
  unit: string,
  details?: Record<string, unknown>
): Promise<void> {
  try {
    await api.post('/observability/metrics', {
      metric_type: metricType,
      metric_name: metricName,
      value,
      unit,
      source: 'gui',
      correlation_id: getSessionCorrelationId(),
      page_url: window.location.href,
      details,
    });
  } catch {
    // Don't log errors for observability failures
  }
}

/**
 * Send feature usage to observability endpoint
 */
export async function sendFeatureUsage(
  featureName: string,
  featureCategory: string,
  action: 'used' | 'success' | 'failure',
  options?: {
    profileId?: string;
    durationMs?: number;
    details?: Record<string, unknown>;
  }
): Promise<void> {
  try {
    await api.post('/observability/features', {
      feature_name: featureName,
      feature_category: featureCategory,
      action,
      profile_id: options?.profileId,
      session_id: getSessionCorrelationId(),
      duration_ms: options?.durationMs,
      details: options?.details,
    });
  } catch {
    // Don't log errors for observability failures
  }
}

/**
 * Track page load performance
 */
export function trackPageLoad(): void {
  if (typeof window === 'undefined' || !window.performance) return;

  // Wait for page to be fully loaded
  if (document.readyState === 'complete') {
    recordPageLoadMetrics();
  } else {
    window.addEventListener('load', recordPageLoadMetrics);
  }
}

function recordPageLoadMetrics(): void {
  try {
    const timing = performance.timing;
    const navigationStart = timing.navigationStart;

    // Calculate key metrics
    const metrics = {
      dns: timing.domainLookupEnd - timing.domainLookupStart,
      tcp: timing.connectEnd - timing.connectStart,
      ttfb: timing.responseStart - navigationStart,
      domContentLoaded: timing.domContentLoadedEventEnd - navigationStart,
      pageLoad: timing.loadEventEnd - navigationStart,
      domInteractive: timing.domInteractive - navigationStart,
    };

    // Send each metric
    Object.entries(metrics).forEach(([name, value]) => {
      if (value > 0) {
        sendPerformanceMetric('page_load', name, value, 'ms', {
          page: window.location.pathname,
        });
      }
    });

    // Also record memory if available
    const memInfo = getMemoryInfo();
    if (memInfo) {
      sendPerformanceMetric('memory', 'heap_used_on_load', memInfo.used, 'bytes', {
        page: window.location.pathname,
        usagePercent: memInfo.usagePercent,
      });
    }
  } catch {
    // Ignore errors in metrics collection
  }
}

/**
 * Track component render time
 */
export function trackRenderTime(
  componentName: string,
  renderTimeMs: number
): void {
  if (renderTimeMs > CONFIG.slowRenderThresholdMs) {
    sendPerformanceMetric('render_time', componentName, renderTimeMs, 'ms', {
      page: window.location.pathname,
      isSlow: true,
    });
  }
}

/**
 * Initialize observability tracking
 */
function initObservability(): void {
  // Send session start event
  sendSessionEvent('start');

  // Track page loads
  trackPageLoad();

  // Track page visibility changes for session end
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') {
      sendSessionEvent('end');
    } else if (document.visibilityState === 'visible') {
      sendSessionEvent('start');
    }
  });

  // Send session end on page unload
  window.addEventListener('beforeunload', () => {
    sendSessionEvent('end');
  });

  originalConsole.info('[GUILogger] Observability tracking enabled');
}

// Export for use in React
export default {
  init: initGUILogger,
  stop: stopGUILogger,
  log: guiLog,
  flush: flushGUILogs,
  getMemoryStatus,
  forceMemoryCheck,
  // Error tracking
  logUserAction,
  logAPIRequest,
  logAPIResponse,
  logComponentError,
  logProfileAction,
  logPerformanceMetric,
  getCorrelationId,
  getProfileId,
  generateRequestId,
  getErrorHint,
  createEnhancedError,
  // Observability
  sendSessionEvent,
  sendPerformanceMetric,
  sendFeatureUsage,
  trackPageLoad,
  trackRenderTime,
  // Constants
  ERROR_CATEGORIES,
  ERROR_SEVERITY,
  USER_ACTIONS,
};
