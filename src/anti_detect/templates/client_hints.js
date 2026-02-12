// Client Hints (SEC-CH-UA) Spoofing
// Overrides navigator.userAgentData for modern browser fingerprinting
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};

    // Check if client hints spoofing is enabled
    if (!config.client_hints_enabled) {
        return;
    }

    // Default brands for Chrome-like browser
    const defaultBrands = [
        { brand: "Google Chrome", version: "131" },
        { brand: "Chromium", version: "131" },
        { brand: "Not_A Brand", version: "24" }
    ];

    // Build the fake userAgentData object
    const fakeUserAgentData = {
        // Low-entropy hints (always available)
        brands: Object.freeze(config.client_hints_brands || defaultBrands),
        mobile: config.client_hints_mobile || false,
        platform: config.client_hints_platform || "Windows",

        // High-entropy values for getHighEntropyValues()
        getHighEntropyValues: function(hints) {
            const result = {
                brands: this.brands,
                mobile: this.mobile,
                platform: this.platform
            };

            // Add high-entropy values based on requested hints
            const highEntropyData = {
                platformVersion: config.client_hints_platform_version || "15.0.0",
                architecture: config.client_hints_architecture || "x86",
                bitness: config.client_hints_bitness || "64",
                model: config.client_hints_model || "",
                uaFullVersion: config.client_hints_full_version || "131.0.0.0",
                fullVersionList: config.client_hints_full_version_list || this.brands,
                wow64: config.client_hints_wow64 || false
            };

            if (hints && Array.isArray(hints)) {
                hints.forEach(function(hint) {
                    if (highEntropyData.hasOwnProperty(hint)) {
                        result[hint] = highEntropyData[hint];
                    }
                });
            } else {
                // Return all high-entropy values if no specific hints requested
                Object.assign(result, highEntropyData);
            }

            return Promise.resolve(result);
        },

        // toJSON returns low-entropy data only
        toJSON: function() {
            return {
                brands: this.brands,
                mobile: this.mobile,
                platform: this.platform
            };
        }
    };

    // Freeze the brands array to match real browser behavior
    Object.freeze(fakeUserAgentData.brands);

    // Make the object behave like NavigatorUAData
    Object.setPrototypeOf(fakeUserAgentData, {
        constructor: { name: 'NavigatorUAData' }
    });

    // Override navigator.userAgentData
    try {
        Object.defineProperty(Navigator.prototype, 'userAgentData', {
            get: function() {
                return fakeUserAgentData;
            },
            configurable: true,
            enumerable: true
        });
    } catch (e) {
        // Fallback: try on navigator directly
        try {
            Object.defineProperty(navigator, 'userAgentData', {
                get: function() {
                    return fakeUserAgentData;
                },
                configurable: true,
                enumerable: true
            });
        } catch (e2) {
            console.warn('[SuperBrowser] Failed to override userAgentData');
        }
    }

    window.__sb_client_hints_loaded = true;
})();
