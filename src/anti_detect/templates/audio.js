// AudioContext Fingerprint Poisoning
// Adds jitter to AudioContext operations for fingerprint alteration
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};
    const rng = window.__sb_rng;
    const enabled = config.audio_enabled !== false;

    if (!rng) {
        console.warn('[SuperBrowser] Audio poisoning: RNG not initialized');
        return;
    }

    if (!enabled) {
        return;
    }

    // Noise intensity
    const noiseIntensity = config.audio_noise_intensity || 0.0001;

    // Store original AudioContext
    const OriginalAudioContext = window.AudioContext || window.webkitAudioContext;
    const OriginalOfflineAudioContext = window.OfflineAudioContext || window.webkitOfflineAudioContext;

    if (!OriginalAudioContext) {
        return;
    }

    // Store original methods
    const originalCreateAnalyser = OriginalAudioContext.prototype.createAnalyser;
    const originalCreateOscillator = OriginalAudioContext.prototype.createOscillator;
    const originalCreateDynamicsCompressor = OriginalAudioContext.prototype.createDynamicsCompressor;

    // Patch AnalyserNode to add noise
    function patchAnalyserNode(analyser) {
        const originalGetFloatFrequencyData = analyser.getFloatFrequencyData.bind(analyser);
        const originalGetByteFrequencyData = analyser.getByteFrequencyData.bind(analyser);
        const originalGetFloatTimeDomainData = analyser.getFloatTimeDomainData.bind(analyser);
        const originalGetByteTimeDomainData = analyser.getByteTimeDomainData.bind(analyser);

        analyser.getFloatFrequencyData = function(array) {
            originalGetFloatFrequencyData(array);
            for (let i = 0; i < array.length; i++) {
                array[i] += rng.randomFloat(-noiseIntensity * 10, noiseIntensity * 10);
            }
        };

        analyser.getByteFrequencyData = function(array) {
            originalGetByteFrequencyData(array);
            for (let i = 0; i < array.length; i++) {
                const noise = rng.randomInt(-1, 1);
                array[i] = Math.max(0, Math.min(255, array[i] + noise));
            }
        };

        analyser.getFloatTimeDomainData = function(array) {
            originalGetFloatTimeDomainData(array);
            for (let i = 0; i < array.length; i++) {
                array[i] += rng.randomFloat(-noiseIntensity, noiseIntensity);
            }
        };

        analyser.getByteTimeDomainData = function(array) {
            originalGetByteTimeDomainData(array);
            for (let i = 0; i < array.length; i++) {
                const noise = rng.randomInt(-1, 1);
                array[i] = Math.max(0, Math.min(255, array[i] + noise));
            }
        };

        return analyser;
    }

    // Patch createAnalyser
    OriginalAudioContext.prototype.createAnalyser = function() {
        const analyser = originalCreateAnalyser.call(this);
        return patchAnalyserNode(analyser);
    };

    // Patch OfflineAudioContext if available
    if (OriginalOfflineAudioContext) {
        const originalOfflineCreateAnalyser = OriginalOfflineAudioContext.prototype.createAnalyser;
        if (originalOfflineCreateAnalyser) {
            OriginalOfflineAudioContext.prototype.createAnalyser = function() {
                const analyser = originalOfflineCreateAnalyser.call(this);
                return patchAnalyserNode(analyser);
            };
        }

        // Patch renderedBuffer for offline context
        const originalStartRendering = OriginalOfflineAudioContext.prototype.startRendering;
        OriginalOfflineAudioContext.prototype.startRendering = function() {
            return originalStartRendering.call(this).then(function(buffer) {
                // Add noise to the rendered buffer
                for (let channel = 0; channel < buffer.numberOfChannels; channel++) {
                    const data = buffer.getChannelData(channel);
                    for (let i = 0; i < data.length; i++) {
                        if (rng.random() < 0.01) {
                            data[i] += rng.randomFloat(-noiseIntensity, noiseIntensity);
                        }
                    }
                }
                return buffer;
            });
        };
    }

    // Override AudioBuffer.getChannelData to add noise on read
    const originalGetChannelData = AudioBuffer.prototype.getChannelData;
    AudioBuffer.prototype.getChannelData = function(channel) {
        const data = originalGetChannelData.call(this, channel);
        // Add minimal noise to a few samples
        const noiseSamples = Math.min(100, data.length);
        for (let i = 0; i < noiseSamples; i++) {
            const idx = rng.randomInt(0, data.length - 1);
            data[idx] += rng.randomFloat(-noiseIntensity, noiseIntensity);
        }
        return data;
    };

    window.__sb_audio_poisoned = true;
})();
