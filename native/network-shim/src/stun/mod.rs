//! STUN/TURN interception module
//!
//! Provides STUN/TURN protocol interception for WebRTC fingerprint protection.
//! Can rewrite STUN bindings to hide real IP addresses.

use std::net::IpAddr;
use anyhow::Result;
use serde::{Deserialize, Serialize};
use tracing::{debug, info};

/// STUN message types
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum StunMessageType {
    BindingRequest,
    BindingResponse,
    BindingErrorResponse,
    BindingIndication,
    Unknown(u16),
}

impl From<u16> for StunMessageType {
    fn from(value: u16) -> Self {
        match value {
            0x0001 => Self::BindingRequest,
            0x0101 => Self::BindingResponse,
            0x0111 => Self::BindingErrorResponse,
            0x0011 => Self::BindingIndication,
            other => Self::Unknown(other),
        }
    }
}

impl From<StunMessageType> for u16 {
    fn from(value: StunMessageType) -> Self {
        match value {
            StunMessageType::BindingRequest => 0x0001,
            StunMessageType::BindingResponse => 0x0101,
            StunMessageType::BindingErrorResponse => 0x0111,
            StunMessageType::BindingIndication => 0x0011,
            StunMessageType::Unknown(v) => v,
        }
    }
}

/// STUN attribute types
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum StunAttributeType {
    MappedAddress,
    XorMappedAddress,
    Username,
    MessageIntegrity,
    Fingerprint,
    ErrorCode,
    Unknown(u16),
}

impl From<u16> for StunAttributeType {
    fn from(value: u16) -> Self {
        match value {
            0x0001 => Self::MappedAddress,
            0x0020 => Self::XorMappedAddress,
            0x0006 => Self::Username,
            0x0008 => Self::MessageIntegrity,
            0x8028 => Self::Fingerprint,
            0x0009 => Self::ErrorCode,
            other => Self::Unknown(other),
        }
    }
}

/// STUN interception configuration
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StunConfig {
    /// Enable STUN interception
    pub enabled: bool,
    /// Rewrite mapped addresses
    pub rewrite_enabled: bool,
    /// Replacement IP address (if rewrite enabled)
    pub replacement_ip: Option<String>,
    /// Block STUN entirely
    pub block_stun: bool,
}

impl Default for StunConfig {
    fn default() -> Self {
        Self {
            enabled: false,
            rewrite_enabled: false,
            replacement_ip: None,
            block_stun: false,
        }
    }
}

/// STUN interceptor
pub struct StunInterceptor {
    config: StunConfig,
    replacement_addr: Option<IpAddr>,
}

impl StunInterceptor {
    /// Create a new STUN interceptor
    pub fn new(config: StunConfig) -> Result<Self> {
        let replacement_addr = config
            .replacement_ip
            .as_ref()
            .and_then(|ip| ip.parse().ok());

        Ok(Self {
            config,
            replacement_addr,
        })
    }

    /// Check if STUN interception is enabled
    pub fn is_enabled(&self) -> bool {
        self.config.enabled
    }

    /// Check if a packet is a STUN message
    pub fn is_stun_packet(data: &[u8]) -> bool {
        if data.len() < 20 {
            return false;
        }

        // STUN magic cookie: 0x2112A442
        let magic = u32::from_be_bytes([data[4], data[5], data[6], data[7]]);
        magic == 0x2112A442
    }

    /// Process a STUN packet, potentially modifying it
    pub fn process_packet(&self, data: &mut [u8]) -> Result<bool> {
        if !Self::is_stun_packet(data) {
            return Ok(false);
        }

        if self.config.block_stun {
            debug!("Blocking STUN packet");
            return Err(anyhow::anyhow!("STUN blocked"));
        }

        if !self.config.rewrite_enabled {
            return Ok(true);
        }

        let msg_type = u16::from_be_bytes([data[0], data[1]]);
        let stun_type = StunMessageType::from(msg_type);

        // Only process binding responses
        if stun_type != StunMessageType::BindingResponse {
            return Ok(true);
        }

        // Find and rewrite XOR-MAPPED-ADDRESS attribute
        if let Some(replacement) = self.replacement_addr {
            self.rewrite_xor_mapped_address(data, replacement)?;
        }

        Ok(true)
    }

    /// Rewrite XOR-MAPPED-ADDRESS attribute in STUN response
    fn rewrite_xor_mapped_address(&self, data: &mut [u8], replacement: IpAddr) -> Result<()> {
        let msg_len = u16::from_be_bytes([data[2], data[3]]) as usize;
        let mut offset = 20; // Skip STUN header

        while offset + 4 <= 20 + msg_len && offset + 4 <= data.len() {
            let attr_type = u16::from_be_bytes([data[offset], data[offset + 1]]);
            let attr_len = u16::from_be_bytes([data[offset + 2], data[offset + 3]]) as usize;

            if StunAttributeType::from(attr_type) == StunAttributeType::XorMappedAddress {
                // XOR-MAPPED-ADDRESS format:
                // 1 byte reserved, 1 byte family (0x01=IPv4, 0x02=IPv6)
                // 2 bytes port (XOR'd with magic cookie high 16 bits)
                // 4/16 bytes address (XOR'd with magic cookie / transaction ID)

                let family = data[offset + 5];

                match (family, replacement) {
                    (0x01, IpAddr::V4(ip)) => {
                        // XOR the replacement IP with magic cookie
                        let magic = 0x2112A442u32;
                        let ip_bytes = u32::from(ip);
                        let xored = ip_bytes ^ magic;
                        let xored_bytes = xored.to_be_bytes();

                        data[offset + 8] = xored_bytes[0];
                        data[offset + 9] = xored_bytes[1];
                        data[offset + 10] = xored_bytes[2];
                        data[offset + 11] = xored_bytes[3];

                        info!(
                            original = ?&data[offset + 8..offset + 12],
                            replacement = %ip,
                            "Rewrote XOR-MAPPED-ADDRESS (IPv4)"
                        );
                    }
                    (0x02, IpAddr::V6(_ip)) => {
                        // For IPv6, XOR with magic cookie + transaction ID
                        // This is more complex and requires the full transaction ID
                        debug!("IPv6 XOR-MAPPED-ADDRESS rewriting not implemented");
                    }
                    _ => {
                        debug!("Address family mismatch, skipping rewrite");
                    }
                }

                break;
            }

            // Move to next attribute (4-byte aligned)
            offset += 4 + attr_len;
            if attr_len % 4 != 0 {
                offset += 4 - (attr_len % 4);
            }
        }

        Ok(())
    }
}

/// Public STUN servers for testing
pub const GOOGLE_STUN: &str = "stun.l.google.com:19302";
pub const CLOUDFLARE_STUN: &str = "stun.cloudflare.com:3478";

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_stun_message_type() {
        assert_eq!(StunMessageType::from(0x0001), StunMessageType::BindingRequest);
        assert_eq!(StunMessageType::from(0x0101), StunMessageType::BindingResponse);
    }

    #[test]
    fn test_is_stun_packet() {
        // Valid STUN packet header with magic cookie
        let valid = [
            0x00, 0x01, // Binding Request
            0x00, 0x00, // Length
            0x21, 0x12, 0xA4, 0x42, // Magic cookie
            0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
            0x00, 0x00, 0x00, 0x00, // Transaction ID
        ];

        assert!(StunInterceptor::is_stun_packet(&valid));

        // Invalid packet (too short)
        assert!(!StunInterceptor::is_stun_packet(&[0x00; 10]));

        // Invalid packet (wrong magic cookie)
        let invalid = [0x00; 20];
        assert!(!StunInterceptor::is_stun_packet(&invalid));
    }

    #[test]
    fn test_stun_interceptor_disabled() {
        let config = StunConfig::default();
        let interceptor = StunInterceptor::new(config).unwrap();
        assert!(!interceptor.is_enabled());
    }
}
