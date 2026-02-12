// Display/Screen Properties Spoofing
// Overrides screen.colorDepth, screen.pixelDepth, and related properties
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};

    // Check if display spoofing is enabled
    if (!config.display_enabled) {
        return;
    }

    // Display configuration
    const displayConfig = {
        colorDepth: config.display_color_depth || 24,
        pixelDepth: config.display_pixel_depth || 24,
        colorGamut: config.display_color_gamut || 'srgb', // srgb, p3, rec2020
        hdrEnabled: config.display_hdr_enabled || false,
        dynamicRange: config.display_dynamic_range || 'standard' // standard, high
    };

    // Validate color depth values
    const validDepths = [8, 15, 16, 24, 30, 32, 48];
    if (validDepths.indexOf(displayConfig.colorDepth) === -1) {
        displayConfig.colorDepth = 24;
    }
    if (validDepths.indexOf(displayConfig.pixelDepth) === -1) {
        displayConfig.pixelDepth = 24;
    }

    // =========================================================================
    // Override screen.colorDepth
    // =========================================================================
    try {
        Object.defineProperty(Screen.prototype, 'colorDepth', {
            get: function() {
                return displayConfig.colorDepth;
            },
            configurable: true,
            enumerable: true
        });
    } catch (e) {
        // Try on screen object directly
        try {
            Object.defineProperty(screen, 'colorDepth', {
                get: function() {
                    return displayConfig.colorDepth;
                },
                configurable: true,
                enumerable: true
            });
        } catch (e2) {}
    }

    // =========================================================================
    // Override screen.pixelDepth
    // =========================================================================
    try {
        Object.defineProperty(Screen.prototype, 'pixelDepth', {
            get: function() {
                return displayConfig.pixelDepth;
            },
            configurable: true,
            enumerable: true
        });
    } catch (e) {
        try {
            Object.defineProperty(screen, 'pixelDepth', {
                get: function() {
                    return displayConfig.pixelDepth;
                },
                configurable: true,
                enumerable: true
            });
        } catch (e2) {}
    }

    // =========================================================================
    // Override matchMedia for color-gamut detection
    // =========================================================================
    const originalMatchMedia = window.matchMedia;

    if (originalMatchMedia) {
        window.matchMedia = function(query) {
            const normalizedQuery = query.toLowerCase().trim();

            // Handle color-gamut queries
            if (normalizedQuery.includes('color-gamut')) {
                let matches = false;

                if (normalizedQuery.includes('color-gamut: srgb')) {
                    matches = displayConfig.colorGamut === 'srgb' ||
                              displayConfig.colorGamut === 'p3' ||
                              displayConfig.colorGamut === 'rec2020';
                } else if (normalizedQuery.includes('color-gamut: p3')) {
                    matches = displayConfig.colorGamut === 'p3' ||
                              displayConfig.colorGamut === 'rec2020';
                } else if (normalizedQuery.includes('color-gamut: rec2020')) {
                    matches = displayConfig.colorGamut === 'rec2020';
                }

                return createFakeMediaQueryList(query, matches);
            }

            // Handle dynamic-range queries
            if (normalizedQuery.includes('dynamic-range')) {
                let matches = false;

                if (normalizedQuery.includes('dynamic-range: standard')) {
                    matches = true; // Standard is always supported
                } else if (normalizedQuery.includes('dynamic-range: high')) {
                    matches = displayConfig.dynamicRange === 'high' || displayConfig.hdrEnabled;
                }

                return createFakeMediaQueryList(query, matches);
            }

            // Handle color-index queries
            if (normalizedQuery.includes('color-index')) {
                // color-index is typically 0 for modern displays (true color)
                let matches = false;

                if (normalizedQuery.includes('color-index: 0')) {
                    matches = true;
                } else if (normalizedQuery.includes('min-color-index')) {
                    matches = false; // No indexed colors
                }

                return createFakeMediaQueryList(query, matches);
            }

            // Handle color queries (bits per color channel)
            if (normalizedQuery.match(/\(color:\s*\d+\)/) || normalizedQuery.match(/\(min-color:\s*\d+\)/)) {
                const colorMatch = normalizedQuery.match(/color:\s*(\d+)/);
                const minColorMatch = normalizedQuery.match(/min-color:\s*(\d+)/);

                const bitsPerChannel = Math.floor(displayConfig.colorDepth / 3); // Approximate
                let matches = false;

                if (colorMatch) {
                    matches = parseInt(colorMatch[1], 10) === bitsPerChannel;
                } else if (minColorMatch) {
                    matches = parseInt(minColorMatch[1], 10) <= bitsPerChannel;
                }

                return createFakeMediaQueryList(query, matches);
            }

            // Handle monochrome queries
            if (normalizedQuery.includes('monochrome')) {
                // Modern displays are not monochrome
                return createFakeMediaQueryList(query, false);
            }

            // For other queries, use original
            return originalMatchMedia.call(window, query);
        };
    }

    // Helper: Create a fake MediaQueryList
    function createFakeMediaQueryList(query, matches) {
        const listeners = [];
        let onchangeHandler = null;

        return {
            media: query,
            matches: matches,

            get onchange() { return onchangeHandler; },
            set onchange(fn) { onchangeHandler = fn; },

            addEventListener: function(type, listener) {
                if (type === 'change') listeners.push(listener);
            },

            removeEventListener: function(type, listener) {
                if (type === 'change') {
                    const idx = listeners.indexOf(listener);
                    if (idx > -1) listeners.splice(idx, 1);
                }
            },

            dispatchEvent: function(event) {
                listeners.forEach(function(l) { try { l(event); } catch (e) {} });
                if (onchangeHandler) try { onchangeHandler(event); } catch (e) {}
                return true;
            },

            // Deprecated but still used
            addListener: function(listener) { this.addEventListener('change', listener); },
            removeListener: function(listener) { this.removeEventListener('change', listener); }
        };
    }

    // =========================================================================
    // Override CSS.supports for color-related features
    // =========================================================================
    if (window.CSS && CSS.supports) {
        const originalSupports = CSS.supports.bind(CSS);

        CSS.supports = function(property, value) {
            // Handle color-gamut in @supports
            if (typeof property === 'string' && property.includes('color-gamut')) {
                // Parse the condition
                if (property.includes('p3') && displayConfig.colorGamut !== 'p3' && displayConfig.colorGamut !== 'rec2020') {
                    return false;
                }
                if (property.includes('rec2020') && displayConfig.colorGamut !== 'rec2020') {
                    return false;
                }
            }

            return originalSupports.apply(CSS, arguments);
        };
    }

    // =========================================================================
    // Override window.devicePixelRatio if needed
    // (This is usually handled elsewhere, but included for completeness)
    // =========================================================================
    if (config.display_device_pixel_ratio !== undefined) {
        try {
            Object.defineProperty(window, 'devicePixelRatio', {
                get: function() {
                    return config.display_device_pixel_ratio;
                },
                configurable: true,
                enumerable: true
            });
        } catch (e) {}
    }

    window.__sb_display_loaded = true;
})();
