/**
 * Real-Time Config Validation Component
 *
 * Displays validation status for profile configuration including:
 * - Consistency errors (OS/Platform, UA/OS, WebGL mismatches)
 * - Warnings for potentially suspicious configurations
 * - Consistency score with grade (A-F)
 * - Recommendations for improvement
 */

import { useState, useEffect, useCallback } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle,
  RefreshCw,
  ChevronDown,
  ChevronUp,
  Award,
  Info,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible';
import {
  useValidateConfig,
  useConsistencyScore,
  type ValidationResult,
  type ConsistencyScoreResult,
} from '@/lib/api';

interface ConfigValidationProps {
  config: Record<string, unknown>;
  /** Debounce delay in ms before validation triggers (default: 500ms) */
  debounceMs?: number;
  /** Whether to show the consistency score section */
  showScore?: boolean;
  /** Whether to auto-validate on config changes */
  autoValidate?: boolean;
  /** Callback when validation completes */
  onValidationComplete?: (result: ValidationResult) => void;
  /** Callback when score is calculated */
  onScoreComplete?: (result: ConsistencyScoreResult) => void;
  /** Additional CSS classes */
  className?: string;
}

export function ConfigValidation({
  config,
  debounceMs = 500,
  showScore = true,
  autoValidate = true,
  onValidationComplete,
  onScoreComplete,
  className,
}: ConfigValidationProps) {
  const [isOpen, setIsOpen] = useState(true);
  const [lastValidated, setLastValidated] = useState<number | null>(null);

  const validateConfig = useValidateConfig();
  const consistencyScore = useConsistencyScore();

  const [validationResult, setValidationResult] = useState<ValidationResult | null>(null);
  const [scoreResult, setScoreResult] = useState<ConsistencyScoreResult | null>(null);

  // Debounced validation
  const runValidation = useCallback(async () => {
    if (!config || Object.keys(config).length === 0) return;

    try {
      const result = await validateConfig.mutateAsync({ config });
      setValidationResult(result);
      setLastValidated(Date.now());
      onValidationComplete?.(result);

      if (showScore) {
        const score = await consistencyScore.mutateAsync({ config });
        setScoreResult(score);
        onScoreComplete?.(score);
      }
    } catch {
      // Validation failed - likely API error, silently ignore
    }
  }, [config, showScore, validateConfig, consistencyScore, onValidationComplete, onScoreComplete]);

  // Auto-validate on config changes with debounce
  useEffect(() => {
    if (!autoValidate) return;

    const timer = setTimeout(() => {
      runValidation();
    }, debounceMs);

    return () => clearTimeout(timer);
  }, [config, autoValidate, debounceMs, runValidation]);

  const isLoading = validateConfig.isPending || consistencyScore.isPending;
  const hasErrors = validationResult && validationResult.errors.length > 0;
  const hasWarnings = validationResult && validationResult.warnings.length > 0;
  const isValid = validationResult?.is_valid ?? true;

  // Determine overall status
  const getStatusInfo = () => {
    if (isLoading) {
      return {
        icon: <RefreshCw className="h-4 w-4 animate-spin" />,
        text: 'Validating...',
        color: 'text-muted-foreground',
        bgColor: 'bg-muted',
      };
    }
    if (hasErrors) {
      return {
        icon: <AlertCircle className="h-4 w-4" />,
        text: `${validationResult!.errors.length} Error${validationResult!.errors.length > 1 ? 's' : ''}`,
        color: 'text-destructive',
        bgColor: 'bg-destructive/10',
      };
    }
    if (hasWarnings) {
      return {
        icon: <AlertTriangle className="h-4 w-4" />,
        text: `${validationResult!.warnings.length} Warning${validationResult!.warnings.length > 1 ? 's' : ''}`,
        color: 'text-yellow-600 dark:text-yellow-500',
        bgColor: 'bg-yellow-100 dark:bg-yellow-900/20',
      };
    }
    return {
      icon: <CheckCircle className="h-4 w-4" />,
      text: 'Valid',
      color: 'text-green-600 dark:text-green-500',
      bgColor: 'bg-green-100 dark:bg-green-900/20',
    };
  };

  const status = getStatusInfo();

  // Grade badge color
  const getGradeColor = (grade: string) => {
    switch (grade) {
      case 'A':
        return 'bg-green-500 text-white';
      case 'B':
        return 'bg-blue-500 text-white';
      case 'C':
        return 'bg-yellow-500 text-white';
      case 'D':
        return 'bg-orange-500 text-white';
      case 'F':
        return 'bg-red-500 text-white';
      default:
        return 'bg-gray-500 text-white';
    }
  };

  return (
    <div className={cn('rounded-lg border', className)}>
      <Collapsible open={isOpen} onOpenChange={setIsOpen}>
        <CollapsibleTrigger asChild>
          <div
            className={cn(
              'flex items-center justify-between p-3 cursor-pointer transition-colors',
              status.bgColor
            )}
          >
            <div className="flex items-center gap-2">
              <span className={status.color}>{status.icon}</span>
              <span className={cn('font-medium text-sm', status.color)}>
                Config Validation
              </span>
              {!isLoading && validationResult && (
                <Badge variant="outline" className={status.color}>
                  {status.text}
                </Badge>
              )}
              {showScore && scoreResult && (
                <Badge className={cn('ml-2', getGradeColor(scoreResult.grade))}>
                  <Award className="h-3 w-3 mr-1" />
                  Grade: {scoreResult.grade} ({scoreResult.score}%)
                </Badge>
              )}
            </div>
            <div className="flex items-center gap-2">
              {!autoValidate && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={(e) => {
                    e.stopPropagation();
                    runValidation();
                  }}
                  disabled={isLoading}
                >
                  <RefreshCw className={cn('h-4 w-4', isLoading && 'animate-spin')} />
                </Button>
              )}
              {isOpen ? (
                <ChevronUp className="h-4 w-4 text-muted-foreground" />
              ) : (
                <ChevronDown className="h-4 w-4 text-muted-foreground" />
              )}
            </div>
          </div>
        </CollapsibleTrigger>

        <CollapsibleContent>
          <div className="p-4 space-y-4 border-t">
            {/* Validation Errors */}
            {hasErrors && (
              <div className="space-y-2">
                <h4 className="text-sm font-medium text-destructive flex items-center gap-1">
                  <AlertCircle className="h-4 w-4" />
                  Errors
                </h4>
                <ul className="space-y-1">
                  {validationResult!.errors.map((error, idx) => (
                    <li
                      key={idx}
                      className="text-sm text-destructive bg-destructive/5 rounded px-3 py-2"
                    >
                      <span className="font-medium">{error.field}:</span> {error.message}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Validation Warnings */}
            {hasWarnings && (
              <div className="space-y-2">
                <h4 className="text-sm font-medium text-yellow-600 dark:text-yellow-500 flex items-center gap-1">
                  <AlertTriangle className="h-4 w-4" />
                  Warnings
                </h4>
                <ul className="space-y-1">
                  {validationResult!.warnings.map((warning, idx) => (
                    <li
                      key={idx}
                      className="text-sm text-yellow-700 dark:text-yellow-400 bg-yellow-50 dark:bg-yellow-900/10 rounded px-3 py-2"
                    >
                      <span className="font-medium">{warning.field}:</span> {warning.message}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Consistency Score Breakdown */}
            {showScore && scoreResult && (
              <div className="space-y-3">
                <h4 className="text-sm font-medium flex items-center gap-1">
                  <Award className="h-4 w-4" />
                  Consistency Score Breakdown
                </h4>
                <div className="grid grid-cols-5 gap-2">
                  <ScoreItem
                    label="OS/Platform"
                    score={scoreResult.breakdown.os_platform}
                    maxScore={25}
                  />
                  <ScoreItem
                    label="UA/OS"
                    score={scoreResult.breakdown.ua_os}
                    maxScore={25}
                  />
                  <ScoreItem
                    label="WebGL"
                    score={scoreResult.breakdown.webgl}
                    maxScore={15}
                  />
                  <ScoreItem
                    label="Protections"
                    score={scoreResult.breakdown.protections}
                    maxScore={20}
                  />
                  <ScoreItem
                    label="Realistic"
                    score={scoreResult.breakdown.realistic_settings}
                    maxScore={15}
                  />
                </div>

                {/* Recommendations */}
                {scoreResult.recommendations.length > 0 && (
                  <div className="space-y-2 mt-3">
                    <h4 className="text-sm font-medium text-muted-foreground flex items-center gap-1">
                      <Info className="h-4 w-4" />
                      Recommendations
                    </h4>
                    <ul className="space-y-1">
                      {scoreResult.recommendations.map((rec, idx) => (
                        <li
                          key={idx}
                          className="text-sm text-muted-foreground bg-muted/50 rounded px-3 py-2"
                        >
                          {rec}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}

            {/* All Good Message */}
            {isValid && !hasWarnings && !isLoading && (
              <div className="flex items-center gap-2 text-green-600 dark:text-green-500">
                <CheckCircle className="h-5 w-5" />
                <span className="text-sm">Configuration is valid and consistent!</span>
              </div>
            )}

            {/* Last Validated Timestamp */}
            {lastValidated && (
              <p className="text-xs text-muted-foreground text-right">
                Last validated: {new Date(lastValidated).toLocaleTimeString()}
              </p>
            )}
          </div>
        </CollapsibleContent>
      </Collapsible>
    </div>
  );
}

interface ScoreItemProps {
  label: string;
  score: number;
  maxScore: number;
}

function ScoreItem({ label, score, maxScore }: ScoreItemProps) {
  const percentage = (score / maxScore) * 100;
  const getBarColor = () => {
    if (percentage >= 80) return 'bg-green-500';
    if (percentage >= 60) return 'bg-blue-500';
    if (percentage >= 40) return 'bg-yellow-500';
    if (percentage >= 20) return 'bg-orange-500';
    return 'bg-red-500';
  };

  return (
    <div className="text-center">
      <div className="text-xs text-muted-foreground mb-1">{label}</div>
      <div className="h-2 bg-muted rounded-full overflow-hidden">
        <div
          className={cn('h-full transition-all duration-300', getBarColor())}
          style={{ width: `${percentage}%` }}
        />
      </div>
      <div className="text-xs font-medium mt-1">
        {score}/{maxScore}
      </div>
    </div>
  );
}

export default ConfigValidation;
