//! Control API for NativeShim
//!
//! Provides HTTP endpoints on port 10000 for:
//! - Health checks
//! - Endpoint allocation/release
//! - TLS profile testing
//! - DNS resolver testing

use axum::{
    extract::{Path, State},
    http::StatusCode,
    routing::{get, post},
    Json, Router,
};
use serde::{Deserialize, Serialize};
use uuid::Uuid;

use crate::{EndpointConfig, SharedState, StunConfig};

/// Create the control API router
pub fn create_router(state: SharedState) -> Router {
    Router::new()
        .route("/health", get(health_check))
        .route("/status", get(get_status))
        .route("/endpoints", get(list_endpoints).post(allocate_endpoint))
        .route("/endpoints/:profile_id", get(get_endpoint).delete(release_endpoint))
        .route("/test/tls", post(test_tls))
        .route("/test/dns", post(test_dns))
        .with_state(state)
}

// ============================================================================
// Health Check
// ============================================================================

#[derive(Serialize)]
struct HealthResponse {
    status: String,
    version: String,
}

async fn health_check() -> Json<HealthResponse> {
    Json(HealthResponse {
        status: "healthy".to_string(),
        version: env!("CARGO_PKG_VERSION").to_string(),
    })
}

// ============================================================================
// Status
// ============================================================================

#[derive(Serialize)]
struct StatusResponse {
    running: bool,
    version: String,
    uptime_seconds: u64,
    active_endpoints: usize,
}

async fn get_status(State(state): State<SharedState>) -> Json<StatusResponse> {
    let endpoints = state.endpoints.read();
    Json(StatusResponse {
        running: true,
        version: env!("CARGO_PKG_VERSION").to_string(),
        uptime_seconds: state.uptime_seconds(),
        active_endpoints: endpoints.len(),
    })
}

// ============================================================================
// Endpoints
// ============================================================================

#[derive(Serialize)]
struct EndpointListResponse {
    endpoints: Vec<EndpointResponse>,
    total: usize,
}

#[derive(Serialize)]
struct EndpointResponse {
    endpoint_id: Uuid,
    profile_id: Uuid,
    port: u16,
    status: String,
    tls_profile_id: Option<Uuid>,
    dns_resolver_id: Option<Uuid>,
}

impl From<&EndpointConfig> for EndpointResponse {
    fn from(config: &EndpointConfig) -> Self {
        Self {
            endpoint_id: config.endpoint_id,
            profile_id: config.profile_id,
            port: config.port,
            status: "active".to_string(),
            tls_profile_id: config.tls_profile_id,
            dns_resolver_id: config.dns_resolver_id,
        }
    }
}

async fn list_endpoints(State(state): State<SharedState>) -> Json<EndpointListResponse> {
    let endpoints = state.endpoints.read();
    let items: Vec<EndpointResponse> = endpoints.values().map(|e| e.into()).collect();
    let total = items.len();
    Json(EndpointListResponse {
        endpoints: items,
        total,
    })
}

#[derive(Deserialize)]
struct AllocateEndpointRequest {
    profile_id: Uuid,
    tls_profile_id: Option<Uuid>,
    dns_resolver_id: Option<Uuid>,
    stun_config: Option<StunConfig>,
}

#[derive(Serialize)]
struct AllocateEndpointResponse {
    endpoint_id: Uuid,
    profile_id: Uuid,
    port: u16,
    status: String,
    tls_profile: Option<serde_json::Value>,
    dns_resolver: Option<serde_json::Value>,
}

async fn allocate_endpoint(
    State(state): State<SharedState>,
    Json(request): Json<AllocateEndpointRequest>,
) -> Result<Json<AllocateEndpointResponse>, (StatusCode, Json<ErrorResponse>)> {
    // Check if profile already has an endpoint
    {
        let endpoints = state.endpoints.read();
        if endpoints.contains_key(&request.profile_id) {
            return Err((
                StatusCode::CONFLICT,
                Json(ErrorResponse {
                    code: "ENDPOINT_EXISTS".to_string(),
                    message: format!("Profile {} already has an active endpoint", request.profile_id),
                }),
            ));
        }
    }

    // Allocate new endpoint
    let port = state.allocate_port();
    let endpoint_id = Uuid::new_v4();

    let config = EndpointConfig {
        endpoint_id,
        profile_id: request.profile_id,
        port,
        tls_profile_id: request.tls_profile_id,
        dns_resolver_id: request.dns_resolver_id,
        stun_config: request.stun_config,
    };

    // Store endpoint
    {
        let mut endpoints = state.endpoints.write();
        endpoints.insert(request.profile_id, config);
    }

    // TODO: Start proxy listener on allocated port

    tracing::info!(
        profile_id = %request.profile_id,
        endpoint_id = %endpoint_id,
        port = port,
        "Endpoint allocated"
    );

    Ok(Json(AllocateEndpointResponse {
        endpoint_id,
        profile_id: request.profile_id,
        port,
        status: "active".to_string(),
        tls_profile: None, // Would include TLS profile details
        dns_resolver: None, // Would include DNS resolver details
    }))
}

async fn get_endpoint(
    State(state): State<SharedState>,
    Path(profile_id): Path<Uuid>,
) -> Result<Json<EndpointResponse>, (StatusCode, Json<ErrorResponse>)> {
    let endpoints = state.endpoints.read();

    match endpoints.get(&profile_id) {
        Some(config) => Ok(Json(config.into())),
        None => Err((
            StatusCode::NOT_FOUND,
            Json(ErrorResponse {
                code: "ENDPOINT_NOT_FOUND".to_string(),
                message: format!("No active endpoint for profile {}", profile_id),
            }),
        )),
    }
}

async fn release_endpoint(
    State(state): State<SharedState>,
    Path(profile_id): Path<Uuid>,
) -> Result<StatusCode, (StatusCode, Json<ErrorResponse>)> {
    let mut endpoints = state.endpoints.write();

    match endpoints.remove(&profile_id) {
        Some(config) => {
            // TODO: Stop proxy listener on released port
            tracing::info!(
                profile_id = %profile_id,
                endpoint_id = %config.endpoint_id,
                port = config.port,
                "Endpoint released"
            );
            Ok(StatusCode::NO_CONTENT)
        }
        None => Err((
            StatusCode::NOT_FOUND,
            Json(ErrorResponse {
                code: "ENDPOINT_NOT_FOUND".to_string(),
                message: format!("No active endpoint for profile {}", profile_id),
            }),
        )),
    }
}

// ============================================================================
// TLS Testing
// ============================================================================

#[derive(Deserialize)]
struct TlsTestRequest {
    tls_profile_id: Uuid,
    test_host: Option<String>,
}

#[derive(Serialize)]
struct TlsTestResponse {
    profile_id: Uuid,
    test_host: String,
    observed_ja3: Option<String>,
    expected_ja3: Option<String>,
    #[serde(rename = "match")]
    is_match: bool,
    details: Option<serde_json::Value>,
    error: Option<String>,
}

async fn test_tls(
    Json(request): Json<TlsTestRequest>,
) -> Json<TlsTestResponse> {
    let test_host = request.test_host.unwrap_or_else(|| "ja3er.com".to_string());

    // TODO: Implement actual TLS testing
    // This would:
    // 1. Load TLS profile configuration
    // 2. Perform TLS handshake with custom parameters
    // 3. Compare observed JA3 with expected

    Json(TlsTestResponse {
        profile_id: request.tls_profile_id,
        test_host,
        observed_ja3: None,
        expected_ja3: None,
        is_match: false,
        details: None,
        error: Some("TLS testing not yet implemented".to_string()),
    })
}

// ============================================================================
// DNS Testing
// ============================================================================

#[derive(Deserialize)]
struct DnsTestRequest {
    dns_resolver_id: Uuid,
    domain: Option<String>,
    record_type: Option<String>,
}

#[derive(Serialize)]
struct DnsTestResponse {
    resolver_id: Uuid,
    domain: String,
    record_type: String,
    resolved: bool,
    results: Option<Vec<String>>,
    response_time_ms: Option<u64>,
    error: Option<String>,
}

async fn test_dns(
    Json(request): Json<DnsTestRequest>,
) -> Json<DnsTestResponse> {
    let domain = request.domain.unwrap_or_else(|| "example.com".to_string());
    let record_type = request.record_type.unwrap_or_else(|| "A".to_string());

    // TODO: Implement actual DNS testing
    // This would:
    // 1. Load DNS resolver configuration
    // 2. Perform DNS resolution using configured DoH/DoT server
    // 3. Return results

    Json(DnsTestResponse {
        resolver_id: request.dns_resolver_id,
        domain,
        record_type,
        resolved: false,
        results: None,
        response_time_ms: None,
        error: Some("DNS testing not yet implemented".to_string()),
    })
}

// ============================================================================
// Error Response
// ============================================================================

#[derive(Serialize)]
struct ErrorResponse {
    code: String,
    message: String,
}
