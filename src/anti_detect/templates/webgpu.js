// WebGPU Fingerprint Spoofing
// Overrides navigator.gpu and GPUAdapter properties
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};
    const rng = window.__sb_rng;

    // Check if WebGPU spoofing is enabled
    if (!config.webgpu_enabled) {
        return;
    }

    // Check if WebGPU is supported
    if (!navigator.gpu) {
        window.__sb_webgpu_loaded = true;
        return;
    }

    // Default GPU configuration (NVIDIA RTX 3060)
    const gpuConfig = {
        vendor: config.webgpu_vendor || 'NVIDIA Corporation',
        architecture: config.webgpu_architecture || 'Ampere',
        device: config.webgpu_device || 'NVIDIA GeForce RTX 3060',
        description: config.webgpu_description || 'NVIDIA GeForce RTX 3060',
        vendorId: config.webgpu_vendor_id || '0x10de',
        deviceId: config.webgpu_device_id || '0x2484',
        features: config.webgpu_features || [
            'depth-clip-control',
            'depth32float-stencil8',
            'texture-compression-bc',
            'timestamp-query',
            'indirect-first-instance'
        ],
        limits: config.webgpu_limits || {
            maxTextureDimension1D: 16384,
            maxTextureDimension2D: 16384,
            maxTextureDimension3D: 2048,
            maxTextureArrayLayers: 2048,
            maxBindGroups: 4,
            maxBindingsPerBindGroup: 1000,
            maxDynamicUniformBuffersPerPipelineLayout: 10,
            maxDynamicStorageBuffersPerPipelineLayout: 8,
            maxSampledTexturesPerShaderStage: 16,
            maxSamplersPerShaderStage: 16,
            maxStorageBuffersPerShaderStage: 10,
            maxStorageTexturesPerShaderStage: 8,
            maxUniformBuffersPerShaderStage: 12,
            maxUniformBufferBindingSize: 65536,
            maxStorageBufferBindingSize: 2147483644,
            maxVertexBuffers: 8,
            maxBufferSize: 2147483648,
            maxVertexAttributes: 16,
            maxVertexBufferArrayStride: 2048,
            maxInterStageShaderComponents: 120,
            maxColorAttachments: 8,
            maxColorAttachmentBytesPerSample: 32,
            maxComputeWorkgroupStorageSize: 32768,
            maxComputeInvocationsPerWorkgroup: 1024,
            maxComputeWorkgroupSizeX: 1024,
            maxComputeWorkgroupSizeY: 1024,
            maxComputeWorkgroupSizeZ: 64,
            maxComputeWorkgroupsPerDimension: 65535
        }
    };

    // Create a fake GPUSupportedFeatures set
    function createFakeFeatures(featureList) {
        const fakeSet = new Set(featureList);

        // Make it look like a GPUSupportedFeatures object
        Object.defineProperty(fakeSet, Symbol.toStringTag, {
            value: 'GPUSupportedFeatures',
            configurable: true
        });

        return fakeSet;
    }

    // Create a fake GPUSupportedLimits object
    function createFakeLimits(limitsConfig) {
        const fakeLimits = {};

        // Copy all limit values
        Object.keys(limitsConfig).forEach(function(key) {
            Object.defineProperty(fakeLimits, key, {
                value: limitsConfig[key],
                writable: false,
                enumerable: true,
                configurable: true
            });
        });

        // Make it look like a GPUSupportedLimits object
        Object.defineProperty(fakeLimits, Symbol.toStringTag, {
            value: 'GPUSupportedLimits',
            configurable: true
        });

        return Object.freeze(fakeLimits);
    }

    // Create a fake GPUAdapterInfo object
    function createFakeAdapterInfo() {
        const fakeInfo = {
            vendor: gpuConfig.vendor,
            architecture: gpuConfig.architecture,
            device: gpuConfig.device,
            description: gpuConfig.description
        };

        Object.defineProperty(fakeInfo, Symbol.toStringTag, {
            value: 'GPUAdapterInfo',
            configurable: true
        });

        return Object.freeze(fakeInfo);
    }

    // Store original requestAdapter
    const originalRequestAdapter = navigator.gpu.requestAdapter.bind(navigator.gpu);

    // Override requestAdapter to return a proxied adapter
    navigator.gpu.requestAdapter = async function(options) {
        const realAdapter = await originalRequestAdapter(options);

        if (!realAdapter) {
            return null;
        }

        // Create fake data
        const fakeFeatures = createFakeFeatures(gpuConfig.features);
        const fakeLimits = createFakeLimits(gpuConfig.limits);
        const fakeAdapterInfo = createFakeAdapterInfo();

        // Create a proxy to intercept property access
        const adapterProxy = new Proxy(realAdapter, {
            get: function(target, prop, receiver) {
                // Override info/adapterInfo
                if (prop === 'info' || prop === 'adapterInfo') {
                    return fakeAdapterInfo;
                }

                // Override features
                if (prop === 'features') {
                    return fakeFeatures;
                }

                // Override limits
                if (prop === 'limits') {
                    return fakeLimits;
                }

                // Override isFallbackAdapter
                if (prop === 'isFallbackAdapter') {
                    return false;
                }

                // For requestDevice, we need to wrap it
                if (prop === 'requestDevice') {
                    return async function(descriptor) {
                        const device = await target.requestDevice.call(target, descriptor);

                        if (!device) {
                            return null;
                        }

                        // Proxy the device to spoof limits
                        return new Proxy(device, {
                            get: function(deviceTarget, deviceProp) {
                                if (deviceProp === 'limits') {
                                    return fakeLimits;
                                }
                                if (deviceProp === 'features') {
                                    return fakeFeatures;
                                }

                                const value = deviceTarget[deviceProp];
                                if (typeof value === 'function') {
                                    return value.bind(deviceTarget);
                                }
                                return value;
                            }
                        });
                    };
                }

                // For methods, bind them to the real adapter
                const value = target[prop];
                if (typeof value === 'function') {
                    return value.bind(target);
                }

                return value;
            }
        });

        return adapterProxy;
    };

    // Override getPreferredCanvasFormat if needed
    const originalGetPreferredCanvasFormat = navigator.gpu.getPreferredCanvasFormat;
    if (originalGetPreferredCanvasFormat) {
        navigator.gpu.getPreferredCanvasFormat = function() {
            // Return standard format
            return 'bgra8unorm';
        };
    }

    // Add noise to WebGPU computations if enabled
    if (config.webgpu_noise_enabled && rng) {
        const noiseLevel = config.webgpu_noise_level || 0.0001;

        // We can't easily add noise to GPU computations without breaking things,
        // but we can add noise to timing-based fingerprinting
        const originalNow = performance.now.bind(performance);
        const gpuOperations = new WeakSet();

        // Track GPU operations for timing noise
        // This is a best-effort approach since we can't intercept all GPU operations
    }

    window.__sb_webgpu_loaded = true;
})();
