// ClientRects / DOMRect Perturbation
// Adds consistent noise to getBoundingClientRect and getClientRects
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};
    const rng = window.__sb_rng;
    const enabled = config.clientrects_enabled !== false;

    if (!rng) {
        console.warn('[SuperBrowser] ClientRects perturbation: RNG not initialized');
        return;
    }

    if (!enabled) {
        return;
    }

    // Noise level (sub-pixel perturbation)
    const noiseLevel = config.clientrects_noise || 0.1;

    // Store original methods
    const originalGetBoundingClientRect = Element.prototype.getBoundingClientRect;
    const originalGetClientRects = Element.prototype.getClientRects;

    // Also store Range methods if available
    const originalRangeGetBoundingClientRect = Range.prototype.getBoundingClientRect;
    const originalRangeGetClientRects = Range.prototype.getClientRects;

    // Generate consistent noise for an element based on its properties
    function getElementNoise(element) {
        // Create a semi-unique identifier for the element
        const tagName = element.tagName || '';
        const className = element.className || '';
        const id = element.id || '';
        const key = tagName + ':' + className + ':' + id;

        // Use the key to generate consistent noise
        let hash = 0;
        for (let i = 0; i < key.length; i++) {
            hash = ((hash << 5) - hash) + key.charCodeAt(i);
            hash |= 0;
        }

        // Combine with RNG for deterministic but varied noise
        const seedOffset = (hash >>> 0) / 4294967296;
        return {
            x: (rng.random() - 0.5 + seedOffset) * noiseLevel,
            y: (rng.random() - 0.5 + seedOffset) * noiseLevel,
            w: (rng.random() - 0.5 + seedOffset) * noiseLevel,
            h: (rng.random() - 0.5 + seedOffset) * noiseLevel
        };
    }

    // Add noise to a DOMRect
    function perturbRect(rect, noise) {
        return new DOMRect(
            rect.x + noise.x,
            rect.y + noise.y,
            rect.width + noise.w,
            rect.height + noise.h
        );
    }

    // Override Element.getBoundingClientRect
    Element.prototype.getBoundingClientRect = function() {
        const rect = originalGetBoundingClientRect.call(this);
        const noise = getElementNoise(this);
        return perturbRect(rect, noise);
    };

    // Override Element.getClientRects
    Element.prototype.getClientRects = function() {
        const rects = originalGetClientRects.call(this);
        const noise = getElementNoise(this);

        // Create a new DOMRectList-like object
        const perturbedRects = [];
        for (let i = 0; i < rects.length; i++) {
            perturbedRects.push(perturbRect(rects[i], noise));
        }

        // Return an array-like object that mimics DOMRectList
        const result = {
            length: perturbedRects.length,
            item: function(index) {
                return perturbedRects[index] || null;
            },
            [Symbol.iterator]: function* () {
                for (const rect of perturbedRects) {
                    yield rect;
                }
            }
        };

        // Add numeric indices
        for (let i = 0; i < perturbedRects.length; i++) {
            result[i] = perturbedRects[i];
        }

        return result;
    };

    // Override Range.getBoundingClientRect
    Range.prototype.getBoundingClientRect = function() {
        const rect = originalRangeGetBoundingClientRect.call(this);
        // Use a generic noise for ranges
        const noise = {
            x: (rng.random() - 0.5) * noiseLevel,
            y: (rng.random() - 0.5) * noiseLevel,
            w: (rng.random() - 0.5) * noiseLevel,
            h: (rng.random() - 0.5) * noiseLevel
        };
        return perturbRect(rect, noise);
    };

    // Override Range.getClientRects
    Range.prototype.getClientRects = function() {
        const rects = originalRangeGetClientRects.call(this);
        const perturbedRects = [];

        for (let i = 0; i < rects.length; i++) {
            const noise = {
                x: (rng.random() - 0.5) * noiseLevel,
                y: (rng.random() - 0.5) * noiseLevel,
                w: (rng.random() - 0.5) * noiseLevel,
                h: (rng.random() - 0.5) * noiseLevel
            };
            perturbedRects.push(perturbRect(rects[i], noise));
        }

        const result = {
            length: perturbedRects.length,
            item: function(index) {
                return perturbedRects[index] || null;
            },
            [Symbol.iterator]: function* () {
                for (const rect of perturbedRects) {
                    yield rect;
                }
            }
        };

        for (let i = 0; i < perturbedRects.length; i++) {
            result[i] = perturbedRects[i];
        }

        return result;
    };

    window.__sb_clientrects_perturbed = true;
})();
