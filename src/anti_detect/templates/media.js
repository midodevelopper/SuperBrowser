// MediaDevices Masking
// Controls enumeration of media devices (cameras, microphones, speakers)
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};
    const rng = window.__sb_rng;
    const enabled = config.media_enabled !== false;

    if (!rng) {
        console.warn('[SuperBrowser] Media masking: RNG not initialized');
        return;
    }

    if (!enabled) {
        return;
    }

    // Configuration for fake devices
    const fakeDevices = config.media_devices || {
        audioinput: config.media_microphones || 1,
        videoinput: config.media_cameras || 1,
        audiooutput: config.media_speakers || 1
    };

    // Store original method
    if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) {
        return;
    }

    const originalEnumerateDevices = navigator.mediaDevices.enumerateDevices.bind(navigator.mediaDevices);

    // Generate consistent fake device IDs
    function generateDeviceId(kind, index) {
        const seed = rng.seed + ':media:' + kind + ':' + index;
        let hash = 0;
        for (let i = 0; i < seed.length; i++) {
            hash = ((hash << 5) - hash) + seed.charCodeAt(i);
            hash |= 0;
        }
        // Convert to hex-like string
        const hex = (hash >>> 0).toString(16).padStart(8, '0');
        return hex + hex + hex + hex.substring(0, 8);
    }

    // Generate fake group ID
    function generateGroupId(kind) {
        const seed = rng.seed + ':mediagroup:' + kind;
        let hash = 0;
        for (let i = 0; i < seed.length; i++) {
            hash = ((hash << 5) - hash) + seed.charCodeAt(i);
            hash |= 0;
        }
        const hex = (hash >>> 0).toString(16).padStart(8, '0');
        return hex + hex + hex + hex.substring(0, 8);
    }

    // Create fake device list
    function createFakeDevices() {
        const devices = [];

        // Add audio inputs (microphones)
        const micCount = typeof fakeDevices.audioinput === 'number' ? fakeDevices.audioinput : 1;
        for (let i = 0; i < micCount; i++) {
            devices.push({
                deviceId: generateDeviceId('audioinput', i),
                kind: 'audioinput',
                label: i === 0 ? 'Default - Microphone' : 'Microphone ' + (i + 1),
                groupId: generateGroupId('audioinput')
            });
        }

        // Add video inputs (cameras)
        const camCount = typeof fakeDevices.videoinput === 'number' ? fakeDevices.videoinput : 1;
        for (let i = 0; i < camCount; i++) {
            devices.push({
                deviceId: generateDeviceId('videoinput', i),
                kind: 'videoinput',
                label: i === 0 ? 'Default - Webcam' : 'Webcam ' + (i + 1),
                groupId: generateGroupId('videoinput')
            });
        }

        // Add audio outputs (speakers)
        const speakerCount = typeof fakeDevices.audiooutput === 'number' ? fakeDevices.audiooutput : 1;
        for (let i = 0; i < speakerCount; i++) {
            devices.push({
                deviceId: generateDeviceId('audiooutput', i),
                kind: 'audiooutput',
                label: i === 0 ? 'Default - Speakers' : 'Speakers ' + (i + 1),
                groupId: generateGroupId('audiooutput')
            });
        }

        return devices;
    }

    // Override enumerateDevices
    navigator.mediaDevices.enumerateDevices = function() {
        return new Promise(function(resolve) {
            // Return fake devices
            const devices = createFakeDevices();

            // Convert to MediaDeviceInfo-like objects
            const result = devices.map(function(d) {
                return {
                    deviceId: d.deviceId,
                    kind: d.kind,
                    label: d.label,
                    groupId: d.groupId,
                    toJSON: function() {
                        return {
                            deviceId: this.deviceId,
                            kind: this.kind,
                            label: this.label,
                            groupId: this.groupId
                        };
                    }
                };
            });

            resolve(result);
        });
    };

    // Also override getUserMedia to work with fake devices
    const originalGetUserMedia = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);

    navigator.mediaDevices.getUserMedia = function(constraints) {
        // If specific device IDs are requested, check if they match our fake devices
        const fakeDeviceIds = new Set(createFakeDevices().map(d => d.deviceId));

        if (constraints) {
            // Check video constraints
            if (constraints.video && typeof constraints.video === 'object') {
                if (constraints.video.deviceId) {
                    const requestedId = constraints.video.deviceId.exact || constraints.video.deviceId.ideal || constraints.video.deviceId;
                    if (typeof requestedId === 'string' && !fakeDeviceIds.has(requestedId)) {
                        return Promise.reject(new DOMException('Requested device not found', 'NotFoundError'));
                    }
                }
            }

            // Check audio constraints
            if (constraints.audio && typeof constraints.audio === 'object') {
                if (constraints.audio.deviceId) {
                    const requestedId = constraints.audio.deviceId.exact || constraints.audio.deviceId.ideal || constraints.audio.deviceId;
                    if (typeof requestedId === 'string' && !fakeDeviceIds.has(requestedId)) {
                        return Promise.reject(new DOMException('Requested device not found', 'NotFoundError'));
                    }
                }
            }
        }

        return originalGetUserMedia(constraints);
    };

    // Override getDisplayMedia if available
    if (navigator.mediaDevices.getDisplayMedia) {
        const originalGetDisplayMedia = navigator.mediaDevices.getDisplayMedia.bind(navigator.mediaDevices);

        navigator.mediaDevices.getDisplayMedia = function(constraints) {
            // Allow screen sharing to work normally
            return originalGetDisplayMedia(constraints);
        };
    }

    window.__sb_media_masked = true;
})();
