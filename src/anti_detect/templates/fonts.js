// Font Enumeration Spoofing
// Makes it appear that configured fonts are installed by faking measurements
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};
    const rng = window.__sb_rng;
    const enabled = config.fonts_enabled !== false;

    if (!rng) {
        console.warn('[SuperBrowser] Font spoofing: RNG not initialized');
        return;
    }

    if (!enabled) {
        return;
    }

    // Fonts that should appear as "installed" - can be 200+ fonts
    const allowedFonts = config.fonts_allowed || [
        'Arial', 'Arial Black', 'Comic Sans MS', 'Courier New', 'Georgia',
        'Impact', 'Times New Roman', 'Trebuchet MS', 'Verdana', 'Helvetica',
        'Tahoma', 'Palatino Linotype', 'Lucida Console', 'Lucida Sans Unicode',
        'MS Sans Serif', 'MS Serif'
    ];

    // Create a Set for fast lookup (lowercase for case-insensitive matching)
    const allowedFontSet = new Set(allowedFonts.map(f => f.toLowerCase()));

    // Generate a deterministic hash for a font name (for consistent fake measurements)
    function hashFontName(fontName) {
        let hash = 0;
        const str = fontName.toLowerCase();
        for (let i = 0; i < str.length; i++) {
            const char = str.charCodeAt(i);
            hash = ((hash << 5) - hash) + char;
            hash = hash & hash; // Convert to 32-bit integer
        }
        return Math.abs(hash);
    }

    // Generate a unique width offset for a font (makes it "look" different from fallback)
    function getFontWidthOffset(fontName) {
        const hash = hashFontName(fontName);
        // Generate a small offset between 0.1 and 2.0 pixels
        return 0.1 + (hash % 190) / 100;
    }

    // Store original measureText FIRST (before any overrides)
    const originalMeasureText = CanvasRenderingContext2D.prototype.measureText;

    // Cache for font existence checks
    const fontExistsCache = new Map();

    // Check if a font actually exists on the system (uses ORIGINAL measureText)
    function fontActuallyExists(fontFamily, ctx) {
        const cacheKey = fontFamily.toLowerCase();
        if (fontExistsCache.has(cacheKey)) {
            return fontExistsCache.get(cacheKey);
        }

        // Test by comparing measurements with fallback using ORIGINAL measureText
        const testText = 'mmmmmmmmmmlli';
        const fontSize = '72px';

        const savedFont = ctx.font;

        // Measure with test font + monospace fallback
        ctx.font = `${fontSize} "${fontFamily}", monospace`;
        const testWidth = originalMeasureText.call(ctx, testText).width;

        // Measure with just monospace
        ctx.font = `${fontSize} monospace`;
        const fallbackWidth = originalMeasureText.call(ctx, testText).width;

        ctx.font = savedFont;

        // If widths differ significantly, font exists
        const exists = Math.abs(testWidth - fallbackWidth) > 0.1;
        fontExistsCache.set(cacheKey, exists);
        return exists;
    }

    // Create a fake TextMetrics-like object with modified width
    function createFakeMetrics(realMetrics, widthOffset) {
        // We need to return something that looks like TextMetrics
        // The simplest approach is to wrap with a Proxy to intercept property access
        return new Proxy(realMetrics, {
            get: function(target, prop) {
                if (prop === 'width') {
                    return target.width + widthOffset;
                }
                if (prop === 'actualBoundingBoxRight') {
                    return (target.actualBoundingBoxRight || 0) + widthOffset;
                }
                return target[prop];
            }
        });
    }

    // Override measureText to fake font existence
    CanvasRenderingContext2D.prototype.measureText = function(text) {
        const currentFont = this.font;
        const match = currentFont.match(/["']?([^"',]+)["']?(?:\s*,|\s*$)/i);

        if (match) {
            const fontFamily = match[1].trim();
            const fontLower = fontFamily.toLowerCase();

            // If font is NOT in allowed list, return fallback measurement
            if (!allowedFontSet.has(fontLower)) {
                const savedFont = this.font;
                const fallbackFont = currentFont.replace(/["']?[^"',]+["']?(?:\s*,|\s*$)/i, 'serif,');
                this.font = fallbackFont;
                const fallbackResult = originalMeasureText.call(this, text);
                this.font = savedFont;
                return fallbackResult;
            }

            // Font IS in allowed list - check if it actually exists
            const reallyExists = fontActuallyExists(fontFamily, this);

            if (reallyExists) {
                // Font exists, return real measurement
                return originalMeasureText.call(this, text);
            } else {
                // Font doesn't exist but should appear to exist
                // Return fallback measurement + unique offset for this font
                const savedFont = this.font;
                const fallbackFont = currentFont.replace(/["']?[^"',]+["']?(?:\s*,|\s*$)/i, 'serif,');
                this.font = fallbackFont;
                const fallbackResult = originalMeasureText.call(this, text);
                this.font = savedFont;

                // Add a unique offset to make this font "look" different
                const offset = getFontWidthOffset(fontFamily);
                return createFakeMetrics(fallbackResult, offset);
            }
        }

        return originalMeasureText.call(this, text);
    };

    // Override document.fonts.check to report allowed fonts as available
    if (document.fonts && document.fonts.check) {
        const originalCheck = document.fonts.check.bind(document.fonts);

        document.fonts.check = function(font, text) {
            const match = font.match(/(?:\d+px\s+)?["']?([^"',]+)["']?/i);
            if (match) {
                const fontFamily = match[1].trim().toLowerCase();
                // Return TRUE for allowed fonts, FALSE for others
                if (allowedFontSet.has(fontFamily)) {
                    return true; // Fake that it exists
                } else {
                    return false; // Hide non-allowed fonts
                }
            }
            return originalCheck(font, text);
        };
    }

    // Override FontFaceSet.prototype.check
    if (typeof FontFaceSet !== 'undefined' && FontFaceSet.prototype.check) {
        const originalFontFaceSetCheck = FontFaceSet.prototype.check;

        FontFaceSet.prototype.check = function(font, text) {
            const match = font.match(/(?:\d+px\s+)?["']?([^"',]+)["']?/i);
            if (match) {
                const fontFamily = match[1].trim().toLowerCase();
                if (allowedFontSet.has(fontFamily)) {
                    return true; // Fake that it exists
                } else {
                    return false;
                }
            }
            return originalFontFaceSetCheck.call(this, font, text);
        };
    }

    // Also patch OffscreenCanvasRenderingContext2D if available
    if (typeof OffscreenCanvasRenderingContext2D !== 'undefined') {
        const originalOffscreenMeasureText = OffscreenCanvasRenderingContext2D.prototype.measureText;

        OffscreenCanvasRenderingContext2D.prototype.measureText = function(text) {
            const currentFont = this.font;
            const match = currentFont.match(/["']?([^"',]+)["']?(?:\s*,|\s*$)/i);

            if (match) {
                const fontFamily = match[1].trim();
                const fontLower = fontFamily.toLowerCase();

                if (!allowedFontSet.has(fontLower)) {
                    const savedFont = this.font;
                    const fallbackFont = currentFont.replace(/["']?[^"',]+["']?(?:\s*,|\s*$)/i, 'serif,');
                    this.font = fallbackFont;
                    const fallbackResult = originalOffscreenMeasureText.call(this, text);
                    this.font = savedFont;
                    return fallbackResult;
                }

                // For allowed fonts that don't exist, fake the measurement
                // Note: We can't easily check font existence in OffscreenCanvas
                // So we always add a small offset for consistency
                const result = originalOffscreenMeasureText.call(this, text);
                const offset = getFontWidthOffset(fontFamily);
                return createFakeMetrics(result, offset);
            }

            return originalOffscreenMeasureText.call(this, text);
        };
    }

    // Expose info for debugging (keep __sb_fonts_stubbed for compatibility with tests)
    window.__sb_allowed_fonts = allowedFonts;
    window.__sb_fonts_stubbed = true;
    window.__sb_fonts_spoofed = true;
    window.__sb_fonts_count = allowedFonts.length;
})();
