#!/usr/bin/env python3
"""
Error Detection Algorithm for Super Browser Observability System

This module provides real-time error detection with:
- Message normalization (lowercase, UUID/number replacement, truncation)
- MD5-based error deduplication
- Sliding window aggregation
- Severity scoring and alerting
- Anomaly detection via rolling baselines

Usage:
    # As a library
    from tools.detect_errors import detect_errors, ErrorDetector

    # Stream processing
    detector = ErrorDetector(window_seconds=300)
    for entry in log_stream:
        alerts = detector.process(entry)
        for alert in alerts:
            handle_alert(alert)

    # Batch processing from DB
    import sqlite3
    conn = sqlite3.connect('data/superbrowser.sqlite')
    alerts = detect_errors_from_db(conn, since_hours=1)
"""

import hashlib
import math
import re
import sqlite3
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

# =============================================================================
# Constants
# =============================================================================

# Normalization patterns
UUID_PATTERN = re.compile(
    r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',
    re.IGNORECASE
)
NUMBER_PATTERN = re.compile(r'\b\d+\b')
PORT_PATTERN = re.compile(r':\d+')
PATH_NUMBER_PATTERN = re.compile(r'/\d+')

# Error categorization patterns
ERROR_CATEGORIES = {
    "network": [r"network", r"fetch", r"xhr", r"http", r"connection", r"timeout",
                r"econnrefused", r"enotfound", r"cors", r"socket", r"dns",
                r"xmlhttprequest"],
    "validation": [r"invalid", r"required", r"missing", r"format", r"type.*error",
                   r"cannot read", r"undefined", r"null", r"nan"],
    "auth": [r"auth", r"token", r"unauthorized", r"forbidden", r"401", r"403",
             r"permission", r"access denied"],
    "runtime": [r"exception", r"error", r"failed", r"crash", r"uncaught",
                r"unhandled", r"reject"],
    "memory": [r"memory", r"heap", r"allocation", r"oom", r"out of memory", r"leak"],
    "render": [r"render", r"component", r"react", r"dom", r"hydration", r"layout"],
}

# Severity keywords
SEVERITY_KEYWORDS = {
    "critical": [r"crash", r"fatal", r"oom", r"unhandled.*reject", r"uncaught.*error"],
    "high": [r"error", r"failed", r"exception", r"unauthorized", r"500"],
    "medium": [r"warning", r"timeout", r"retry", r"deprecated"],
    "low": [r"info", r"notice", r"debug"],
}

# Severity scores for alerting
SEVERITY_SCORES = {
    "critical": 10,
    "high": 5,
    "medium": 2,
    "low": 1,
    "info": 0.5,
}

# Default thresholds
DEFAULT_ALERT_THRESHOLD = 8.0
DEFAULT_WINDOW_SECONDS = 300  # 5 minutes
DEFAULT_SPIKE_MULTIPLIER = 3.0
DEFAULT_MIN_OCCURRENCES_FOR_SPIKE = 10


# =============================================================================
# Normalization Functions
# =============================================================================

def normalize_message(message: str, max_length: int = 500) -> str:
    """
    Normalize error message for deduplication.

    Algorithm:
    1. Convert to lowercase
    2. Replace UUIDs with <uuid>
    3. Replace numbers with <n>
    4. Truncate to max_length

    Args:
        message: Raw error message
        max_length: Maximum length of normalized message

    Returns:
        Normalized message string
    """
    if not message:
        return ""

    # Step 1: Lowercase
    normalized = message.lower()

    # Step 2: Replace UUIDs
    normalized = UUID_PATTERN.sub('<uuid>', normalized)

    # Step 3: Replace numbers
    normalized = NUMBER_PATTERN.sub('<n>', normalized)
    normalized = PORT_PATTERN.sub(':<n>', normalized)
    normalized = PATH_NUMBER_PATTERN.sub('/<n>', normalized)

    # Step 4: Truncate
    if len(normalized) > max_length:
        normalized = normalized[:max_length]

    return normalized.strip()


def compute_error_hash(normalized_message: str) -> str:
    """
    Compute MD5 hash (first 16 hex characters) of normalized message.

    Args:
        normalized_message: Pre-normalized message string

    Returns:
        16-character hex string
    """
    if not normalized_message:
        return "0" * 16
    md5_hash = hashlib.md5(normalized_message.encode('utf-8'))
    return md5_hash.hexdigest()[:16]


def categorize_error(message: str) -> str:
    """
    Determine error category based on pattern matching.

    Args:
        message: Raw or normalized error message

    Returns:
        Category string (network, validation, auth, runtime, memory, render, unknown)
    """
    message_lower = message.lower() if message else ""

    for category, patterns in ERROR_CATEGORIES.items():
        for pattern in patterns:
            if re.search(pattern, message_lower):
                return category

    return "unknown"


def determine_severity(message: str, level: Optional[str] = None) -> str:
    """
    Determine error severity based on log level and message patterns.

    Args:
        message: Error message
        level: Optional log level (error, warn, info, etc.)

    Returns:
        Severity string (critical, high, medium, low, info)
    """
    # Check log level first
    if level:
        level_lower = level.lower()
        if level_lower in ["critical", "fatal"]:
            return "critical"
        elif level_lower == "error":
            return "high"
        elif level_lower in ["warning", "warn"]:
            return "medium"
        elif level_lower in ["info", "debug"]:
            return "low"

    # Check message patterns
    message_lower = message.lower() if message else ""
    for severity, patterns in SEVERITY_KEYWORDS.items():
        for pattern in patterns:
            if re.search(pattern, message_lower):
                return severity

    return "medium"


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class Alert:
    """Represents an error alert."""
    ts: int  # Unix timestamp in milliseconds
    error_hash: str
    score: float
    occurrences_in_window: int
    distinct_sessions: int
    severity: str
    category: str
    normalized_message: str
    sample_messages: List[str] = field(default_factory=list)
    sample_profiles: List[str] = field(default_factory=list)
    sample_correlation_ids: List[str] = field(default_factory=list)
    is_spike: bool = False
    suggested_action: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ts": self.ts,
            "error_hash": self.error_hash,
            "score": round(self.score, 2),
            "occurrences_in_window": self.occurrences_in_window,
            "distinct_sessions": self.distinct_sessions,
            "severity": self.severity,
            "category": self.category,
            "normalized_message": self.normalized_message[:200],
            "sample_messages": self.sample_messages[:3],
            "sample_profiles": self.sample_profiles[:5],
            "sample_correlation_ids": self.sample_correlation_ids[:5],
            "is_spike": self.is_spike,
            "suggested_action": self.suggested_action,
        }


@dataclass
class WindowEntry:
    """Entry in a sliding window."""
    ts: int
    correlation_id: Optional[str]
    profile_id: Optional[str]
    message: str


@dataclass
class Baseline:
    """Rolling baseline for anomaly detection."""
    total_occurrences: int = 0
    sum_rate: float = 0.0
    sample_count: int = 0
    last_updated: int = 0

    @property
    def average_rate(self) -> float:
        if self.sample_count == 0:
            return 0.0
        return self.sum_rate / self.sample_count


# =============================================================================
# Error Detector Class
# =============================================================================

class ErrorDetector:
    """
    Real-time error detection with sliding windows and anomaly detection.

    The detector maintains:
    - Per-error-hash sliding windows for occurrence counting
    - Rolling baselines for spike detection
    - Alert generation based on severity scoring

    Usage:
        detector = ErrorDetector(window_seconds=300)
        for log_entry in stream:
            alerts = detector.process(log_entry)
    """

    def __init__(
        self,
        window_seconds: int = DEFAULT_WINDOW_SECONDS,
        alert_threshold: float = DEFAULT_ALERT_THRESHOLD,
        spike_multiplier: float = DEFAULT_SPIKE_MULTIPLIER,
        min_occurrences_for_spike: int = DEFAULT_MIN_OCCURRENCES_FOR_SPIKE,
        emit_callback: Optional[Callable[[Alert], None]] = None,
    ):
        """
        Initialize the error detector.

        Args:
            window_seconds: Sliding window duration in seconds
            alert_threshold: Minimum score to trigger an alert
            spike_multiplier: Multiplier for baseline to detect spikes
            min_occurrences_for_spike: Minimum occurrences to consider a spike
            emit_callback: Optional callback for immediate alert emission
        """
        self.window_seconds = window_seconds
        self.window_ms = window_seconds * 1000
        self.alert_threshold = alert_threshold
        self.spike_multiplier = spike_multiplier
        self.min_occurrences_for_spike = min_occurrences_for_spike
        self.emit_callback = emit_callback

        # Per-error-hash sliding windows
        self.windows: Dict[str, deque] = defaultdict(deque)

        # Rolling baselines for spike detection
        self.baselines: Dict[str, Baseline] = defaultdict(Baseline)

        # Alert deduplication (don't alert on same hash within cooldown)
        self.last_alert_ts: Dict[str, int] = {}
        self.alert_cooldown_ms = 60000  # 1 minute

    def process(self, entry: Dict[str, Any]) -> List[Alert]:
        """
        Process a single log entry and return any triggered alerts.

        Args:
            entry: Log entry dict with keys:
                - ts: Unix timestamp in ms (optional, defaults to now)
                - message: Error message (required)
                - level: Log level (optional)
                - correlation_id: Session correlation ID (optional)
                - profile_id: Profile UUID (optional)
                - error_severity: Pre-computed severity (optional)
                - error_category: Pre-computed category (optional)

        Returns:
            List of Alert objects triggered by this entry
        """
        # Extract fields
        ts = entry.get('ts') or int(time.time() * 1000)
        message = entry.get('message') or entry.get('error_message') or ''
        level = entry.get('level')
        correlation_id = entry.get('correlation_id')
        profile_id = entry.get('profile_id')

        if not message:
            return []

        # Normalize and hash
        normalized = normalize_message(message)
        error_hash = compute_error_hash(normalized)

        # Determine category and severity
        category = entry.get('error_category') or categorize_error(message)
        severity = entry.get('error_severity') or determine_severity(message, level)

        # Store hash back in entry for downstream use
        entry['error_hash'] = error_hash
        entry['normalized_message'] = normalized

        # Update sliding window
        window = self.windows[error_hash]
        window.append(WindowEntry(ts, correlation_id, profile_id, message))

        # Expire old entries
        cutoff = ts - self.window_ms
        while window and window[0].ts < cutoff:
            window.popleft()

        # Compute window statistics
        occurrences = len(window)
        distinct_sessions = len({e.correlation_id for e in window if e.correlation_id})
        distinct_profiles = len({e.profile_id for e in window if e.profile_id})

        # Compute score
        base_score = SEVERITY_SCORES.get(severity, 2)
        score = base_score * math.log1p(occurrences)
        score += 2 * distinct_sessions
        score += 1.5 * distinct_profiles

        # Check for spike
        baseline = self.baselines[error_hash]
        is_spike = False
        if occurrences >= self.min_occurrences_for_spike:
            expected = max(baseline.average_rate * self.window_seconds, 1)
            if occurrences > expected * self.spike_multiplier:
                is_spike = True
                score += 5  # Spike bonus

        # Update baseline
        baseline.total_occurrences += 1
        baseline.sum_rate += occurrences / max(1, self.window_seconds)
        baseline.sample_count += 1
        baseline.last_updated = ts

        # Check if we should alert
        alerts = []
        if score >= self.alert_threshold:
            # Check cooldown
            last_alert = self.last_alert_ts.get(error_hash, 0)
            if ts - last_alert >= self.alert_cooldown_ms:
                alert = self._create_alert(
                    ts, error_hash, normalized, score, occurrences,
                    distinct_sessions, severity, category, is_spike, window
                )
                alerts.append(alert)
                self.last_alert_ts[error_hash] = ts

                if self.emit_callback:
                    self.emit_callback(alert)

        return alerts

    def _create_alert(
        self,
        ts: int,
        error_hash: str,
        normalized: str,
        score: float,
        occurrences: int,
        distinct_sessions: int,
        severity: str,
        category: str,
        is_spike: bool,
        window: deque,
    ) -> Alert:
        """Create an alert object with samples and suggested action."""
        # Collect samples
        sample_messages = list({e.message[:200] for e in list(window)[-5:]})
        sample_profiles = list({e.profile_id for e in window if e.profile_id})[:5]
        sample_correlations = list({e.correlation_id for e in window if e.correlation_id})[:5]

        # Determine suggested action
        if category == "network":
            action = "Check backend health and network connectivity"
        elif category == "memory":
            action = "Investigate memory leaks; consider restarting affected profiles"
        elif category == "auth":
            action = "Verify authentication configuration and tokens"
        elif severity == "critical":
            action = "URGENT: Investigate immediately; may indicate system instability"
        elif is_spike:
            action = f"Rate spike detected ({occurrences} in {self.window_seconds}s); investigate root cause"
        else:
            action = "Review error logs and recent changes"

        return Alert(
            ts=ts,
            error_hash=error_hash,
            score=score,
            occurrences_in_window=occurrences,
            distinct_sessions=distinct_sessions,
            severity=severity,
            category=category,
            normalized_message=normalized,
            sample_messages=sample_messages,
            sample_profiles=sample_profiles,
            sample_correlation_ids=sample_correlations,
            is_spike=is_spike,
            suggested_action=action,
        )

    def get_statistics(self) -> Dict[str, Any]:
        """Get current detector statistics."""
        return {
            "active_windows": len(self.windows),
            "total_baselines": len(self.baselines),
            "recent_alerts": len(self.last_alert_ts),
            "top_errors": sorted(
                [(h, len(w)) for h, w in self.windows.items()],
                key=lambda x: x[1],
                reverse=True
            )[:10],
        }


# =============================================================================
# Convenience Functions
# =============================================================================

def detect_errors(
    streamed_entry_iterable: Iterable[Dict[str, Any]],
    window_seconds: int = DEFAULT_WINDOW_SECONDS,
    alert_threshold: float = DEFAULT_ALERT_THRESHOLD,
    emit_alert_fn: Optional[Callable[[Alert], None]] = None,
) -> List[Alert]:
    """
    Process a stream of log entries and return all triggered alerts.

    This is the main entry point for batch processing.

    Args:
        streamed_entry_iterable: Iterable of log entry dicts
        window_seconds: Sliding window duration
        alert_threshold: Minimum score to alert
        emit_alert_fn: Optional callback for real-time alerting

    Returns:
        List of all Alert objects triggered during processing
    """
    detector = ErrorDetector(
        window_seconds=window_seconds,
        alert_threshold=alert_threshold,
        emit_callback=emit_alert_fn,
    )

    all_alerts = []
    for entry in streamed_entry_iterable:
        alerts = detector.process(entry)
        all_alerts.extend(alerts)

    return all_alerts


def detect_errors_from_db(
    conn: sqlite3.Connection,
    since_hours: int = 24,
    window_seconds: int = DEFAULT_WINDOW_SECONDS,
) -> List[Alert]:
    """
    Run detection on recent database logs.

    Args:
        conn: SQLite database connection
        since_hours: How many hours of logs to process
        window_seconds: Sliding window duration

    Returns:
        List of Alert objects
    """
    cutoff_ms = int((time.time() - since_hours * 3600) * 1000)

    cursor = conn.cursor()
    cursor.execute("""
        SELECT ts, level, source, message, stack_trace,
               correlation_id, profile_id, error_category, error_severity
        FROM gui_logs
        WHERE ts > ? AND level IN ('error', 'warn', 'warning')
        ORDER BY ts ASC
    """, (cutoff_ms,))

    columns = [desc[0] for desc in cursor.description]
    entries = [dict(zip(columns, row)) for row in cursor.fetchall()]

    return detect_errors(entries, window_seconds=window_seconds)


# =============================================================================
# Pseudocode Documentation
# =============================================================================

"""
DETECTION ALGORITHM PSEUDOCODE
==============================

Input: Stream of log entries (gui_logs + browser_logs + api_request_logs)
Output: Alerts with error_hash, score, suggested_action

For each entry in stream:
    1. NORMALIZE
       - message = entry.message
       - normalized = lowercase(message)
       - normalized = replace_uuids(normalized, '<uuid>')
       - normalized = replace_numbers(normalized, '<n>')
       - normalized = truncate(normalized, 500)

    2. HASH
       - error_hash = md5(normalized)[0:16]

    3. CATEGORIZE
       - category = match_patterns(message, ERROR_CATEGORIES) or 'unknown'
       - severity = match_patterns(message, SEVERITY_KEYWORDS) or level_to_severity(entry.level)

    4. SLIDING WINDOW
       - window[error_hash].append({ts, correlation_id, profile_id, message})
       - expire entries where ts < now - window_seconds

    5. COMPUTE STATISTICS
       - occurrences = len(window[error_hash])
       - distinct_sessions = count_unique(correlation_ids in window)
       - distinct_profiles = count_unique(profile_ids in window)

    6. SCORE
       - base = SEVERITY_SCORES[severity]
       - score = base * log(1 + occurrences)
       - score += 2 * distinct_sessions
       - score += 1.5 * distinct_profiles

    7. SPIKE DETECTION
       - baseline_rate = rolling_avg(error_hash)
       - if occurrences > baseline_rate * spike_multiplier:
           - is_spike = true
           - score += 5

    8. ALERT
       - if score >= threshold AND not_in_cooldown(error_hash):
           - emit Alert(error_hash, score, samples, suggested_action)
           - update cooldown[error_hash]

    9. UPDATE BASELINE
       - baseline[error_hash].update(occurrences, window_seconds)
"""


# =============================================================================
# CLI Entry Point
# =============================================================================

if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(description="Error Detection Tool")
    parser.add_argument("--db", required=True, help="Path to SQLite database")
    parser.add_argument("--since", type=int, default=24, help="Hours to analyze")
    parser.add_argument("--window", type=int, default=300, help="Window seconds")
    parser.add_argument("--threshold", type=float, default=8.0, help="Alert threshold")
    parser.add_argument("--out", help="Output file for alerts (JSON)")
    args = parser.parse_args()

    conn = sqlite3.connect(args.db)

    print(f"Analyzing logs from last {args.since} hours...")
    print(f"Window: {args.window}s, Threshold: {args.threshold}")

    alerts = detect_errors_from_db(
        conn,
        since_hours=args.since,
        window_seconds=args.window,
    )

    print(f"\nGenerated {len(alerts)} alerts")

    if alerts:
        print("\nTop Alerts:")
        for i, alert in enumerate(sorted(alerts, key=lambda a: a.score, reverse=True)[:10]):
            print(f"  {i+1}. [{alert.severity}] {alert.error_hash}: "
                  f"score={alert.score:.1f}, occurrences={alert.occurrences_in_window}")
            print(f"      {alert.normalized_message[:80]}...")

    if args.out:
        with open(args.out, 'w', encoding='utf-8') as f:
            json.dump([a.to_dict() for a in alerts], f, indent=2)
        print(f"\nAlerts written to: {args.out}")

    conn.close()
