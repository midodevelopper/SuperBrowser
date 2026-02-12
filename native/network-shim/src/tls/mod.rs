//! TLS fingerprinting module
//!
//! Provides TLS/JA3 fingerprint customization for browser profiles.

pub mod ja3;
pub mod cert;

use std::sync::Arc;
use anyhow::Result;
use rustls::crypto::CryptoProvider;
use rustls::crypto::ring as ring_provider;
use rustls::{ClientConfig, SupportedCipherSuite};
use serde::{Deserialize, Serialize};

/// TLS profile configuration
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct TlsConfig {
    /// Profile ID
    pub profile_id: uuid::Uuid,
    /// JA3 fingerprint configuration
    pub ja3_config: Ja3Config,
}

/// JA3 fingerprint configuration
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Ja3Config {
    /// TLS version (e.g., "1.2", "1.3")
    pub tls_version: String,
    /// Cipher suites to advertise
    pub cipher_suites: Vec<String>,
    /// TLS extensions to include
    pub extensions: Vec<String>,
    /// Elliptic curves to advertise
    pub elliptic_curves: Vec<String>,
    /// EC point formats
    pub ec_point_formats: Vec<String>,
}

impl Default for Ja3Config {
    fn default() -> Self {
        Self {
            tls_version: "1.3".to_string(),
            cipher_suites: vec![
                "TLS_AES_128_GCM_SHA256".to_string(),
                "TLS_AES_256_GCM_SHA384".to_string(),
                "TLS_CHACHA20_POLY1305_SHA256".to_string(),
            ],
            extensions: vec![
                "server_name".to_string(),
                "supported_versions".to_string(),
                "key_share".to_string(),
                "signature_algorithms".to_string(),
            ],
            elliptic_curves: vec![
                "x25519".to_string(),
                "secp256r1".to_string(),
                "secp384r1".to_string(),
            ],
            ec_point_formats: vec!["uncompressed".to_string()],
        }
    }
}

impl TlsConfig {
    /// Create a new TLS config from JA3 configuration
    pub fn new(profile_id: uuid::Uuid, ja3_config: Ja3Config) -> Self {
        Self {
            profile_id,
            ja3_config,
        }
    }

    /// Build a rustls ClientConfig with the custom fingerprint
    pub fn build_client_config(&self) -> Result<Arc<ClientConfig>> {
        // Get the default ring crypto provider
        let default_provider = ring_provider::default_provider();

        // Filter and reorder cipher suites based on ja3_config
        let ordered_cipher_suites = self.order_cipher_suites(&default_provider.cipher_suites);

        // Create custom crypto provider with reordered cipher suites
        let custom_provider = CryptoProvider {
            cipher_suites: ordered_cipher_suites,
            ..default_provider
        };

        let root_store = rustls::RootCertStore::from_iter(
            webpki_roots::TLS_SERVER_ROOTS.iter().cloned()
        );

        // Build config with custom provider
        let config = ClientConfig::builder_with_provider(Arc::new(custom_provider))
            .with_safe_default_protocol_versions()?
            .with_root_certificates(root_store)
            .with_no_client_auth();

        Ok(Arc::new(config))
    }

    /// Order cipher suites based on ja3_config preferences
    fn order_cipher_suites(&self, available: &[SupportedCipherSuite]) -> Vec<SupportedCipherSuite> {
        let mut ordered = Vec::new();

        // First, add suites in the order specified in ja3_config
        for name in &self.ja3_config.cipher_suites {
            if let Some(suite) = self.find_cipher_suite_by_name(name, available) {
                if !ordered.iter().any(|s: &SupportedCipherSuite|
                    s.suite().as_str() == suite.suite().as_str()
                ) {
                    ordered.push(suite);
                }
            }
        }

        // If no suites matched, use defaults
        if ordered.is_empty() {
            return available.to_vec();
        }

        ordered
    }

    /// Find a cipher suite by its common name
    fn find_cipher_suite_by_name(&self, name: &str, available: &[SupportedCipherSuite]) -> Option<SupportedCipherSuite> {
        // Map common names to rustls suite names
        let rustls_name = match name {
            "TLS_AES_128_GCM_SHA256" => "TLS13_AES_128_GCM_SHA256",
            "TLS_AES_256_GCM_SHA384" => "TLS13_AES_256_GCM_SHA384",
            "TLS_CHACHA20_POLY1305_SHA256" => "TLS13_CHACHA20_POLY1305_SHA256",
            "TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256" => "TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256",
            "TLS_ECDHE_ECDSA_WITH_AES_256_GCM_SHA384" => "TLS_ECDHE_ECDSA_WITH_AES_256_GCM_SHA384",
            "TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256" => "TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256",
            "TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384" => "TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384",
            "TLS_ECDHE_ECDSA_WITH_CHACHA20_POLY1305_SHA256" => "TLS_ECDHE_ECDSA_WITH_CHACHA20_POLY1305_SHA256",
            "TLS_ECDHE_RSA_WITH_CHACHA20_POLY1305_SHA256" => "TLS_ECDHE_RSA_WITH_CHACHA20_POLY1305_SHA256",
            other => other,
        };

        available.iter()
            .find(|s| s.suite().as_str().unwrap_or("") == rustls_name)
            .copied()
    }

    /// Calculate the expected JA3 hash for this configuration
    pub fn calculate_ja3_hash(&self) -> String {
        ja3::calculate_ja3_hash(&self.ja3_config)
    }
}

/// Chrome-like TLS profile (TLS 1.3)
pub fn chrome_profile() -> Ja3Config {
    Ja3Config {
        tls_version: "1.3".to_string(),
        cipher_suites: vec![
            "TLS_AES_128_GCM_SHA256".to_string(),
            "TLS_AES_256_GCM_SHA384".to_string(),
            "TLS_CHACHA20_POLY1305_SHA256".to_string(),
            "TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256".to_string(),
            "TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256".to_string(),
        ],
        extensions: vec![
            "server_name".to_string(),
            "extended_master_secret".to_string(),
            "renegotiation_info".to_string(),
            "supported_groups".to_string(),
            "ec_point_formats".to_string(),
            "session_ticket".to_string(),
            "application_layer_protocol_negotiation".to_string(),
            "status_request".to_string(),
            "signature_algorithms".to_string(),
            "signed_certificate_timestamp".to_string(),
            "key_share".to_string(),
            "psk_key_exchange_modes".to_string(),
            "supported_versions".to_string(),
        ],
        elliptic_curves: vec![
            "x25519".to_string(),
            "secp256r1".to_string(),
            "secp384r1".to_string(),
        ],
        ec_point_formats: vec!["uncompressed".to_string()],
    }
}

/// Firefox-like TLS profile
pub fn firefox_profile() -> Ja3Config {
    Ja3Config {
        tls_version: "1.3".to_string(),
        cipher_suites: vec![
            "TLS_AES_128_GCM_SHA256".to_string(),
            "TLS_CHACHA20_POLY1305_SHA256".to_string(),
            "TLS_AES_256_GCM_SHA384".to_string(),
            "TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256".to_string(),
            "TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256".to_string(),
        ],
        extensions: vec![
            "server_name".to_string(),
            "extended_master_secret".to_string(),
            "renegotiation_info".to_string(),
            "supported_groups".to_string(),
            "ec_point_formats".to_string(),
            "session_ticket".to_string(),
            "application_layer_protocol_negotiation".to_string(),
            "status_request".to_string(),
            "delegated_credentials".to_string(),
            "key_share".to_string(),
            "supported_versions".to_string(),
            "signature_algorithms".to_string(),
            "psk_key_exchange_modes".to_string(),
            "record_size_limit".to_string(),
        ],
        elliptic_curves: vec![
            "x25519".to_string(),
            "secp256r1".to_string(),
            "secp384r1".to_string(),
            "secp521r1".to_string(),
        ],
        ec_point_formats: vec!["uncompressed".to_string()],
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_default_ja3_config() {
        let config = Ja3Config::default();
        assert_eq!(config.tls_version, "1.3");
        assert!(!config.cipher_suites.is_empty());
    }

    #[test]
    fn test_chrome_profile() {
        let profile = chrome_profile();
        assert!(profile.cipher_suites.contains(&"TLS_AES_128_GCM_SHA256".to_string()));
    }

    #[test]
    fn test_firefox_profile() {
        let profile = firefox_profile();
        assert!(profile.cipher_suites.contains(&"TLS_CHACHA20_POLY1305_SHA256".to_string()));
    }

    #[test]
    fn test_build_client_config() {
        let config = TlsConfig::new(
            uuid::Uuid::new_v4(),
            Ja3Config::default(),
        );
        let result = config.build_client_config();
        assert!(result.is_ok(), "Should build client config successfully");
    }

    #[test]
    fn test_cipher_suite_ordering() {
        // Create config with specific cipher suite order (Firefox-like with CHACHA first)
        let ja3 = Ja3Config {
            cipher_suites: vec![
                "TLS_CHACHA20_POLY1305_SHA256".to_string(),
                "TLS_AES_128_GCM_SHA256".to_string(),
            ],
            ..Default::default()
        };

        let config = TlsConfig::new(uuid::Uuid::new_v4(), ja3);
        let result = config.build_client_config();
        assert!(result.is_ok(), "Should build with custom cipher order");
    }

    #[test]
    fn test_ja3_hash_consistency() {
        let config1 = TlsConfig::new(uuid::Uuid::new_v4(), chrome_profile());
        let config2 = TlsConfig::new(uuid::Uuid::new_v4(), chrome_profile());

        // Same config should produce same hash
        assert_eq!(config1.calculate_ja3_hash(), config2.calculate_ja3_hash());
    }
}
