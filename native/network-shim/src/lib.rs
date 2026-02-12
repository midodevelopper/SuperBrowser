//! NativeShim Library
//!
//! Network-level fingerprinting service for Super Browser.
//! Provides per-profile proxy endpoints with TLS/JA3 customization and DNS resolution.

pub mod config;
pub mod control_api;
pub mod proxy;
pub mod tls;
pub mod dns;
pub mod stun;

use std::sync::Arc;
use parking_lot::RwLock;
use uuid::Uuid;
use std::collections::HashMap;

/// Endpoint configuration for a profile
#[derive(Debug, Clone, serde::Serialize, serde::Deserialize)]
pub struct EndpointConfig {
    pub endpoint_id: Uuid,
    pub profile_id: Uuid,
    pub port: u16,
    pub tls_profile_id: Option<Uuid>,
    pub dns_resolver_id: Option<Uuid>,
    pub stun_config: Option<StunConfig>,
}

/// STUN/TURN configuration
#[derive(Debug, Clone, serde::Serialize, serde::Deserialize)]
pub struct StunConfig {
    pub rewrite_enabled: bool,
}

/// Shared application state
pub struct AppState {
    /// Active endpoints by profile ID
    pub endpoints: RwLock<HashMap<Uuid, EndpointConfig>>,
    /// Next available port
    pub next_port: RwLock<u16>,
    /// Base port for allocations
    pub base_port: u16,
    /// Service start time
    pub start_time: std::time::Instant,
}

impl AppState {
    pub fn new(base_port: u16) -> Self {
        Self {
            endpoints: RwLock::new(HashMap::new()),
            next_port: RwLock::new(base_port + 1),
            base_port,
            start_time: std::time::Instant::now(),
        }
    }

    /// Allocate a new port for an endpoint
    pub fn allocate_port(&self) -> u16 {
        let mut next = self.next_port.write();
        let port = *next;
        *next += 1;
        port
    }

    /// Get uptime in seconds
    pub fn uptime_seconds(&self) -> u64 {
        self.start_time.elapsed().as_secs()
    }
}

pub type SharedState = Arc<AppState>;

/// Create shared application state
pub fn create_shared_state(base_port: u16) -> SharedState {
    Arc::new(AppState::new(base_port))
}
