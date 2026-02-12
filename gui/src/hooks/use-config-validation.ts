/**
 * Config Validation Hook
 *
 * Provides real-time validation for profile configuration with debouncing.
 * Validates config against consistency rules and calculates a score.
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import {
  useValidateConfig,
  useConsistencyScore,
  type ValidationResult,
  type ConsistencyScoreResult,
} from '@/lib/api';

interface UseConfigValidationOptions {
  /** Debounce delay in ms (default: 500ms) */
  debounceMs?: number;
  /** Whether to validate automatically on config changes (default: true) */
  autoValidate?: boolean;
  /** Whether to calculate consistency score (default: true) */
  calculateScore?: boolean;
  /** Callback when validation completes */
  onValidationComplete?: (result: ValidationResult) => void;
  /** Callback when score is calculated */
  onScoreComplete?: (result: ConsistencyScoreResult) => void;
}

interface UseConfigValidationReturn {
  /** Current validation result */
  validationResult: ValidationResult | null;
  /** Current consistency score result */
  scoreResult: ConsistencyScoreResult | null;
  /** Whether validation is currently in progress */
  isValidating: boolean;
  /** Whether score calculation is in progress */
  isCalculatingScore: boolean;
  /** Whether the config is valid (no errors) */
  isValid: boolean;
  /** Whether there are any errors */
  hasErrors: boolean;
  /** Whether there are any warnings */
  hasWarnings: boolean;
  /** Number of errors */
  errorCount: number;
  /** Number of warnings */
  warningCount: number;
  /** Manually trigger validation */
  validate: () => Promise<void>;
  /** Reset validation state */
  reset: () => void;
  /** Last validation timestamp */
  lastValidated: number | null;
}

/**
 * Hook for validating profile configuration in real-time.
 *
 * @param config The configuration object to validate
 * @param options Validation options
 * @returns Validation state and methods
 *
 * @example
 * ```tsx
 * const {
 *   isValid,
 *   hasErrors,
 *   validationResult,
 *   scoreResult,
 * } = useConfigValidation(config, { debounceMs: 300 });
 *
 * // Display validation status
 * {hasErrors && <ErrorList errors={validationResult.errors} />}
 * {scoreResult && <ScoreDisplay grade={scoreResult.grade} />}
 * ```
 */
export function useConfigValidation(
  config: Record<string, unknown> | null,
  options: UseConfigValidationOptions = {}
): UseConfigValidationReturn {
  const {
    debounceMs = 500,
    autoValidate = true,
    calculateScore = true,
    onValidationComplete,
    onScoreComplete,
  } = options;

  const [validationResult, setValidationResult] = useState<ValidationResult | null>(null);
  const [scoreResult, setScoreResult] = useState<ConsistencyScoreResult | null>(null);
  const [lastValidated, setLastValidated] = useState<number | null>(null);

  const validateConfig = useValidateConfig();
  const consistencyScore = useConsistencyScore();

  // Track if component is mounted
  const isMounted = useRef(true);
  useEffect(() => {
    isMounted.current = true;
    return () => {
      isMounted.current = false;
    };
  }, []);

  // Validation function
  const validate = useCallback(async () => {
    if (!config || Object.keys(config).length === 0) {
      return;
    }

    try {
      const result = await validateConfig.mutateAsync({ config });

      if (isMounted.current) {
        setValidationResult(result);
        setLastValidated(Date.now());
        onValidationComplete?.(result);
      }

      // Calculate score if enabled
      if (calculateScore) {
        try {
          const score = await consistencyScore.mutateAsync({ config });
          if (isMounted.current) {
            setScoreResult(score);
            onScoreComplete?.(score);
          }
        } catch {
          // Score calculation failed, don't update score state
        }
      }
    } catch {
      // Validation failed, likely API error
      if (isMounted.current) {
        setValidationResult({
          is_valid: false,
          errors: [{ field: 'api', message: 'Validation service unavailable', severity: 'error' }],
          warnings: [],
        });
      }
    }
  }, [config, calculateScore, validateConfig, consistencyScore, onValidationComplete, onScoreComplete]);

  // Auto-validate with debounce
  useEffect(() => {
    if (!autoValidate || !config) return;

    const timer = setTimeout(() => {
      validate();
    }, debounceMs);

    return () => clearTimeout(timer);
  }, [config, autoValidate, debounceMs, validate]);

  // Reset function
  const reset = useCallback(() => {
    setValidationResult(null);
    setScoreResult(null);
    setLastValidated(null);
  }, []);

  // Computed values
  const isValidating = validateConfig.isPending;
  const isCalculatingScore = consistencyScore.isPending;
  const isValid = validationResult?.is_valid ?? true;
  const hasErrors = (validationResult?.errors.length ?? 0) > 0;
  const hasWarnings = (validationResult?.warnings.length ?? 0) > 0;
  const errorCount = validationResult?.errors.length ?? 0;
  const warningCount = validationResult?.warnings.length ?? 0;

  return {
    validationResult,
    scoreResult,
    isValidating,
    isCalculatingScore,
    isValid,
    hasErrors,
    hasWarnings,
    errorCount,
    warningCount,
    validate,
    reset,
    lastValidated,
  };
}

/**
 * Quick validation check - validates config and returns result immediately.
 * Use this for one-off validation checks (e.g., before saving).
 *
 * @param config The configuration to validate
 * @returns Promise resolving to validation result
 */
export function useQuickValidation() {
  const validateConfig = useValidateConfig();

  return useCallback(
    async (config: Record<string, unknown>): Promise<ValidationResult> => {
      try {
        return await validateConfig.mutateAsync({ config });
      } catch {
        return {
          is_valid: false,
          errors: [{ field: 'api', message: 'Validation service unavailable', severity: 'error' }],
          warnings: [],
        };
      }
    },
    [validateConfig]
  );
}

export default useConfigValidation;
