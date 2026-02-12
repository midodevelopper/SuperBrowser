// Navigator Property Overrides
// Overrides navigator properties for fingerprint alteration
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};
    const rng = window.__sb_rng;

    if (!rng) {
        console.warn('[SuperBrowser] Navigator overrides: RNG not initialized');
        return;
    }

    // Default navigator overrides (can be customized via config)
    const overrides = {
        // Platform and device
        platform: config.nav_platform || 'Win32',
        hardwareConcurrency: config.nav_hardware_concurrency || 8,
        deviceMemory: config.nav_device_memory || 8,
        maxTouchPoints: config.nav_max_touch_points || 0,

        // Language
        language: config.nav_language || 'en-US',
        languages: config.nav_languages || ['en-US', 'en'],

        // User agent components (userAgent itself is typically set via Playwright)
        appVersion: config.nav_app_version,
        vendor: config.nav_vendor || 'Google Inc.',
        vendorSub: config.nav_vendor_sub || '',

        // Do Not Track - "1" means enabled, null means not set
        doNotTrack: config.nav_do_not_track !== undefined ? config.nav_do_not_track : null,

        // Plugins (usually empty array for modern browsers)
        plugins_length: config.nav_plugins_length || 0,

        // WebDriver detection - always hide by default
        webdriver: config.nav_webdriver === true ? true : false,

        // PDF viewer
        pdfViewerEnabled: config.nav_pdf_viewer !== false,

        // Cookies/Storage
        cookieEnabled: config.nav_cookie_enabled !== false,

        // Connection
        connection: config.nav_connection || {
            effectiveType: '4g',
            rtt: 50,
            downlink: 10,
            saveData: false
        }
    };

    // Robust property override using multiple techniques
    function overrideProperty(obj, prop, value, enumerable = true) {
        // First, try to delete the property if it exists
        try {
            delete obj[prop];
        } catch (e) {
            // Some properties can't be deleted
        }

        // Try direct Object.defineProperty
        try {
            Object.defineProperty(obj, prop, {
                get: function() { return value; },
                configurable: true,
                enumerable: enumerable
            });
            return true;
        } catch (e) {
            // Property might not be configurable on the object
        }

        // Try overriding on the prototype chain
        try {
            const proto = Object.getPrototypeOf(obj);
            if (proto) {
                Object.defineProperty(proto, prop, {
                    get: function() { return value; },
                    configurable: true,
                    enumerable: enumerable
                });
                return true;
            }
        } catch (e) {
            // Prototype override also failed
        }

        return false;
    }

    // Override navigator properties via Navigator.prototype for better compatibility
    const NavigatorProto = Navigator.prototype;

    // Platform
    if (config.nav_platform !== undefined) {
        try {
            Object.defineProperty(NavigatorProto, 'platform', {
                get: function() { return overrides.platform; },
                configurable: true,
                enumerable: true
            });
        } catch (e) {}
    }

    // Hardware Concurrency
    if (config.nav_hardware_concurrency !== undefined) {
        try {
            Object.defineProperty(NavigatorProto, 'hardwareConcurrency', {
                get: function() { return overrides.hardwareConcurrency; },
                configurable: true,
                enumerable: true
            });
        } catch (e) {}
    }

    // Device Memory
    if (config.nav_device_memory !== undefined) {
        try {
            Object.defineProperty(NavigatorProto, 'deviceMemory', {
                get: function() { return overrides.deviceMemory; },
                configurable: true,
                enumerable: true
            });
        } catch (e) {}
    }

    // Max Touch Points
    if (config.nav_max_touch_points !== undefined) {
        try {
            Object.defineProperty(NavigatorProto, 'maxTouchPoints', {
                get: function() { return overrides.maxTouchPoints; },
                configurable: true,
                enumerable: true
            });
        } catch (e) {}
    }

    // Language
    if (config.nav_language !== undefined) {
        try {
            Object.defineProperty(NavigatorProto, 'language', {
                get: function() { return overrides.language; },
                configurable: true,
                enumerable: true
            });
        } catch (e) {}
    }

    // Languages (must be frozen array)
    if (config.nav_languages !== undefined) {
        try {
            const frozenLangs = Object.freeze(overrides.languages.slice());
            Object.defineProperty(NavigatorProto, 'languages', {
                get: function() { return frozenLangs; },
                configurable: true,
                enumerable: true
            });
        } catch (e) {}
    }

    // Vendor
    try {
        Object.defineProperty(NavigatorProto, 'vendor', {
            get: function() { return overrides.vendor; },
            configurable: true,
            enumerable: true
        });
    } catch (e) {}

    // VendorSub
    try {
        Object.defineProperty(NavigatorProto, 'vendorSub', {
            get: function() { return overrides.vendorSub; },
            configurable: true,
            enumerable: true
        });
    } catch (e) {}

    // Do Not Track
    try {
        Object.defineProperty(NavigatorProto, 'doNotTrack', {
            get: function() { return overrides.doNotTrack; },
            configurable: true,
            enumerable: true
        });
    } catch (e) {}

    // WebDriver - critical for anti-detection
    // Use multiple approaches to ensure it's hidden
    try {
        // First try to delete
        delete navigator.webdriver;
        delete NavigatorProto.webdriver;
    } catch (e) {}

    try {
        Object.defineProperty(NavigatorProto, 'webdriver', {
            get: function() { return overrides.webdriver; },
            configurable: true,
            enumerable: true
        });
    } catch (e) {}

    // Also try on navigator directly as fallback
    try {
        Object.defineProperty(navigator, 'webdriver', {
            get: function() { return overrides.webdriver; },
            configurable: true,
            enumerable: true
        });
    } catch (e) {}

    // Override plugins
    if (overrides.plugins_length === 0) {
        // Create empty plugins array-like object
        const emptyPlugins = {
            length: 0,
            item: function() { return null; },
            namedItem: function() { return null; },
            refresh: function() {},
            [Symbol.iterator]: function* () {}
        };
        try {
            Object.defineProperty(NavigatorProto, 'plugins', {
                get: function() { return emptyPlugins; },
                configurable: true,
                enumerable: true
            });
        } catch (e) {}

        const emptyMimeTypes = {
            length: 0,
            item: function() { return null; },
            namedItem: function() { return null; },
            [Symbol.iterator]: function* () {}
        };
        try {
            Object.defineProperty(NavigatorProto, 'mimeTypes', {
                get: function() { return emptyMimeTypes; },
                configurable: true,
                enumerable: true
            });
        } catch (e) {}
    }

    // Override pdfViewerEnabled
    try {
        Object.defineProperty(NavigatorProto, 'pdfViewerEnabled', {
            get: function() { return overrides.pdfViewerEnabled; },
            configurable: true,
            enumerable: true
        });
    } catch (e) {}

    // Override cookieEnabled
    try {
        Object.defineProperty(NavigatorProto, 'cookieEnabled', {
            get: function() { return overrides.cookieEnabled; },
            configurable: true,
            enumerable: true
        });
    } catch (e) {}

    // Override connection (Network Information API)
    if (overrides.connection) {
        const conn = overrides.connection;
        const fakeConnection = {
            effectiveType: conn.effectiveType,
            rtt: conn.rtt,
            downlink: conn.downlink,
            saveData: conn.saveData,
            addEventListener: function() {},
            removeEventListener: function() {},
            dispatchEvent: function() { return true; }
        };
        try {
            Object.defineProperty(NavigatorProto, 'connection', {
                get: function() { return fakeConnection; },
                configurable: true,
                enumerable: true
            });
        } catch (e) {}
    }

    // Hide permission query for specific APIs (optional)
    if (config.nav_hide_permissions) {
        try {
            const originalQuery = navigator.permissions.query.bind(navigator.permissions);
            navigator.permissions.query = function(desc) {
                if (desc.name === 'notifications') {
                    return Promise.resolve({ state: 'prompt', onchange: null });
                }
                return originalQuery(desc);
            };
        } catch (e) {}
    }

    // Override getBattery if needed (returns fake battery)
    if (config.nav_fake_battery && navigator.getBattery) {
        navigator.getBattery = function() {
            return Promise.resolve({
                charging: true,
                chargingTime: 0,
                dischargingTime: Infinity,
                level: 1.0,
                addEventListener: function() {},
                removeEventListener: function() {}
            });
        };
    }

    window.__sb_navigator_overridden = true;
})();
