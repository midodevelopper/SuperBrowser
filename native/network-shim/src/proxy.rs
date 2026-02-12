//! Per-profile proxy implementation
//!
//! Provides HTTP/HTTPS proxy functionality for browser profiles.
//! Each profile gets a dedicated proxy port with custom TLS and DNS settings.
//! Supports TLS interception for fingerprint customization.

use std::net::SocketAddr;
use std::sync::Arc;

use anyhow::Result;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};
use tokio_rustls::{TlsAcceptor, TlsConnector};
use tracing::{debug, error, info, warn};
use uuid::Uuid;

use crate::tls::{TlsConfig, cert::CertificateAuthority};
use crate::dns::DnsResolver;

/// Proxy endpoint for a single profile
pub struct ProxyEndpoint {
    /// Profile ID
    profile_id: Uuid,
    /// Listening port
    port: u16,
    /// TLS configuration (if any)
    tls_config: Option<Arc<TlsConfig>>,
    /// DNS resolver (if any)
    dns_resolver: Option<Arc<DnsResolver>>,
    /// Certificate authority for TLS interception
    certificate_authority: Option<Arc<CertificateAuthority>>,
    /// Shutdown signal
    shutdown: tokio::sync::watch::Receiver<bool>,
}

impl ProxyEndpoint {
    /// Create a new proxy endpoint
    pub fn new(
        profile_id: Uuid,
        port: u16,
        tls_config: Option<Arc<TlsConfig>>,
        dns_resolver: Option<Arc<DnsResolver>>,
        certificate_authority: Option<Arc<CertificateAuthority>>,
        shutdown: tokio::sync::watch::Receiver<bool>,
    ) -> Self {
        Self {
            profile_id,
            port,
            tls_config,
            dns_resolver,
            certificate_authority,
            shutdown,
        }
    }

    /// Start the proxy listener
    pub async fn start(mut self) -> Result<()> {
        let addr = SocketAddr::from(([127, 0, 0, 1], self.port));
        let listener = TcpListener::bind(addr).await?;

        info!(
            profile_id = %self.profile_id,
            port = self.port,
            "Proxy endpoint started"
        );

        loop {
            tokio::select! {
                result = listener.accept() => {
                    match result {
                        Ok((stream, peer_addr)) => {
                            debug!(
                                profile_id = %self.profile_id,
                                peer = %peer_addr,
                                "New connection"
                            );

                            let tls_config = self.tls_config.clone();
                            let dns_resolver = self.dns_resolver.clone();
                            let certificate_authority = self.certificate_authority.clone();
                            let profile_id = self.profile_id;

                            tokio::spawn(async move {
                                if let Err(e) = handle_connection(
                                    stream,
                                    profile_id,
                                    tls_config,
                                    dns_resolver,
                                    certificate_authority,
                                ).await {
                                    warn!(
                                        profile_id = %profile_id,
                                        error = %e,
                                        "Connection handling error"
                                    );
                                }
                            });
                        }
                        Err(e) => {
                            error!(
                                profile_id = %self.profile_id,
                                error = %e,
                                "Accept error"
                            );
                        }
                    }
                }
                _ = self.shutdown.changed() => {
                    if *self.shutdown.borrow() {
                        info!(
                            profile_id = %self.profile_id,
                            "Proxy endpoint shutting down"
                        );
                        break;
                    }
                }
            }
        }

        Ok(())
    }
}

/// Handle a single proxy connection
async fn handle_connection(
    client: TcpStream,
    profile_id: Uuid,
    tls_config: Option<Arc<TlsConfig>>,
    dns_resolver: Option<Arc<DnsResolver>>,
    certificate_authority: Option<Arc<CertificateAuthority>>,
) -> Result<()> {
    // Read the initial request to determine connection type
    let mut buf = [0u8; 8192];
    let n = client.peek(&mut buf).await?;

    if n == 0 {
        return Ok(());
    }

    // Parse the request to get target host
    let request = String::from_utf8_lossy(&buf[..n]);

    if request.starts_with("CONNECT ") {
        // HTTPS tunnel request
        handle_connect_request(client, &request, profile_id, tls_config, dns_resolver, certificate_authority).await
    } else {
        // HTTP request
        handle_http_request(client, &request, profile_id, dns_resolver).await
    }
}

/// Handle CONNECT request (HTTPS tunnel)
async fn handle_connect_request(
    mut client: TcpStream,
    request: &str,
    profile_id: Uuid,
    tls_config: Option<Arc<TlsConfig>>,
    dns_resolver: Option<Arc<DnsResolver>>,
    certificate_authority: Option<Arc<CertificateAuthority>>,
) -> Result<()> {
    // Parse CONNECT request: "CONNECT host:port HTTP/1.1"
    let parts: Vec<&str> = request.lines().next().unwrap_or("").split_whitespace().collect();

    if parts.len() < 2 {
        return Err(anyhow::anyhow!("Invalid CONNECT request"));
    }

    let target = parts[1];
    let (host, port) = parse_host_port(target)?;

    debug!(
        profile_id = %profile_id,
        target = %target,
        "CONNECT request"
    );

    // Consume the CONNECT request from the stream
    let mut buf = vec![0u8; 8192];
    let _ = client.read(&mut buf).await?;

    // Send 200 Connection Established
    client.write_all(b"HTTP/1.1 200 Connection Established\r\n\r\n").await?;

    // Resolve DNS if resolver is configured
    let resolved_addr = if let Some(resolver) = &dns_resolver {
        resolver.resolve(&host).await?
    } else {
        // Use system DNS
        tokio::net::lookup_host(format!("{}:{}", host, port))
            .await?
            .next()
            .ok_or_else(|| anyhow::anyhow!("DNS resolution failed"))?
    };

    // Check if TLS interception is enabled
    if let (Some(ca), Some(tls_cfg)) = (&certificate_authority, &tls_config) {
        // Perform TLS interception
        handle_tls_intercept(client, &host, resolved_addr, profile_id, ca.clone(), tls_cfg.clone()).await
    } else {
        // Simple tunnel without TLS interception
        handle_tunnel(client, resolved_addr).await
    }
}

/// Handle simple TCP tunnel (no TLS interception)
async fn handle_tunnel(client: TcpStream, resolved_addr: SocketAddr) -> Result<()> {
    // Connect to target
    let server = TcpStream::connect(resolved_addr).await?;

    // Bidirectional copy
    let (mut client_read, mut client_write) = client.into_split();
    let (mut server_read, mut server_write) = server.into_split();

    let client_to_server = tokio::io::copy(&mut client_read, &mut server_write);
    let server_to_client = tokio::io::copy(&mut server_read, &mut client_write);

    tokio::select! {
        result = client_to_server => {
            if let Err(e) = result {
                debug!("Client to server copy ended: {}", e);
            }
        }
        result = server_to_client => {
            if let Err(e) = result {
                debug!("Server to client copy ended: {}", e);
            }
        }
    }

    Ok(())
}

/// Handle TLS interception (MITM)
async fn handle_tls_intercept(
    client: TcpStream,
    host: &str,
    resolved_addr: SocketAddr,
    profile_id: Uuid,
    ca: Arc<CertificateAuthority>,
    tls_config: Arc<TlsConfig>,
) -> Result<()> {
    debug!(
        profile_id = %profile_id,
        host = %host,
        "Performing TLS interception"
    );

    // Generate certificate for this host
    let server_config = ca.server_config_for_host(host)?;

    // Accept TLS connection from browser client using generated certificate
    let acceptor = TlsAcceptor::from(server_config);
    let client_tls = acceptor.accept(client).await?;

    debug!(
        profile_id = %profile_id,
        host = %host,
        "TLS accepted from client"
    );

    // Connect to actual server via TCP
    let server = TcpStream::connect(resolved_addr).await?;

    // Create TLS connection to server using custom fingerprint
    let client_config = tls_config.build_client_config()?;
    let connector = TlsConnector::from(client_config);
    let server_name = rustls::pki_types::ServerName::try_from(host.to_string())?;
    let server_tls = connector.connect(server_name, server).await?;

    debug!(
        profile_id = %profile_id,
        host = %host,
        "TLS connected to server"
    );

    // Bidirectional copy between TLS streams
    let (mut client_read, mut client_write) = tokio::io::split(client_tls);
    let (mut server_read, mut server_write) = tokio::io::split(server_tls);

    let client_to_server = tokio::io::copy(&mut client_read, &mut server_write);
    let server_to_client = tokio::io::copy(&mut server_read, &mut client_write);

    tokio::select! {
        result = client_to_server => {
            if let Err(e) = result {
                debug!("TLS client to server copy ended: {}", e);
            }
        }
        result = server_to_client => {
            if let Err(e) = result {
                debug!("TLS server to client copy ended: {}", e);
            }
        }
    }

    Ok(())
}

/// Handle HTTP request
async fn handle_http_request(
    mut client: TcpStream,
    request: &str,
    profile_id: Uuid,
    dns_resolver: Option<Arc<DnsResolver>>,
) -> Result<()> {
    // Parse HTTP request to get host
    let host = request.lines()
        .find(|line| line.to_lowercase().starts_with("host:"))
        .and_then(|line| line.split(':').nth(1))
        .map(|h| h.trim())
        .ok_or_else(|| anyhow::anyhow!("No Host header"))?;

    debug!(
        profile_id = %profile_id,
        host = %host,
        "HTTP request"
    );

    // Parse host:port
    let (host, port) = if host.contains(':') {
        let parts: Vec<&str> = host.split(':').collect();
        (parts[0].to_string(), parts[1].parse().unwrap_or(80))
    } else {
        (host.to_string(), 80)
    };

    // Resolve DNS if resolver is configured
    let resolved_addr = if let Some(resolver) = &dns_resolver {
        resolver.resolve(&host).await?
    } else {
        tokio::net::lookup_host(format!("{}:{}", host, port))
            .await?
            .next()
            .ok_or_else(|| anyhow::anyhow!("DNS resolution failed"))?
    };

    // Connect to target
    let mut server = TcpStream::connect(resolved_addr).await?;

    // Read full request from client
    let mut request_buf = vec![0u8; 65536];
    let n = client.read(&mut request_buf).await?;

    // Send to server
    server.write_all(&request_buf[..n]).await?;

    // Bidirectional copy for response
    let (mut client_read, mut client_write) = client.into_split();
    let (mut server_read, mut server_write) = server.into_split();

    let client_to_server = tokio::io::copy(&mut client_read, &mut server_write);
    let server_to_client = tokio::io::copy(&mut server_read, &mut client_write);

    tokio::select! {
        _ = client_to_server => {}
        _ = server_to_client => {}
    }

    Ok(())
}

/// Parse host:port string
fn parse_host_port(target: &str) -> Result<(String, u16)> {
    let parts: Vec<&str> = target.split(':').collect();

    if parts.len() == 2 {
        Ok((parts[0].to_string(), parts[1].parse()?))
    } else {
        Ok((target.to_string(), 443))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_parse_host_port() {
        let (host, port) = parse_host_port("example.com:443").unwrap();
        assert_eq!(host, "example.com");
        assert_eq!(port, 443);

        let (host, port) = parse_host_port("example.com").unwrap();
        assert_eq!(host, "example.com");
        assert_eq!(port, 443);
    }
}
