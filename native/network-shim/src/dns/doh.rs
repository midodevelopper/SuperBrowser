//! DNS over HTTPS (DoH) implementation
//!
//! Provides DNS resolution over encrypted HTTPS connections.

use std::net::IpAddr;
use std::time::Duration;

use anyhow::Result;
use serde::{Deserialize, Serialize};
use tracing::{debug, warn};

/// DoH client for making DNS queries over HTTPS
pub struct DohClient {
    /// DoH server URL
    server_url: String,
    /// HTTP client
    client: reqwest::Client,
}

/// DNS query response
#[derive(Debug, Serialize, Deserialize)]
pub struct DnsResponse {
    #[serde(rename = "Status")]
    pub status: i32,
    #[serde(rename = "TC")]
    pub truncated: bool,
    #[serde(rename = "RD")]
    pub recursion_desired: bool,
    #[serde(rename = "RA")]
    pub recursion_available: bool,
    #[serde(rename = "AD")]
    pub authentic_data: bool,
    #[serde(rename = "CD")]
    pub checking_disabled: bool,
    #[serde(rename = "Question")]
    pub question: Vec<DnsQuestion>,
    #[serde(rename = "Answer")]
    pub answer: Option<Vec<DnsAnswer>>,
}

/// DNS question section
#[derive(Debug, Serialize, Deserialize)]
pub struct DnsQuestion {
    pub name: String,
    #[serde(rename = "type")]
    pub record_type: u16,
}

/// DNS answer section
#[derive(Debug, Serialize, Deserialize)]
pub struct DnsAnswer {
    pub name: String,
    #[serde(rename = "type")]
    pub record_type: u16,
    #[serde(rename = "TTL")]
    pub ttl: u32,
    pub data: String,
}

impl DohClient {
    /// Create a new DoH client
    pub fn new(server_url: &str) -> Result<Self> {
        let client = reqwest::Client::builder()
            .timeout(Duration::from_secs(5))
            .build()?;

        Ok(Self {
            server_url: server_url.to_string(),
            client,
        })
    }

    /// Resolve a hostname using DoH (JSON API)
    pub async fn resolve(&self, name: &str, record_type: &str) -> Result<Vec<String>> {
        let rtype = match record_type {
            "A" => 1,
            "AAAA" => 28,
            "CNAME" => 5,
            "MX" => 15,
            "TXT" => 16,
            "NS" => 2,
            "SOA" => 6,
            "PTR" => 12,
            _ => 1, // Default to A record
        };

        let url = format!(
            "{}?name={}&type={}",
            self.server_url, name, rtype
        );

        debug!(url = %url, "DoH request");

        let response = self.client
            .get(&url)
            .header("Accept", "application/dns-json")
            .send()
            .await?;

        if !response.status().is_success() {
            return Err(anyhow::anyhow!(
                "DoH request failed with status {}",
                response.status()
            ));
        }

        let dns_response: DnsResponse = response.json().await?;

        if dns_response.status != 0 {
            return Err(anyhow::anyhow!(
                "DNS query failed with status {}",
                dns_response.status
            ));
        }

        let results: Vec<String> = dns_response
            .answer
            .unwrap_or_default()
            .into_iter()
            .filter(|a| a.record_type == rtype)
            .map(|a| a.data)
            .collect();

        debug!(name = %name, results = ?results, "DoH response");

        Ok(results)
    }

    /// Resolve a hostname to IP addresses
    pub async fn resolve_ip(&self, name: &str) -> Result<Vec<IpAddr>> {
        // Try A records first
        let mut ips = Vec::new();

        match self.resolve(name, "A").await {
            Ok(addrs) => {
                for addr in addrs {
                    if let Ok(ip) = addr.parse::<IpAddr>() {
                        ips.push(ip);
                    }
                }
            }
            Err(e) => {
                warn!(name = %name, error = %e, "A record lookup failed");
            }
        }

        // Try AAAA records
        match self.resolve(name, "AAAA").await {
            Ok(addrs) => {
                for addr in addrs {
                    if let Ok(ip) = addr.parse::<IpAddr>() {
                        ips.push(ip);
                    }
                }
            }
            Err(e) => {
                warn!(name = %name, error = %e, "AAAA record lookup failed");
            }
        }

        if ips.is_empty() {
            return Err(anyhow::anyhow!("No IP addresses found for {}", name));
        }

        Ok(ips)
    }
}

/// Create a Cloudflare DoH client
pub fn cloudflare_client() -> Result<DohClient> {
    DohClient::new("https://cloudflare-dns.com/dns-query")
}

/// Create a Google DoH client
pub fn google_client() -> Result<DohClient> {
    DohClient::new("https://dns.google/resolve")
}

/// Create a Quad9 DoH client
pub fn quad9_client() -> Result<DohClient> {
    DohClient::new("https://dns.quad9.net:5053/dns-query")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn test_cloudflare_resolve() {
        let client = cloudflare_client().unwrap();
        let result = client.resolve("example.com", "A").await;
        // This test requires network access
        if let Ok(addrs) = result {
            assert!(!addrs.is_empty());
        }
    }
}
