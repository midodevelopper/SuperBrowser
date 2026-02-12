// User Preferences Spoofing (prefers-* media queries)
// Overrides matchMedia results for prefers-color-scheme, prefers-reduced-motion, etc.
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};

    // Check if preferences spoofing is enabled
    if (!config.preferences_enabled) {
        return;
    }

    // Preferences configuration
    const prefConfig = {
        colorScheme: config.preferences_color_scheme || 'light',
        reducedMotion: config.preferences_reduced_motion || 'no-preference',
        contrast: config.preferences_contrast || 'no-preference',
        reducedTransparency: config.preferences_reduced_transparency || 'no-preference',
        forcedColors: config.preferences_forced_colors || 'none',
        reducedData: config.preferences_reduced_data || 'no-preference'
    };

    // Build the media query overrides map
    const mediaQueryOverrides = {
        // Color scheme
        '(prefers-color-scheme: dark)': prefConfig.colorScheme === 'dark',
        '(prefers-color-scheme: light)': prefConfig.colorScheme === 'light',
        '(prefers-color-scheme: no-preference)': prefConfig.colorScheme === 'no-preference',

        // Reduced motion
        '(prefers-reduced-motion: reduce)': prefConfig.reducedMotion === 'reduce',
        '(prefers-reduced-motion: no-preference)': prefConfig.reducedMotion === 'no-preference',

        // Contrast
        '(prefers-contrast: more)': prefConfig.contrast === 'more',
        '(prefers-contrast: less)': prefConfig.contrast === 'less',
        '(prefers-contrast: custom)': prefConfig.contrast === 'custom',
        '(prefers-contrast: no-preference)': prefConfig.contrast === 'no-preference',

        // Reduced transparency
        '(prefers-reduced-transparency: reduce)': prefConfig.reducedTransparency === 'reduce',
        '(prefers-reduced-transparency: no-preference)': prefConfig.reducedTransparency === 'no-preference',

        // Forced colors (Windows high contrast mode)
        '(forced-colors: active)': prefConfig.forcedColors === 'active',
        '(forced-colors: none)': prefConfig.forcedColors === 'none',

        // Reduced data (data saver)
        '(prefers-reduced-data: reduce)': prefConfig.reducedData === 'reduce',
        '(prefers-reduced-data: no-preference)': prefConfig.reducedData === 'no-preference'
    };

    // Store original matchMedia
    const originalMatchMedia = window.matchMedia.bind(window);

    // Helper: Normalize media query string for comparison
    function normalizeQuery(query) {
        return query.toLowerCase().replace(/\s+/g, ' ').trim();
    }

    // Helper: Check if query is a preferences query we should override
    function getOverrideResult(query) {
        const normalized = normalizeQuery(query);

        // Check exact matches first
        for (const [pattern, result] of Object.entries(mediaQueryOverrides)) {
            if (normalizeQuery(pattern) === normalized) {
                return result;
            }
        }

        // Check partial matches for complex queries
        // e.g., "(prefers-color-scheme: dark) and (min-width: 800px)"
        for (const [pattern, result] of Object.entries(mediaQueryOverrides)) {
            const normalizedPattern = normalizeQuery(pattern);
            if (normalized.includes(normalizedPattern.slice(1, -1))) {
                // This is a preferences part of a larger query
                // We need to evaluate the whole query but override the preferences part
                return null; // Let original handle it with our CSS override
            }
        }

        return null; // No override
    }

    // Create a fake MediaQueryList
    function createFakeMediaQueryList(query, matches) {
        const listeners = [];
        let onchangeHandler = null;

        const fakeList = {
            media: query,
            matches: matches,

            get onchange() { return onchangeHandler; },
            set onchange(fn) { onchangeHandler = fn; },

            addEventListener: function(type, listener) {
                if (type === 'change') {
                    listeners.push(listener);
                }
            },

            removeEventListener: function(type, listener) {
                if (type === 'change') {
                    const idx = listeners.indexOf(listener);
                    if (idx > -1) listeners.splice(idx, 1);
                }
            },

            dispatchEvent: function(event) {
                listeners.forEach(function(l) {
                    try { l(event); } catch (e) {}
                });
                if (onchangeHandler) {
                    try { onchangeHandler(event); } catch (e) {}
                }
                return true;
            },

            // Deprecated but still used
            addListener: function(listener) {
                this.addEventListener('change', listener);
            },

            removeListener: function(listener) {
                this.removeEventListener('change', listener);
            }
        };

        // Make it look like MediaQueryList
        Object.defineProperty(fakeList, Symbol.toStringTag, {
            value: 'MediaQueryList',
            configurable: true
        });

        return fakeList;
    }

    // Override matchMedia
    window.matchMedia = function(query) {
        const overrideResult = getOverrideResult(query);

        if (overrideResult !== null) {
            // Return fake result
            return createFakeMediaQueryList(query, overrideResult);
        }

        // For non-preference queries, use original
        return originalMatchMedia(query);
    };

    // Also inject CSS to override system preferences if possible
    // This helps with CSS-based detection that doesn't use matchMedia
    try {
        const style = document.createElement('style');
        style.textContent = `
            /* SuperBrowser: Override system preferences via CSS */
            @media (prefers-color-scheme: ${prefConfig.colorScheme}) {
                :root { --sb-color-scheme-active: 1; }
            }
        `;
        // Don't actually append - this could cause visual changes
        // Just having matchMedia overridden is usually sufficient
    } catch (e) {}

    window.__sb_preferences_loaded = true;
})();
