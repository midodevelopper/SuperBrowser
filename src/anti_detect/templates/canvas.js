// Canvas Fingerprint Poisoning
// Injects seeded noise into canvas operations to produce consistent but altered fingerprints
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};
    const level = config.canvas_noise_level || 'medium'; // low, medium, high
    const rng = window.__sb_rng;

    if (!rng) {
        console.warn('[SuperBrowser] Canvas poisoning: RNG not initialized');
        return;
    }

    // Derive canvas-specific RNG
    const canvasRng = {
        seed: rng.seed + ':canvas',
        random: function() { return rng.random(); },
        randomInt: function(min, max) { return rng.randomInt(min, max); },
        randomFloat: function(min, max) { return rng.randomFloat(min, max); }
    };

    // Noise levels
    const noiseLevels = {
        low: { intensity: 1, probability: 0.01 },
        medium: { intensity: 3, probability: 0.02 },
        high: { intensity: 5, probability: 0.05 }
    };

    const noiseConfig = noiseLevels[level] || noiseLevels.medium;

    // Store original methods
    const originalGetContext = HTMLCanvasElement.prototype.getContext;
    const originalToDataURL = HTMLCanvasElement.prototype.toDataURL;
    const originalToBlob = HTMLCanvasElement.prototype.toBlob;
    const originalGetImageData = CanvasRenderingContext2D.prototype.getImageData;

    // Add noise to ImageData
    function addNoiseToImageData(imageData) {
        const data = imageData.data;
        const len = data.length;

        for (let i = 0; i < len; i += 4) {
            if (canvasRng.random() < noiseConfig.probability) {
                // Add noise to RGB channels (not alpha)
                for (let j = 0; j < 3; j++) {
                    const noise = canvasRng.randomInt(-noiseConfig.intensity, noiseConfig.intensity);
                    data[i + j] = Math.max(0, Math.min(255, data[i + j] + noise));
                }
            }
        }

        return imageData;
    }

    // Override getImageData
    CanvasRenderingContext2D.prototype.getImageData = function(sx, sy, sw, sh) {
        const imageData = originalGetImageData.call(this, sx, sy, sw, sh);
        return addNoiseToImageData(imageData);
    };

    // Override toDataURL
    HTMLCanvasElement.prototype.toDataURL = function(type, quality) {
        const ctx = this.getContext('2d');
        if (ctx) {
            const imageData = originalGetImageData.call(ctx, 0, 0, this.width, this.height);
            addNoiseToImageData(imageData);
            ctx.putImageData(imageData, 0, 0);
        }
        return originalToDataURL.call(this, type, quality);
    };

    // Override toBlob
    HTMLCanvasElement.prototype.toBlob = function(callback, type, quality) {
        const ctx = this.getContext('2d');
        if (ctx) {
            const imageData = originalGetImageData.call(ctx, 0, 0, this.width, this.height);
            addNoiseToImageData(imageData);
            ctx.putImageData(imageData, 0, 0);
        }
        return originalToBlob.call(this, callback, type, quality);
    };

    // Also handle OffscreenCanvas if available
    if (typeof OffscreenCanvas !== 'undefined') {
        const originalOffscreenToBlob = OffscreenCanvas.prototype.convertToBlob;
        if (originalOffscreenToBlob) {
            OffscreenCanvas.prototype.convertToBlob = function(options) {
                const ctx = this.getContext('2d');
                if (ctx && ctx.getImageData) {
                    const imageData = ctx.getImageData(0, 0, this.width, this.height);
                    addNoiseToImageData(imageData);
                    ctx.putImageData(imageData, 0, 0);
                }
                return originalOffscreenToBlob.call(this, options);
            };
        }
    }

    window.__sb_canvas_poisoned = true;
})();
