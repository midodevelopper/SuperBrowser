//! JA3 fingerprint calculation and manipulation
//!
//! JA3 is a method for creating SSL/TLS client fingerprints.
//! Format: SSLVersion,Ciphers,Extensions,EllipticCurves,EllipticCurvePointFormats

use md5::{Md5, Digest};
use super::Ja3Config;

/// Cipher suite name to IANA code mapping
fn cipher_to_code(cipher: &str) -> Option<u16> {
    match cipher {
        // TLS 1.3 cipher suites
        "TLS_AES_128_GCM_SHA256" => Some(0x1301),
        "TLS_AES_256_GCM_SHA384" => Some(0x1302),
        "TLS_CHACHA20_POLY1305_SHA256" => Some(0x1303),
        "TLS_AES_128_CCM_SHA256" => Some(0x1304),
        "TLS_AES_128_CCM_8_SHA256" => Some(0x1305),

        // TLS 1.2 ECDHE cipher suites
        "TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256" => Some(0xc02b),
        "TLS_ECDHE_ECDSA_WITH_AES_256_GCM_SHA384" => Some(0xc02c),
        "TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256" => Some(0xc02f),
        "TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384" => Some(0xc030),
        "TLS_ECDHE_ECDSA_WITH_CHACHA20_POLY1305_SHA256" => Some(0xcca9),
        "TLS_ECDHE_RSA_WITH_CHACHA20_POLY1305_SHA256" => Some(0xcca8),

        // TLS 1.2 RSA cipher suites
        "TLS_RSA_WITH_AES_128_GCM_SHA256" => Some(0x009c),
        "TLS_RSA_WITH_AES_256_GCM_SHA384" => Some(0x009d),
        "TLS_RSA_WITH_AES_128_CBC_SHA" => Some(0x002f),
        "TLS_RSA_WITH_AES_256_CBC_SHA" => Some(0x0035),

        _ => None,
    }
}

/// TLS extension name to code mapping
fn extension_to_code(ext: &str) -> Option<u16> {
    match ext {
        "server_name" => Some(0),
        "max_fragment_length" => Some(1),
        "client_certificate_url" => Some(2),
        "trusted_ca_keys" => Some(3),
        "truncated_hmac" => Some(4),
        "status_request" => Some(5),
        "user_mapping" => Some(6),
        "client_authz" => Some(7),
        "server_authz" => Some(8),
        "cert_type" => Some(9),
        "supported_groups" | "elliptic_curves" => Some(10),
        "ec_point_formats" => Some(11),
        "srp" => Some(12),
        "signature_algorithms" => Some(13),
        "use_srtp" => Some(14),
        "heartbeat" => Some(15),
        "application_layer_protocol_negotiation" | "alpn" => Some(16),
        "status_request_v2" => Some(17),
        "signed_certificate_timestamp" => Some(18),
        "client_certificate_type" => Some(19),
        "server_certificate_type" => Some(20),
        "padding" => Some(21),
        "encrypt_then_mac" => Some(22),
        "extended_master_secret" => Some(23),
        "token_binding" => Some(24),
        "cached_info" => Some(25),
        "compress_certificate" => Some(27),
        "record_size_limit" => Some(28),
        "pwd_protect" => Some(29),
        "pwd_clear" => Some(30),
        "password_salt" => Some(31),
        "ticket_pinning" => Some(32),
        "tls_cert_with_extern_psk" => Some(33),
        "delegated_credentials" => Some(34),
        "session_ticket" => Some(35),
        "pre_shared_key" => Some(41),
        "early_data" => Some(42),
        "supported_versions" => Some(43),
        "cookie" => Some(44),
        "psk_key_exchange_modes" => Some(45),
        "certificate_authorities" => Some(47),
        "oid_filters" => Some(48),
        "post_handshake_auth" => Some(49),
        "signature_algorithms_cert" => Some(50),
        "key_share" => Some(51),
        "renegotiation_info" => Some(65281),
        _ => None,
    }
}

/// Elliptic curve name to code mapping
fn curve_to_code(curve: &str) -> Option<u16> {
    match curve {
        "sect163k1" => Some(1),
        "sect163r1" => Some(2),
        "sect163r2" => Some(3),
        "sect193r1" => Some(4),
        "sect193r2" => Some(5),
        "sect233k1" => Some(6),
        "sect233r1" => Some(7),
        "sect239k1" => Some(8),
        "sect283k1" => Some(9),
        "sect283r1" => Some(10),
        "sect409k1" => Some(11),
        "sect409r1" => Some(12),
        "sect571k1" => Some(13),
        "sect571r1" => Some(14),
        "secp160k1" => Some(15),
        "secp160r1" => Some(16),
        "secp160r2" => Some(17),
        "secp192k1" => Some(18),
        "secp192r1" => Some(19),
        "secp224k1" => Some(20),
        "secp224r1" => Some(21),
        "secp256k1" => Some(22),
        "secp256r1" | "prime256v1" | "P-256" => Some(23),
        "secp384r1" | "P-384" => Some(24),
        "secp521r1" | "P-521" => Some(25),
        "brainpoolP256r1" => Some(26),
        "brainpoolP384r1" => Some(27),
        "brainpoolP512r1" => Some(28),
        "x25519" => Some(29),
        "x448" => Some(30),
        "ffdhe2048" => Some(256),
        "ffdhe3072" => Some(257),
        "ffdhe4096" => Some(258),
        "ffdhe6144" => Some(259),
        "ffdhe8192" => Some(260),
        _ => None,
    }
}

/// EC point format name to code mapping
fn ec_point_format_to_code(format: &str) -> Option<u8> {
    match format {
        "uncompressed" => Some(0),
        "ansiX962_compressed_prime" => Some(1),
        "ansiX962_compressed_char2" => Some(2),
        _ => None,
    }
}

/// TLS version string to code mapping
fn version_to_code(version: &str) -> u16 {
    match version {
        "1.0" | "TLS 1.0" => 0x0301,
        "1.1" | "TLS 1.1" => 0x0302,
        "1.2" | "TLS 1.2" => 0x0303,
        "1.3" | "TLS 1.3" => 0x0304,
        _ => 0x0303, // Default to TLS 1.2
    }
}

/// Calculate the JA3 fingerprint string
pub fn calculate_ja3_string(config: &Ja3Config) -> String {
    // TLS Version
    let version = version_to_code(&config.tls_version);

    // Cipher suites
    let ciphers: Vec<String> = config.cipher_suites
        .iter()
        .filter_map(|c| cipher_to_code(c).map(|code| code.to_string()))
        .collect();
    let ciphers_str = ciphers.join("-");

    // Extensions
    let extensions: Vec<String> = config.extensions
        .iter()
        .filter_map(|e| extension_to_code(e).map(|code| code.to_string()))
        .collect();
    let extensions_str = extensions.join("-");

    // Elliptic curves
    let curves: Vec<String> = config.elliptic_curves
        .iter()
        .filter_map(|c| curve_to_code(c).map(|code| code.to_string()))
        .collect();
    let curves_str = curves.join("-");

    // EC point formats
    let formats: Vec<String> = config.ec_point_formats
        .iter()
        .filter_map(|f| ec_point_format_to_code(f).map(|code| code.to_string()))
        .collect();
    let formats_str = formats.join("-");

    format!(
        "{},{},{},{},{}",
        version, ciphers_str, extensions_str, curves_str, formats_str
    )
}

/// Calculate the JA3 hash (MD5 of the JA3 string)
pub fn calculate_ja3_hash(config: &Ja3Config) -> String {
    let ja3_string = calculate_ja3_string(config);
    let mut hasher = Md5::new();
    hasher.update(ja3_string.as_bytes());
    let result = hasher.finalize();
    format!("{:x}", result)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_cipher_to_code() {
        assert_eq!(cipher_to_code("TLS_AES_128_GCM_SHA256"), Some(0x1301));
        assert_eq!(cipher_to_code("TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256"), Some(0xc02f));
        assert_eq!(cipher_to_code("unknown"), None);
    }

    #[test]
    fn test_extension_to_code() {
        assert_eq!(extension_to_code("server_name"), Some(0));
        assert_eq!(extension_to_code("supported_versions"), Some(43));
        assert_eq!(extension_to_code("key_share"), Some(51));
    }

    #[test]
    fn test_curve_to_code() {
        assert_eq!(curve_to_code("x25519"), Some(29));
        assert_eq!(curve_to_code("secp256r1"), Some(23));
        assert_eq!(curve_to_code("secp384r1"), Some(24));
    }

    #[test]
    fn test_ja3_string() {
        let config = Ja3Config {
            tls_version: "1.2".to_string(),
            cipher_suites: vec!["TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256".to_string()],
            extensions: vec!["server_name".to_string(), "supported_versions".to_string()],
            elliptic_curves: vec!["x25519".to_string()],
            ec_point_formats: vec!["uncompressed".to_string()],
        };

        let ja3 = calculate_ja3_string(&config);
        assert!(ja3.starts_with("771,")); // TLS 1.2 = 0x0303 = 771
    }

    #[test]
    fn test_ja3_hash() {
        let config = Ja3Config::default();
        let hash = calculate_ja3_hash(&config);
        assert_eq!(hash.len(), 32); // MD5 hash is 32 hex chars
    }
}
