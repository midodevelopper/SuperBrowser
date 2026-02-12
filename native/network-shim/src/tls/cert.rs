//! TLS Certificate Generation
//!
//! Provides dynamic certificate generation for TLS interception.
//! Creates certificates signed by a local CA for MITM proxying.

use std::sync::Arc;

use anyhow::Result;
use parking_lot::RwLock;
use rustls::pki_types::{CertificateDer, PrivateKeyDer, PrivatePkcs8KeyDer};
use rustls::server::ServerConfig;
use std::collections::HashMap;

/// Root CA for signing intercepted certificates
pub struct CertificateAuthority {
    /// CA certificate
    ca_cert: rcgen::Certificate,
    /// CA key pair
    ca_key: rcgen::KeyPair,
    /// Cache of generated server certificates
    cert_cache: RwLock<HashMap<String, Arc<CertificateBundle>>>,
}

/// A certificate bundle with cert and private key
pub struct CertificateBundle {
    /// The certificate chain (leaf + CA)
    pub cert_chain: Vec<CertificateDer<'static>>,
    /// The private key
    pub private_key: PrivateKeyDer<'static>,
}

impl CertificateAuthority {
    /// Create a new CA with auto-generated key pair
    pub fn new() -> Result<Self> {
        let key_pair = rcgen::KeyPair::generate()?;

        let mut params = rcgen::CertificateParams::default();
        params.is_ca = rcgen::IsCa::Ca(rcgen::BasicConstraints::Unconstrained);
        params.distinguished_name = rcgen::DistinguishedName::new();
        params.distinguished_name.push(
            rcgen::DnType::CommonName,
            "Super Browser Root CA",
        );
        params.distinguished_name.push(
            rcgen::DnType::OrganizationName,
            "Super Browser",
        );

        // CA valid for 10 years
        params.not_before = rcgen::date_time_ymd(2024, 1, 1);
        params.not_after = rcgen::date_time_ymd(2034, 1, 1);

        // Key usages for CA
        params.key_usages = vec![
            rcgen::KeyUsagePurpose::KeyCertSign,
            rcgen::KeyUsagePurpose::CrlSign,
            rcgen::KeyUsagePurpose::DigitalSignature,
        ];

        let ca_cert = params.self_signed(&key_pair)?;

        Ok(Self {
            ca_cert,
            ca_key: key_pair,
            cert_cache: RwLock::new(HashMap::new()),
        })
    }

    /// Load CA from existing PEM files
    pub fn from_pem(cert_pem: &str, key_pem: &str) -> Result<Self> {
        let key_pair = rcgen::KeyPair::from_pem(key_pem)?;

        let params = rcgen::CertificateParams::from_ca_cert_pem(cert_pem)?;
        let ca_cert = params.self_signed(&key_pair)?;

        Ok(Self {
            ca_cert,
            ca_key: key_pair,
            cert_cache: RwLock::new(HashMap::new()),
        })
    }

    /// Get the CA certificate in PEM format (for browser trust store)
    pub fn ca_cert_pem(&self) -> String {
        self.ca_cert.pem()
    }

    /// Get the CA certificate in DER format
    pub fn ca_cert_der(&self) -> Vec<u8> {
        self.ca_cert.der().to_vec()
    }

    /// Generate a certificate for a specific host
    pub fn generate_cert_for_host(&self, host: &str) -> Result<Arc<CertificateBundle>> {
        // Check cache first
        {
            let cache = self.cert_cache.read();
            if let Some(bundle) = cache.get(host) {
                return Ok(bundle.clone());
            }
        }

        // Generate new certificate
        let key_pair = rcgen::KeyPair::generate()?;

        let mut params = rcgen::CertificateParams::default();
        params.distinguished_name = rcgen::DistinguishedName::new();
        params.distinguished_name.push(rcgen::DnType::CommonName, host);
        params.distinguished_name.push(
            rcgen::DnType::OrganizationName,
            "Super Browser Intercepted",
        );

        // Certificate valid for 1 year
        params.not_before = rcgen::date_time_ymd(2024, 1, 1);
        params.not_after = rcgen::date_time_ymd(2025, 12, 31);

        // Add Subject Alternative Names
        params.subject_alt_names = vec![
            rcgen::SanType::DnsName(host.try_into()?),
        ];

        // Add wildcard if this looks like a domain
        if !host.starts_with("*.") && host.contains('.') && !host.parse::<std::net::IpAddr>().is_ok() {
            if let Ok(wildcard) = format!("*.{}", host).try_into() {
                params.subject_alt_names.push(rcgen::SanType::DnsName(wildcard));
            }
        }

        // Key usages for server cert
        params.key_usages = vec![
            rcgen::KeyUsagePurpose::DigitalSignature,
            rcgen::KeyUsagePurpose::KeyEncipherment,
        ];

        params.extended_key_usages = vec![
            rcgen::ExtendedKeyUsagePurpose::ServerAuth,
        ];

        // Sign with CA
        let cert = params.signed_by(&key_pair, &self.ca_cert, &self.ca_key)?;

        // Create certificate chain: leaf cert + CA cert
        let leaf_der = CertificateDer::from(cert.der().to_vec());
        let ca_der = CertificateDer::from(self.ca_cert.der().to_vec());

        let cert_chain = vec![leaf_der, ca_der];

        // Convert key to DER
        let key_der = PrivateKeyDer::Pkcs8(PrivatePkcs8KeyDer::from(key_pair.serialize_der()));

        let bundle = Arc::new(CertificateBundle {
            cert_chain,
            private_key: key_der,
        });

        // Cache the certificate
        {
            let mut cache = self.cert_cache.write();
            cache.insert(host.to_string(), bundle.clone());
        }

        Ok(bundle)
    }

    /// Build a rustls ServerConfig for a specific host
    pub fn server_config_for_host(&self, host: &str) -> Result<Arc<ServerConfig>> {
        let bundle = self.generate_cert_for_host(host)?;

        let config = ServerConfig::builder()
            .with_no_client_auth()
            .with_single_cert(bundle.cert_chain.clone(), bundle.private_key.clone_key())?;

        Ok(Arc::new(config))
    }

    /// Clear the certificate cache
    pub fn clear_cache(&self) {
        let mut cache = self.cert_cache.write();
        cache.clear();
    }

    /// Get cache statistics
    pub fn cache_stats(&self) -> (usize, Vec<String>) {
        let cache = self.cert_cache.read();
        let count = cache.len();
        let hosts: Vec<String> = cache.keys().cloned().collect();
        (count, hosts)
    }
}

impl Default for CertificateAuthority {
    fn default() -> Self {
        Self::new().expect("Failed to create default CA")
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_ca_creation() {
        let ca = CertificateAuthority::new().unwrap();
        let pem = ca.ca_cert_pem();
        assert!(pem.contains("BEGIN CERTIFICATE"));
    }

    #[test]
    fn test_cert_generation() {
        let ca = CertificateAuthority::new().unwrap();
        let bundle = ca.generate_cert_for_host("example.com").unwrap();
        assert_eq!(bundle.cert_chain.len(), 2); // Leaf + CA
    }

    #[test]
    fn test_cert_caching() {
        let ca = CertificateAuthority::new().unwrap();

        // Generate twice
        let _bundle1 = ca.generate_cert_for_host("example.com").unwrap();
        let _bundle2 = ca.generate_cert_for_host("example.com").unwrap();

        // Should be cached
        let (count, _) = ca.cache_stats();
        assert_eq!(count, 1);
    }

    #[test]
    fn test_server_config() {
        let ca = CertificateAuthority::new().unwrap();
        let config = ca.server_config_for_host("example.com").unwrap();
        // ServerConfig creation succeeded
        assert!(Arc::strong_count(&config) >= 1);
    }
}
