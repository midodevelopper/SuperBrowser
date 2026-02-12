//! Configuration management for NativeShim

use std::env;

/// NativeShim configuration
#[derive(Debug, Clone)]
pub struct Config {
    /// Port for the control API (default: 10000)
    pub control_port: u16,
    /// Base port for profile proxy endpoints (default: 10001)
    pub proxy_base_port: u16,
    /// Maximum number of concurrent endpoints
    pub max_endpoints: usize,
    /// Log level
    pub log_level: String,
}

impl Config {
    /// Load configuration from environment variables
    pub fn from_env() -> Self {
        Self {
            control_port: env::var("NATIVESHIM_CONTROL_PORT")
                .ok()
                .and_then(|v| v.parse().ok())
                .unwrap_or(10000),
            proxy_base_port: env::var("NATIVESHIM_PROXY_BASE_PORT")
                .ok()
                .and_then(|v| v.parse().ok())
                .unwrap_or(10001),
            max_endpoints: env::var("NATIVESHIM_MAX_ENDPOINTS")
                .ok()
                .and_then(|v| v.parse().ok())
                .unwrap_or(100),
            log_level: env::var("NATIVESHIM_LOG_LEVEL")
                .unwrap_or_else(|_| "info".to_string()),
        }
    }
}

impl Default for Config {
    fn default() -> Self {
        Self {
            control_port: 10000,
            proxy_base_port: 10001,
            max_endpoints: 100,
            log_level: "info".to_string(),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_default_config() {
        let config = Config::default();
        assert_eq!(config.control_port, 10000);
        assert_eq!(config.proxy_base_port, 10001);
        assert_eq!(config.max_endpoints, 100);
    }
}
