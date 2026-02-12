// WebGL Fingerprint Poisoning
// Overrides WebGL vendor/renderer and adds shader-level poisoning
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};
    const rng = window.__sb_rng;

    if (!rng) {
        console.warn('[SuperBrowser] WebGL poisoning: RNG not initialized');
        return;
    }

    // WebGL vendor/renderer overrides
    const webglOverrides = {
        vendor: config.webgl_vendor || 'Google Inc. (NVIDIA)',
        renderer: config.webgl_renderer || 'ANGLE (NVIDIA, NVIDIA GeForce GTX 1080 Direct3D11 vs_5_0 ps_5_0, D3D11)',
        unmaskedVendor: config.webgl_unmasked_vendor || 'NVIDIA Corporation',
        unmaskedRenderer: config.webgl_unmasked_renderer || 'NVIDIA GeForce GTX 1080/PCIe/SSE2'
    };

    // Shader precision noise
    const shaderNoise = config.webgl_shader_noise !== false;
    const noiseIntensity = config.webgl_noise_intensity || 0.0001;

    // Store original methods
    const originalGetParameter = WebGLRenderingContext.prototype.getParameter;
    const originalGetExtension = WebGLRenderingContext.prototype.getExtension;
    const originalGetShaderPrecisionFormat = WebGLRenderingContext.prototype.getShaderPrecisionFormat;
    const originalReadPixels = WebGLRenderingContext.prototype.readPixels;

    // WebGL2 originals if available
    let originalGetParameter2 = null;
    let originalGetExtension2 = null;
    let originalGetShaderPrecisionFormat2 = null;
    let originalReadPixels2 = null;

    if (typeof WebGL2RenderingContext !== 'undefined') {
        originalGetParameter2 = WebGL2RenderingContext.prototype.getParameter;
        originalGetExtension2 = WebGL2RenderingContext.prototype.getExtension;
        originalGetShaderPrecisionFormat2 = WebGL2RenderingContext.prototype.getShaderPrecisionFormat;
        originalReadPixels2 = WebGL2RenderingContext.prototype.readPixels;
    }

    // WEBGL_debug_renderer_info extension constants
    const UNMASKED_VENDOR_WEBGL = 0x9245;
    const UNMASKED_RENDERER_WEBGL = 0x9246;

    // Override getParameter
    function patchedGetParameter(param) {
        // Handle debug renderer info
        if (param === UNMASKED_VENDOR_WEBGL) {
            return webglOverrides.unmaskedVendor;
        }
        if (param === UNMASKED_RENDERER_WEBGL) {
            return webglOverrides.unmaskedRenderer;
        }
        // Handle regular vendor/renderer
        if (param === this.VENDOR) {
            return webglOverrides.vendor;
        }
        if (param === this.RENDERER) {
            return webglOverrides.renderer;
        }
        return originalGetParameter.call(this, param);
    }

    // Override getExtension to return fake debug_renderer_info
    function patchedGetExtension(name) {
        if (name === 'WEBGL_debug_renderer_info') {
            return {
                UNMASKED_VENDOR_WEBGL: UNMASKED_VENDOR_WEBGL,
                UNMASKED_RENDERER_WEBGL: UNMASKED_RENDERER_WEBGL
            };
        }
        return originalGetExtension.call(this, name);
    }

    // Override getShaderPrecisionFormat to add noise
    function patchedGetShaderPrecisionFormat(shaderType, precisionType) {
        const result = originalGetShaderPrecisionFormat.call(this, shaderType, precisionType);
        if (shaderNoise && result) {
            // Add small deterministic noise to precision values
            const noise = rng.randomInt(-1, 1);
            return {
                rangeMin: result.rangeMin + noise,
                rangeMax: result.rangeMax + noise,
                precision: result.precision
            };
        }
        return result;
    }

    // Override readPixels to add noise
    function patchedReadPixels(x, y, width, height, format, type, pixels) {
        originalReadPixels.call(this, x, y, width, height, format, type, pixels);

        if (shaderNoise && pixels && pixels.length > 0) {
            // Add noise to pixel data
            const len = pixels.length;
            for (let i = 0; i < len; i++) {
                if (rng.random() < 0.01) {
                    if (pixels instanceof Float32Array) {
                        pixels[i] += rng.randomFloat(-noiseIntensity, noiseIntensity);
                    } else {
                        const noise = rng.randomInt(-1, 1);
                        pixels[i] = Math.max(0, Math.min(255, pixels[i] + noise));
                    }
                }
            }
        }
    }

    // Apply patches to WebGLRenderingContext
    WebGLRenderingContext.prototype.getParameter = patchedGetParameter;
    WebGLRenderingContext.prototype.getExtension = patchedGetExtension;
    WebGLRenderingContext.prototype.getShaderPrecisionFormat = patchedGetShaderPrecisionFormat;
    WebGLRenderingContext.prototype.readPixels = patchedReadPixels;

    // Apply patches to WebGL2RenderingContext if available
    if (typeof WebGL2RenderingContext !== 'undefined') {
        WebGL2RenderingContext.prototype.getParameter = function(param) {
            if (param === UNMASKED_VENDOR_WEBGL) return webglOverrides.unmaskedVendor;
            if (param === UNMASKED_RENDERER_WEBGL) return webglOverrides.unmaskedRenderer;
            if (param === this.VENDOR) return webglOverrides.vendor;
            if (param === this.RENDERER) return webglOverrides.renderer;
            return originalGetParameter2.call(this, param);
        };
        WebGL2RenderingContext.prototype.getExtension = patchedGetExtension;
        WebGL2RenderingContext.prototype.getShaderPrecisionFormat = function(shaderType, precisionType) {
            const result = originalGetShaderPrecisionFormat2.call(this, shaderType, precisionType);
            if (shaderNoise && result) {
                const noise = rng.randomInt(-1, 1);
                return {
                    rangeMin: result.rangeMin + noise,
                    rangeMax: result.rangeMax + noise,
                    precision: result.precision
                };
            }
            return result;
        };
        WebGL2RenderingContext.prototype.readPixels = function(x, y, width, height, format, type, pixels) {
            originalReadPixels2.call(this, x, y, width, height, format, type, pixels);
            if (shaderNoise && pixels && pixels.length > 0) {
                const len = pixels.length;
                for (let i = 0; i < len; i++) {
                    if (rng.random() < 0.01) {
                        if (pixels instanceof Float32Array) {
                            pixels[i] += rng.randomFloat(-noiseIntensity, noiseIntensity);
                        } else {
                            const noise = rng.randomInt(-1, 1);
                            pixels[i] = Math.max(0, Math.min(255, pixels[i] + noise));
                        }
                    }
                }
            }
        };
    }

    window.__sb_webgl_poisoned = true;
})();
