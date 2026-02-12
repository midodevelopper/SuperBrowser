"""
Observability Module

Provides error detection, incident analysis, and system health monitoring.
"""

from .detect_incidents import detect_spikes, DetectionReport, Anomaly

__all__ = ["detect_spikes", "DetectionReport", "Anomaly"]
