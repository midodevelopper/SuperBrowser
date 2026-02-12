"""
Observability API Endpoints

Provides endpoints for monitoring and observability:
- Performance metrics
- Profile lifecycle events
- System health
- API metrics
- Session tracking
- Feature usage
"""

from typing import Any

import structlog
from fastapi import APIRouter, Query, BackgroundTasks
from pydantic import BaseModel

from src.db.observability_repository import (
    PerformanceMetricsRepository,
    ProfileLifecycleRepository,
    SystemHealthRepository,
    APIMetricsRepository,
    UserSessionRepository,
    FeatureUsageRepository,
)

logger = structlog.get_logger(__name__)
router = APIRouter()


# ============================================================================
# Schemas
# ============================================================================


class PerformanceMetricInput(BaseModel):
    """Input for recording a performance metric."""
    metric_type: str
    metric_name: str
    value: float
    unit: str
    source: str = "gui"
    profile_id: str | None = None
    correlation_id: str | None = None
    page_url: str | None = None
    component_name: str | None = None
    details: dict[str, Any] | None = None


class PerformanceMetricsBatch(BaseModel):
    """Batch of performance metrics."""
    metrics: list[PerformanceMetricInput]


class ProfileLifecycleEventInput(BaseModel):
    """Input for recording a profile lifecycle event."""
    profile_id: str
    event_type: str
    event_category: str
    severity: str = "info"
    description: str | None = None
    previous_value: str | None = None
    new_value: str | None = None
    run_id: str | None = None
    browser_pid: int | None = None
    exit_code: int | None = None
    crash_reason: str | None = None
    details: dict[str, Any] | None = None


class SessionEventInput(BaseModel):
    """Input for session events."""
    session_id: str
    event_type: str  # 'start', 'page_view', 'action', 'error', 'end'
    page_url: str | None = None
    action: str | None = None
    user_agent: str | None = None
    is_error: bool = False
    profile_started: bool = False
    profile_stopped: bool = False


class FeatureUsageInput(BaseModel):
    """Input for feature usage tracking."""
    feature_name: str
    feature_category: str
    action: str  # 'used', 'success', 'failure'
    profile_id: str | None = None
    session_id: str | None = None
    duration_ms: int | None = None
    details: dict[str, Any] | None = None


# ============================================================================
# Performance Metrics Endpoints
# ============================================================================


@router.post("/observability/metrics", response_model=dict[str, Any])
async def record_performance_metric(metric: PerformanceMetricInput) -> dict[str, Any]:
    """Record a single performance metric."""
    row_id = await PerformanceMetricsRepository.record(
        metric_type=metric.metric_type,
        metric_name=metric.metric_name,
        value=metric.value,
        unit=metric.unit,
        source=metric.source,
        profile_id=metric.profile_id,
        correlation_id=metric.correlation_id,
        page_url=metric.page_url,
        component_name=metric.component_name,
        details=metric.details,
    )
    return {"id": row_id, "status": "recorded"}


@router.post("/observability/metrics/batch", response_model=dict[str, Any])
async def record_performance_metrics_batch(batch: PerformanceMetricsBatch) -> dict[str, Any]:
    """Record multiple performance metrics."""
    count = 0
    for metric in batch.metrics:
        try:
            await PerformanceMetricsRepository.record(
                metric_type=metric.metric_type,
                metric_name=metric.metric_name,
                value=metric.value,
                unit=metric.unit,
                source=metric.source,
                profile_id=metric.profile_id,
                correlation_id=metric.correlation_id,
                page_url=metric.page_url,
                component_name=metric.component_name,
                details=metric.details,
            )
            count += 1
        except Exception as e:
            logger.error("performance_metric_record_failed", error=str(e))

    return {"recorded": count, "total": len(batch.metrics)}


@router.get("/observability/metrics", response_model=list[dict[str, Any]])
async def get_performance_metrics(
    metric_type: str | None = Query(default=None),
    metric_name: str | None = Query(default=None),
    from_ts: int | None = Query(default=None),
    to_ts: int | None = Query(default=None),
    profile_id: str | None = Query(default=None),
    limit: int = Query(default=100, le=1000),
) -> list[dict[str, Any]]:
    """Get performance metrics."""
    return await PerformanceMetricsRepository.get_metrics(
        metric_type=metric_type,
        metric_name=metric_name,
        from_ts=from_ts,
        to_ts=to_ts,
        profile_id=profile_id,
        limit=limit,
    )


@router.get("/observability/metrics/aggregated", response_model=dict[str, Any])
async def get_aggregated_metrics(
    metric_type: str = Query(...),
    metric_name: str = Query(...),
    hours: int = Query(default=24, le=168),
) -> dict[str, Any]:
    """Get aggregated performance metrics."""
    from src.db.observability_repository import current_timestamp_ms
    to_ts = current_timestamp_ms()
    from_ts = to_ts - (hours * 60 * 60 * 1000)

    return await PerformanceMetricsRepository.get_aggregated(
        metric_type=metric_type,
        metric_name=metric_name,
        from_ts=from_ts,
        to_ts=to_ts,
    )


# ============================================================================
# Profile Lifecycle Endpoints
# ============================================================================


@router.post("/observability/lifecycle", response_model=dict[str, Any])
async def record_lifecycle_event(event: ProfileLifecycleEventInput) -> dict[str, Any]:
    """Record a profile lifecycle event."""
    row_id = await ProfileLifecycleRepository.record_event(
        profile_id=event.profile_id,
        event_type=event.event_type,
        event_category=event.event_category,
        severity=event.severity,
        description=event.description,
        previous_value=event.previous_value,
        new_value=event.new_value,
        run_id=event.run_id,
        browser_pid=event.browser_pid,
        exit_code=event.exit_code,
        crash_reason=event.crash_reason,
        details=event.details,
    )
    return {"id": row_id, "status": "recorded"}


@router.get("/observability/lifecycle", response_model=list[dict[str, Any]])
async def get_lifecycle_events(
    profile_id: str | None = Query(default=None),
    event_type: str | None = Query(default=None),
    event_category: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    from_ts: int | None = Query(default=None),
    to_ts: int | None = Query(default=None),
    limit: int = Query(default=100, le=1000),
) -> list[dict[str, Any]]:
    """Get profile lifecycle events."""
    return await ProfileLifecycleRepository.get_events(
        profile_id=profile_id,
        event_type=event_type,
        event_category=event_category,
        severity=severity,
        from_ts=from_ts,
        to_ts=to_ts,
        limit=limit,
    )


@router.get("/observability/lifecycle/crashes", response_model=dict[str, Any])
async def get_crash_summary(
    days: int = Query(default=7, le=30),
) -> dict[str, Any]:
    """Get crash summary for the last N days."""
    return await ProfileLifecycleRepository.get_crash_summary(days=days)


# ============================================================================
# System Health Endpoints
# ============================================================================


@router.post("/observability/health/snapshot", response_model=dict[str, Any])
async def record_health_snapshot(background_tasks: BackgroundTasks) -> dict[str, Any]:
    """Record current system health metrics."""
    try:
        row_id = await SystemHealthRepository.record_health_snapshot()
        return {"id": row_id, "status": "recorded"}
    except Exception as e:
        logger.error("health_snapshot_failed", error=str(e))
        return {"status": "failed", "error": str(e)}


@router.get("/observability/health", response_model=dict[str, Any] | None)
async def get_current_health() -> dict[str, Any] | None:
    """Get current system health."""
    return await SystemHealthRepository.get_latest()


@router.get("/observability/health/history", response_model=list[dict[str, Any]])
async def get_health_history(
    hours: int = Query(default=24, le=168),
    interval_minutes: int = Query(default=5, le=60),
) -> list[dict[str, Any]]:
    """Get system health history."""
    return await SystemHealthRepository.get_history(
        hours=hours,
        interval_minutes=interval_minutes,
    )


# ============================================================================
# API Metrics Endpoints
# ============================================================================


@router.get("/observability/api-metrics", response_model=list[dict[str, Any]])
async def get_api_metrics(
    hours: int = Query(default=24, le=168),
    endpoint: str | None = Query(default=None),
) -> list[dict[str, Any]]:
    """Get hourly API metrics."""
    return await APIMetricsRepository.get_hourly_metrics(
        hours=hours,
        endpoint=endpoint,
    )


@router.get("/observability/api-metrics/summary", response_model=list[dict[str, Any]])
async def get_api_metrics_summary(
    hours: int = Query(default=24, le=168),
) -> list[dict[str, Any]]:
    """Get API metrics summary by endpoint."""
    return await APIMetricsRepository.get_endpoint_summary(hours=hours)


# ============================================================================
# Session Tracking Endpoints
# ============================================================================


@router.post("/observability/sessions", response_model=dict[str, Any])
async def record_session_event(event: SessionEventInput) -> dict[str, Any]:
    """Record a session event."""
    if event.event_type == "start":
        await UserSessionRepository.start_session(
            session_id=event.session_id,
            user_agent=event.user_agent,
        )
    elif event.event_type == "end":
        await UserSessionRepository.end_session(event.session_id)
    else:
        await UserSessionRepository.update_session(
            session_id=event.session_id,
            page_url=event.page_url,
            action=event.action,
            is_error=event.is_error,
            profile_started=event.profile_started,
            profile_stopped=event.profile_stopped,
        )

    return {"status": "recorded"}


@router.get("/observability/sessions/active", response_model=list[dict[str, Any]])
async def get_active_sessions() -> list[dict[str, Any]]:
    """Get all active sessions."""
    return await UserSessionRepository.get_active_sessions()


@router.get("/observability/sessions/stats", response_model=dict[str, Any])
async def get_session_stats(
    days: int = Query(default=7, le=30),
) -> dict[str, Any]:
    """Get session statistics."""
    return await UserSessionRepository.get_session_stats(days=days)


# ============================================================================
# Feature Usage Endpoints
# ============================================================================


@router.post("/observability/features", response_model=dict[str, Any])
async def record_feature_usage(usage: FeatureUsageInput) -> dict[str, Any]:
    """Record feature usage."""
    row_id = await FeatureUsageRepository.record_usage(
        feature_name=usage.feature_name,
        feature_category=usage.feature_category,
        action=usage.action,
        profile_id=usage.profile_id,
        session_id=usage.session_id,
        duration_ms=usage.duration_ms,
        details=usage.details,
    )
    return {"id": row_id, "status": "recorded"}


@router.get("/observability/features/stats", response_model=list[dict[str, Any]])
async def get_feature_stats(
    days: int = Query(default=7, le=30),
    category: str | None = Query(default=None),
) -> list[dict[str, Any]]:
    """Get feature usage statistics."""
    return await FeatureUsageRepository.get_usage_stats(
        days=days,
        feature_category=category,
    )


@router.get("/observability/features/popular", response_model=list[dict[str, Any]])
async def get_popular_features(
    limit: int = Query(default=10, le=50),
) -> list[dict[str, Any]]:
    """Get most popular features."""
    return await FeatureUsageRepository.get_popular_features(limit=limit)


# ============================================================================
# Dashboard Summary Endpoint
# ============================================================================


@router.get("/observability/dashboard", response_model=dict[str, Any])
async def get_dashboard_summary() -> dict[str, Any]:
    """Get a comprehensive dashboard summary."""
    from src.db.observability_repository import current_timestamp_ms

    health = await SystemHealthRepository.get_latest()
    session_stats = await UserSessionRepository.get_session_stats(days=1)
    crash_summary = await ProfileLifecycleRepository.get_crash_summary(days=7)
    api_summary = await APIMetricsRepository.get_endpoint_summary(hours=24)
    popular_features = await FeatureUsageRepository.get_popular_features(limit=5)

    # Calculate overall health score
    health_score = 100
    if health:
        if health.get("memory_percent", 0) > 90:
            health_score -= 30
        elif health.get("memory_percent", 0) > 80:
            health_score -= 15
        if health.get("cpu_percent", 0) > 90:
            health_score -= 20
        elif health.get("cpu_percent", 0) > 70:
            health_score -= 10
        if health.get("error_count_last_hour", 0) > 10:
            health_score -= 20
        elif health.get("error_count_last_hour", 0) > 5:
            health_score -= 10

    return {
        "health_score": max(0, health_score),
        "system_health": health,
        "session_stats_today": session_stats,
        "crash_summary_7d": crash_summary,
        "api_summary_24h": {
            "total_requests": sum(e.get("total_requests", 0) for e in api_summary),
            "total_errors": sum(e.get("total_errors", 0) for e in api_summary),
            "avg_success_rate": (
                sum(e.get("success_rate", 100) for e in api_summary) / len(api_summary)
                if api_summary else 100
            ),
            "slowest_endpoints": sorted(
                api_summary, key=lambda x: x.get("avg_latency", 0), reverse=True
            )[:5],
        },
        "popular_features": popular_features,
        "timestamp": current_timestamp_ms(),
    }
