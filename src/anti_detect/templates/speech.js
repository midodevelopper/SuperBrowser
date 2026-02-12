// Speech Synthesis API Spoofing
// Overrides speechSynthesis.getVoices() to return OS-appropriate voices
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};

    // Check if speech spoofing is enabled
    if (!config.speech_enabled) {
        return;
    }

    // Check if Speech Synthesis API exists
    if (!window.speechSynthesis) {
        window.__sb_speech_loaded = true;
        return;
    }

    // Default voice configurations by OS
    const defaultVoicesByOS = {
        windows: [
            { name: 'Microsoft David - English (United States)', lang: 'en-US', localService: true, default: true },
            { name: 'Microsoft Zira - English (United States)', lang: 'en-US', localService: true, default: false },
            { name: 'Microsoft Mark - English (United States)', lang: 'en-US', localService: true, default: false }
        ],
        macos: [
            { name: 'Samantha', lang: 'en-US', localService: true, default: true },
            { name: 'Alex', lang: 'en-US', localService: true, default: false },
            { name: 'Victoria', lang: 'en-US', localService: true, default: false },
            { name: 'Fred', lang: 'en-US', localService: true, default: false }
        ],
        linux: [
            { name: 'English (America)', lang: 'en-US', localService: true, default: true }
        ],
        android: [
            { name: 'English United States', lang: 'en-US', localService: true, default: true }
        ],
        ios: [
            { name: 'Samantha', lang: 'en-US', localService: true, default: true },
            { name: 'Daniel', lang: 'en-GB', localService: true, default: false }
        ]
    };

    // Get configured voices or use defaults
    let configuredVoices = config.speech_voices;

    if (!configuredVoices || !Array.isArray(configuredVoices) || configuredVoices.length === 0) {
        // Auto-detect OS from platform if match_os is enabled
        if (config.speech_match_os !== false) {
            const platform = config.client_hints_platform || config.nav_platform || 'Windows';
            const platformLower = platform.toLowerCase();

            if (platformLower.includes('win')) {
                configuredVoices = defaultVoicesByOS.windows;
            } else if (platformLower.includes('mac') || platformLower.includes('darwin')) {
                configuredVoices = defaultVoicesByOS.macos;
            } else if (platformLower.includes('linux')) {
                configuredVoices = defaultVoicesByOS.linux;
            } else if (platformLower.includes('android')) {
                configuredVoices = defaultVoicesByOS.android;
            } else if (platformLower.includes('ios') || platformLower.includes('iphone') || platformLower.includes('ipad')) {
                configuredVoices = defaultVoicesByOS.ios;
            } else {
                configuredVoices = defaultVoicesByOS.windows; // Default fallback
            }
        } else {
            configuredVoices = defaultVoicesByOS.windows;
        }
    }

    // Create fake SpeechSynthesisVoice objects
    function createFakeVoice(voiceConfig) {
        const voice = {
            name: voiceConfig.name,
            lang: voiceConfig.lang,
            localService: voiceConfig.localService !== false,
            default: voiceConfig.default || false,
            voiceURI: voiceConfig.voiceURI || voiceConfig.name
        };

        // Make it look like a SpeechSynthesisVoice
        Object.defineProperty(voice, Symbol.toStringTag, {
            value: 'SpeechSynthesisVoice',
            configurable: true
        });

        // Freeze to prevent modification
        return Object.freeze(voice);
    }

    // Create the fake voices array
    const fakeVoices = configuredVoices.map(createFakeVoice);

    // Freeze the array
    Object.freeze(fakeVoices);

    // Store original getVoices
    const originalGetVoices = speechSynthesis.getVoices.bind(speechSynthesis);

    // Track if voiceschanged event has been fired
    let voicesLoaded = false;
    const voiceschangedListeners = [];

    // Override getVoices
    speechSynthesis.getVoices = function() {
        return fakeVoices;
    };

    // Override onvoiceschanged
    let onvoiceschangedHandler = null;

    Object.defineProperty(speechSynthesis, 'onvoiceschanged', {
        get: function() { return onvoiceschangedHandler; },
        set: function(fn) {
            onvoiceschangedHandler = fn;
            // Fire the event immediately since our voices are "ready"
            if (fn && !voicesLoaded) {
                voicesLoaded = true;
                setTimeout(function() {
                    const event = new Event('voiceschanged');
                    if (onvoiceschangedHandler) {
                        try { onvoiceschangedHandler(event); } catch (e) {}
                    }
                    voiceschangedListeners.forEach(function(listener) {
                        try { listener(event); } catch (e) {}
                    });
                }, 0);
            }
        },
        configurable: true,
        enumerable: true
    });

    // Override addEventListener for voiceschanged
    const originalAddEventListener = speechSynthesis.addEventListener;

    speechSynthesis.addEventListener = function(type, listener, options) {
        if (type === 'voiceschanged') {
            voiceschangedListeners.push(listener);

            // Fire immediately since voices are ready
            if (!voicesLoaded) {
                voicesLoaded = true;
                setTimeout(function() {
                    const event = new Event('voiceschanged');
                    voiceschangedListeners.forEach(function(l) {
                        try { l(event); } catch (e) {}
                    });
                }, 0);
            }
            return;
        }

        if (originalAddEventListener) {
            return originalAddEventListener.call(this, type, listener, options);
        }
    };

    // Override removeEventListener
    const originalRemoveEventListener = speechSynthesis.removeEventListener;

    speechSynthesis.removeEventListener = function(type, listener, options) {
        if (type === 'voiceschanged') {
            const idx = voiceschangedListeners.indexOf(listener);
            if (idx > -1) {
                voiceschangedListeners.splice(idx, 1);
            }
            return;
        }

        if (originalRemoveEventListener) {
            return originalRemoveEventListener.call(this, type, listener, options);
        }
    };

    // Fire initial voiceschanged event after a short delay
    // This mimics real browser behavior where voices load asynchronously
    setTimeout(function() {
        if (!voicesLoaded) {
            voicesLoaded = true;
            const event = new Event('voiceschanged');

            if (onvoiceschangedHandler) {
                try { onvoiceschangedHandler(event); } catch (e) {}
            }

            voiceschangedListeners.forEach(function(listener) {
                try { listener(event); } catch (e) {}
            });
        }
    }, 50);

    window.__sb_speech_loaded = true;
})();
