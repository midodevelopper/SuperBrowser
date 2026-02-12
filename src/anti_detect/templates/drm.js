// DRM (EME) Capabilities Spoofing
// Overrides requestMediaKeySystemAccess() to control DRM capability detection
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};

    // Check if DRM spoofing is enabled
    if (!config.drm_enabled) {
        return;
    }

    // Check if EME API exists
    if (!navigator.requestMediaKeySystemAccess) {
        window.__sb_drm_loaded = true;
        return;
    }

    // DRM configuration
    const drmConfig = {
        widevine: config.drm_widevine !== false,
        widevineLevel: config.drm_widevine_level || 'L1', // L1, L2, L3
        playready: config.drm_playready || false,
        fairplay: config.drm_fairplay || false,
        clearkey: config.drm_clearkey !== false,
        videoRobustness: config.drm_video_robustness || 'SW_SECURE_CRYPTO',
        audioRobustness: config.drm_audio_robustness || 'SW_SECURE_CRYPTO'
    };

    // Key system identifiers
    const KEY_SYSTEMS = {
        WIDEVINE: 'com.widevine.alpha',
        PLAYREADY: 'com.microsoft.playready',
        PLAYREADY_LEGACY: 'com.microsoft.playready.recommendation',
        FAIRPLAY: 'com.apple.fps',
        FAIRPLAY_1: 'com.apple.fps.1_0',
        FAIRPLAY_2: 'com.apple.fps.2_0',
        FAIRPLAY_3: 'com.apple.fps.3_0',
        CLEARKEY: 'org.w3.clearkey'
    };

    // Robustness levels by Widevine security level
    const WIDEVINE_ROBUSTNESS = {
        L1: {
            video: ['HW_SECURE_ALL', 'HW_SECURE_DECODE', 'HW_SECURE_CRYPTO', 'SW_SECURE_DECODE', 'SW_SECURE_CRYPTO'],
            audio: ['HW_SECURE_ALL', 'HW_SECURE_CRYPTO', 'SW_SECURE_CRYPTO']
        },
        L2: {
            video: ['HW_SECURE_CRYPTO', 'SW_SECURE_DECODE', 'SW_SECURE_CRYPTO'],
            audio: ['HW_SECURE_CRYPTO', 'SW_SECURE_CRYPTO']
        },
        L3: {
            video: ['SW_SECURE_DECODE', 'SW_SECURE_CRYPTO'],
            audio: ['SW_SECURE_CRYPTO']
        }
    };

    // Check if a key system is supported
    function isKeySystemSupported(keySystem) {
        const ks = keySystem.toLowerCase();

        if (ks.includes('widevine')) {
            return drmConfig.widevine;
        }
        if (ks.includes('playready')) {
            return drmConfig.playready;
        }
        if (ks.includes('fairplay') || ks.includes('fps')) {
            return drmConfig.fairplay;
        }
        if (ks.includes('clearkey')) {
            return drmConfig.clearkey;
        }

        return false;
    }

    // Get supported robustness for a key system
    function getSupportedRobustness(keySystem, type) {
        const ks = keySystem.toLowerCase();

        if (ks.includes('widevine')) {
            const level = drmConfig.widevineLevel;
            const robustness = WIDEVINE_ROBUSTNESS[level] || WIDEVINE_ROBUSTNESS.L3;
            return type === 'video' ? robustness.video : robustness.audio;
        }

        // For other systems, return generic robustness
        return ['SW_SECURE_CRYPTO', ''];
    }

    // Check if robustness level is supported
    function isRobustnessSupported(keySystem, robustness, type) {
        if (!robustness || robustness === '') {
            return true; // Empty robustness is always supported
        }

        const supported = getSupportedRobustness(keySystem, type);
        return supported.includes(robustness);
    }

    // Create a fake MediaKeySystemAccess object
    function createFakeMediaKeySystemAccess(keySystem, supportedConfigurations) {
        return {
            keySystem: keySystem,

            getConfiguration: function() {
                // Return the first matching configuration
                if (supportedConfigurations && supportedConfigurations.length > 0) {
                    return supportedConfigurations[0];
                }
                return {};
            },

            createMediaKeys: function() {
                // Create a fake MediaKeys object
                return Promise.resolve({
                    createSession: function(sessionType) {
                        // Return a fake MediaKeySession
                        const session = {
                            sessionId: '',
                            expiration: NaN,
                            closed: new Promise(function() {}),
                            keyStatuses: new Map(),

                            generateRequest: function(initDataType, initData) {
                                return Promise.reject(new DOMException('Not implemented', 'NotSupportedError'));
                            },

                            load: function(sessionId) {
                                return Promise.resolve(false);
                            },

                            update: function(response) {
                                return Promise.reject(new DOMException('Not implemented', 'NotSupportedError'));
                            },

                            close: function() {
                                return Promise.resolve();
                            },

                            remove: function() {
                                return Promise.resolve();
                            },

                            addEventListener: function() {},
                            removeEventListener: function() {},
                            dispatchEvent: function() { return true; },

                            onkeystatuseschange: null,
                            onmessage: null
                        };

                        Object.defineProperty(session, Symbol.toStringTag, {
                            value: 'MediaKeySession',
                            configurable: true
                        });

                        return session;
                    },

                    setServerCertificate: function(certificate) {
                        return Promise.resolve(true);
                    }
                });
            }
        };
    }

    // Store original function
    const originalRequestMediaKeySystemAccess = navigator.requestMediaKeySystemAccess.bind(navigator);

    // Override requestMediaKeySystemAccess
    navigator.requestMediaKeySystemAccess = function(keySystem, supportedConfigurations) {
        // Check if this key system is supported in our config
        if (!isKeySystemSupported(keySystem)) {
            return Promise.reject(new DOMException(
                'Unsupported keySystem or supportedConfigurations.',
                'NotSupportedError'
            ));
        }

        // Validate configurations
        const validConfigurations = [];

        for (const config of supportedConfigurations) {
            const validConfig = {};
            let configValid = true;

            // Check initDataTypes
            if (config.initDataTypes && config.initDataTypes.length > 0) {
                const supportedInitDataTypes = ['cenc', 'keyids', 'webm'];
                validConfig.initDataTypes = config.initDataTypes.filter(function(type) {
                    return supportedInitDataTypes.includes(type);
                });
                if (validConfig.initDataTypes.length === 0) {
                    configValid = false;
                }
            }

            // Check video capabilities
            if (config.videoCapabilities && config.videoCapabilities.length > 0) {
                validConfig.videoCapabilities = config.videoCapabilities.filter(function(cap) {
                    // Check robustness
                    if (cap.robustness && !isRobustnessSupported(keySystem, cap.robustness, 'video')) {
                        return false;
                    }
                    return true;
                });
                if (validConfig.videoCapabilities.length === 0 && config.videoCapabilities.length > 0) {
                    configValid = false;
                }
            }

            // Check audio capabilities
            if (config.audioCapabilities && config.audioCapabilities.length > 0) {
                validConfig.audioCapabilities = config.audioCapabilities.filter(function(cap) {
                    if (cap.robustness && !isRobustnessSupported(keySystem, cap.robustness, 'audio')) {
                        return false;
                    }
                    return true;
                });
                if (validConfig.audioCapabilities.length === 0 && config.audioCapabilities.length > 0) {
                    configValid = false;
                }
            }

            // Copy other properties
            if (config.distinctiveIdentifier) {
                validConfig.distinctiveIdentifier = config.distinctiveIdentifier;
            }
            if (config.persistentState) {
                validConfig.persistentState = config.persistentState;
            }
            if (config.sessionTypes) {
                validConfig.sessionTypes = config.sessionTypes;
            }

            if (configValid) {
                validConfigurations.push(validConfig);
            }
        }

        if (validConfigurations.length === 0) {
            return Promise.reject(new DOMException(
                'Unsupported keySystem or supportedConfigurations.',
                'NotSupportedError'
            ));
        }

        // Return fake access object
        return Promise.resolve(createFakeMediaKeySystemAccess(keySystem, validConfigurations));
    };

    window.__sb_drm_loaded = true;
})();
