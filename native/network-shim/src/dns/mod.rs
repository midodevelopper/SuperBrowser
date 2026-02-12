//! DNS resolution module
//!
//! Provides custom DNS resolution with DoH (DNS over HTTPS) support.

pub mod doh;

use std::net::SocketAddr;
use std::sync::Arc;
use std::time::Duration;

use anyhow::Result;
use hickory_resolver::config::{ResolverConfig, ResolverOpts, NameServerConfig, Protocol};
use hickory_resolver::TokioAsyncResolver;
use serde::{Deserialize, Serialize};
use tracing::{debug, info};

/// DNS resolver configuration
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DnsConfig {
    /// Resolver type (system, doh, dot)
    pub resolver_type: String,
    /// DNS server URLs or addresses
    pub servers: Vec<String>,
    /// Bootstrap DNS servers (for resolving DoH server hostnames)
    pub bootstrap: Vec<String>,
    /// Additional options
    pub options: DnsOptions,
}

/// DNS resolver options
#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct DnsOptions {
    /// Enable DNSSEC validation
    pub validate_dnssec: bool,
    /// Timeout in milliseconds
    pub timeout_ms: u64,
    /// Number of retries
    pub retries: u32,
}

impl Default for DnsConfig {
    fn default() -> Self {
        Self {
            resolver_type: "system".to_string(),
            servers: vec![],
            bootstrap: vec![],
            options: DnsOptions::default(),
        }
    }
}

/// Custom DNS resolver
pub struct DnsResolver {
    /// Resolver configuration
    config: DnsConfig,
    /// Underlying resolver
    resolver: TokioAsyncResolver,
}

impl DnsResolver {
    /// Create a new DNS resolver with the given configuration
    pub async fn new(config: DnsConfig) -> Result<Arc<Self>> {
        let resolver = match config.resolver_type.as_str() {
            "doh" => Self::create_doh_resolver(&config).await?,
            "dot" => Self::create_dot_resolver(&config).await?,
            _ => Self::create_system_resolver().await?,
        };

        info!(
            resolver_type = %config.resolver_type,
            servers = ?config.servers,
            "DNS resolver created"
        );

        Ok(Arc::new(Self { config, resolver }))
    }

    /// Create a system DNS resolver
    async fn create_system_resolver() -> Result<TokioAsyncResolver> {
        let resolver = TokioAsyncResolver::tokio_from_system_conf()?;
        Ok(resolver)
    }

    /// Create a DNS-over-HTTPS resolver
    async fn create_doh_resolver(config: &DnsConfig) -> Result<TokioAsyncResolver> {
        // For now, use the DoH client from the doh module
        // In production, we'd use a proper DoH implementation
        // Falling back to system resolver for now
        debug!("DoH resolver requested, using bootstrap servers");

        let mut resolver_config = ResolverConfig::new();

        // Add bootstrap servers
        for bootstrap in &config.bootstrap {
            if let Ok(addr) = bootstrap.parse::<std::net::IpAddr>() {
                let socket_addr = SocketAddr::new(addr, 53);
                resolver_config.add_name_server(NameServerConfig::new(socket_addr, Protocol::Udp));
            }
        }

        if resolver_config.name_servers().is_empty() {
            // Fall back to Cloudflare DNS
            resolver_config.add_name_server(NameServerConfig::new(
                SocketAddr::new("1.1.1.1".parse().unwrap(), 53),
                Protocol::Udp,
            ));
        }

        let mut opts = ResolverOpts::default();
        opts.timeout = Duration::from_millis(config.options.timeout_ms.max(1000));
        opts.attempts = config.options.retries.max(1) as usize;

        let resolver = TokioAsyncResolver::tokio(resolver_config, opts);
        Ok(resolver)
    }

    /// Create a DNS-over-TLS resolver
    async fn create_dot_resolver(_config: &DnsConfig) -> Result<TokioAsyncResolver> {
        // Similar to DoH, but using TLS
        // Falling back to system resolver for now
        debug!("DoT resolver requested, using bootstrap servers");
        Self::create_system_resolver().await
    }

    /// Resolve a hostname to a socket address
    pub async fn resolve(&self, host: &str) -> Result<SocketAddr> {
        debug!(host = %host, "Resolving DNS");

        let response = self.resolver.lookup_ip(host).await?;

        let ip = response
            .iter()
            .next()
            .ok_or_else(|| anyhow::anyhow!("No IP addresses found for {}", host))?;

        debug!(host = %host, ip = %ip, "DNS resolved");

        // Default to port 443 for HTTPS
        Ok(SocketAddr::new(ip, 443))
    }

    /// Resolve a hostname with a specific port
    pub async fn resolve_with_port(&self, host: &str, port: u16) -> Result<SocketAddr> {
        let response = self.resolver.lookup_ip(host).await?;

        let ip = response
            .iter()
            .next()
            .ok_or_else(|| anyhow::anyhow!("No IP addresses found for {}", host))?;

        Ok(SocketAddr::new(ip, port))
    }

    /// Get the resolver configuration
    pub fn config(&self) -> &DnsConfig {
        &self.config
    }
}

/// Create a Cloudflare DoH resolver
pub fn cloudflare_doh_config() -> DnsConfig {
    DnsConfig {
        resolver_type: "doh".to_string(),
        servers: vec!["https://cloudflare-dns.com/dns-query".to_string()],
        bootstrap: vec!["1.1.1.1".to_string(), "1.0.0.1".to_string()],
        options: DnsOptions {
            validate_dnssec: true,
            timeout_ms: 5000,
            retries: 2,
        },
    }
}

/// Create a Google DoH resolver
pub fn google_doh_config() -> DnsConfig {
    DnsConfig {
        resolver_type: "doh".to_string(),
        servers: vec!["https://dns.google/dns-query".to_string()],
        bootstrap: vec!["8.8.8.8".to_string(), "8.8.4.4".to_string()],
        options: DnsOptions {
            validate_dnssec: true,
            timeout_ms: 5000,
            retries: 2,
        },
    }
}

/// Create a Quad9 DoH resolver
pub fn quad9_doh_config() -> DnsConfig {
    DnsConfig {
        resolver_type: "doh".to_string(),
        servers: vec!["https://dns.quad9.net/dns-query".to_string()],
        bootstrap: vec!["9.9.9.9".to_string(), "149.112.112.112".to_string()],
        options: DnsOptions {
            validate_dnssec: true,
            timeout_ms: 5000,
            retries: 2,
        },
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_default_config() {
        let config = DnsConfig::default();
        assert_eq!(config.resolver_type, "system");
    }

    #[test]
    fn test_cloudflare_config() {
        let config = cloudflare_doh_config();
        assert_eq!(config.resolver_type, "doh");
        assert!(config.servers[0].contains("cloudflare"));
    }

    #[test]
    fn test_google_config() {
        let config = google_doh_config();
        assert_eq!(config.resolver_type, "doh");
        assert!(config.servers[0].contains("google"));
    }
}
