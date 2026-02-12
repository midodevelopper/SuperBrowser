// Port Scan Protection
// Blocks requests to localhost and private networks to prevent fingerprinting
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};

    // Check if port scan protection is enabled
    if (!config.port_scan_protection_enabled) {
        return;
    }

    // Configuration
    const blockLocalhost = config.port_scan_block_localhost !== false;
    const blockPrivateNetworks = config.port_scan_block_private_networks !== false;
    const blockLinkLocal = config.port_scan_block_link_local !== false;
    const failSilently = config.port_scan_fail_silently !== false;

    // Blocked ports (common fingerprinting targets)
    const blockedPorts = new Set(config.port_scan_blocked_ports || [
        22,     // SSH
        3389,   // RDP
        5900,   // VNC
        5938,   // TeamViewer
        6881,   // BitTorrent
        8080,   // HTTP Proxy
        9222,   // Chrome DevTools
        9229,   // Node.js Debug
        27017,  // MongoDB
        3306,   // MySQL
        5432,   // PostgreSQL
        6379,   // Redis
        11211   // Memcached
    ]);

    // Allowed ports (override blocking)
    const allowedPorts = new Set(config.port_scan_allowed_ports || []);

    // Whitelisted domains
    const whitelistDomains = config.port_scan_whitelist_domains || [];

    // Helper: Check if hostname is localhost
    function isLocalhost(hostname) {
        if (!hostname) return false;
        const h = hostname.toLowerCase();
        return h === 'localhost' ||
               h === '127.0.0.1' ||
               h === '::1' ||
               h === '0.0.0.0' ||
               h === '[::1]' ||
               h.endsWith('.localhost');
    }

    // Helper: Check if hostname is a private network
    function isPrivateNetwork(hostname) {
        if (!hostname) return false;

        // IPv4 private ranges
        // 10.0.0.0 - 10.255.255.255
        if (/^10\./.test(hostname)) return true;

        // 172.16.0.0 - 172.31.255.255
        if (/^172\.(1[6-9]|2[0-9]|3[01])\./.test(hostname)) return true;

        // 192.168.0.0 - 192.168.255.255
        if (/^192\.168\./.test(hostname)) return true;

        return false;
    }

    // Helper: Check if hostname is link-local
    function isLinkLocal(hostname) {
        if (!hostname) return false;

        // IPv4 link-local: 169.254.0.0/16
        if (/^169\.254\./.test(hostname)) return true;

        // IPv6 link-local: fe80::/10
        if (/^fe80:/i.test(hostname)) return true;

        return false;
    }

    // Helper: Check if URL should be blocked
    function shouldBlockUrl(urlString) {
        try {
            const url = new URL(urlString, window.location.href);
            const hostname = url.hostname;
            const port = url.port ? parseInt(url.port, 10) : null;

            // Check whitelist first
            for (const domain of whitelistDomains) {
                if (hostname === domain || hostname.endsWith('.' + domain)) {
                    return false;
                }
            }

            // Check if port is explicitly allowed
            if (port && allowedPorts.has(port)) {
                return false;
            }

            // Check blocked ports
            if (port && blockedPorts.has(port)) {
                return true;
            }

            // Check localhost
            if (blockLocalhost && isLocalhost(hostname)) {
                return true;
            }

            // Check private networks
            if (blockPrivateNetworks && isPrivateNetwork(hostname)) {
                return true;
            }

            // Check link-local
            if (blockLinkLocal && isLinkLocal(hostname)) {
                return true;
            }

            return false;
        } catch (e) {
            // Invalid URL, don't block
            return false;
        }
    }

    // Helper: Create rejection response
    function createBlockedError(type) {
        if (failSilently) {
            if (type === 'fetch') {
                return Promise.reject(new TypeError('Failed to fetch'));
            } else if (type === 'xhr') {
                return new Error('Network request failed');
            } else if (type === 'websocket') {
                return new DOMException('WebSocket connection failed', 'SecurityError');
            }
        } else {
            return new Error('Request blocked by port scan protection');
        }
    }

    // =========================================================================
    // Override fetch
    // =========================================================================
    const originalFetch = window.fetch;

    window.fetch = function(input, init) {
        const url = (typeof input === 'string') ? input :
                    (input instanceof Request) ? input.url :
                    (input && input.href) ? input.href : String(input);

        if (shouldBlockUrl(url)) {
            return createBlockedError('fetch');
        }

        return originalFetch.apply(this, arguments);
    };

    // Preserve fetch properties
    Object.keys(originalFetch).forEach(function(key) {
        try {
            window.fetch[key] = originalFetch[key];
        } catch (e) {}
    });

    // =========================================================================
    // Override XMLHttpRequest
    // =========================================================================
    const OriginalXHR = window.XMLHttpRequest;
    const originalOpen = OriginalXHR.prototype.open;
    const originalSend = OriginalXHR.prototype.send;

    // Track blocked XHRs
    const blockedXHRs = new WeakSet();

    OriginalXHR.prototype.open = function(method, url) {
        this._sbUrl = url;

        if (shouldBlockUrl(url)) {
            blockedXHRs.add(this);
        }

        return originalOpen.apply(this, arguments);
    };

    OriginalXHR.prototype.send = function(body) {
        if (blockedXHRs.has(this)) {
            // Simulate network error
            const xhr = this;
            setTimeout(function() {
                // Trigger error event
                Object.defineProperty(xhr, 'status', { value: 0 });
                Object.defineProperty(xhr, 'statusText', { value: '' });
                Object.defineProperty(xhr, 'readyState', { value: 4 });
                Object.defineProperty(xhr, 'response', { value: '' });
                Object.defineProperty(xhr, 'responseText', { value: '' });

                const errorEvent = new Event('error');
                xhr.dispatchEvent(errorEvent);
                if (xhr.onerror) xhr.onerror(errorEvent);

                const loadendEvent = new Event('loadend');
                xhr.dispatchEvent(loadendEvent);
                if (xhr.onloadend) xhr.onloadend(loadendEvent);
            }, 0);
            return;
        }

        return originalSend.apply(this, arguments);
    };

    // =========================================================================
    // Override WebSocket
    // =========================================================================
    const OriginalWebSocket = window.WebSocket;

    window.WebSocket = function(url, protocols) {
        if (shouldBlockUrl(url)) {
            throw createBlockedError('websocket');
        }

        if (protocols !== undefined) {
            return new OriginalWebSocket(url, protocols);
        }
        return new OriginalWebSocket(url);
    };

    // Copy WebSocket static properties and prototype
    window.WebSocket.prototype = OriginalWebSocket.prototype;
    window.WebSocket.CONNECTING = OriginalWebSocket.CONNECTING;
    window.WebSocket.OPEN = OriginalWebSocket.OPEN;
    window.WebSocket.CLOSING = OriginalWebSocket.CLOSING;
    window.WebSocket.CLOSED = OriginalWebSocket.CLOSED;

    // =========================================================================
    // Override EventSource (Server-Sent Events)
    // =========================================================================
    if (window.EventSource) {
        const OriginalEventSource = window.EventSource;

        window.EventSource = function(url, config) {
            if (shouldBlockUrl(url)) {
                throw new DOMException('EventSource connection failed', 'SecurityError');
            }

            if (config !== undefined) {
                return new OriginalEventSource(url, config);
            }
            return new OriginalEventSource(url);
        };

        window.EventSource.prototype = OriginalEventSource.prototype;
        window.EventSource.CONNECTING = OriginalEventSource.CONNECTING;
        window.EventSource.OPEN = OriginalEventSource.OPEN;
        window.EventSource.CLOSED = OriginalEventSource.CLOSED;
    }

    // =========================================================================
    // Override Image for image-based port scanning
    // =========================================================================
    const OriginalImage = window.Image;

    window.Image = function(width, height) {
        const img = (width !== undefined && height !== undefined) ?
                    new OriginalImage(width, height) :
                    (width !== undefined) ? new OriginalImage(width) :
                    new OriginalImage();

        // Override src setter
        const originalSrcDescriptor = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, 'src') ||
                                      Object.getOwnPropertyDescriptor(img, 'src');

        if (originalSrcDescriptor) {
            Object.defineProperty(img, 'src', {
                get: function() {
                    return originalSrcDescriptor.get ? originalSrcDescriptor.get.call(this) : this._src;
                },
                set: function(value) {
                    if (shouldBlockUrl(value)) {
                        // Don't set src, just trigger error
                        const self = this;
                        setTimeout(function() {
                            const errorEvent = new Event('error');
                            self.dispatchEvent(errorEvent);
                            if (self.onerror) self.onerror(errorEvent);
                        }, 0);
                        return;
                    }

                    if (originalSrcDescriptor.set) {
                        originalSrcDescriptor.set.call(this, value);
                    } else {
                        this._src = value;
                    }
                },
                enumerable: true,
                configurable: true
            });
        }

        return img;
    };

    window.Image.prototype = OriginalImage.prototype;

    // =========================================================================
    // Override sendBeacon
    // =========================================================================
    if (navigator.sendBeacon) {
        const originalSendBeacon = navigator.sendBeacon.bind(navigator);

        navigator.sendBeacon = function(url, data) {
            if (shouldBlockUrl(url)) {
                return false;
            }
            return originalSendBeacon(url, data);
        };
    }

    window.__sb_port_scan_protected = true;
})();
