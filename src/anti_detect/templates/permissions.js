// Permissions API Spoofing
// Overrides navigator.permissions.query() to return consistent permission states
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};

    // Check if permissions spoofing is enabled
    if (!config.permissions_enabled) {
        return;
    }

    // Check if Permissions API exists
    if (!navigator.permissions || !navigator.permissions.query) {
        window.__sb_permissions_loaded = true;
        return;
    }

    // Permission state configuration
    // Valid states: 'prompt', 'granted', 'denied'
    const permissionStates = {
        // Location
        geolocation: config.permission_geolocation || 'prompt',

        // Notifications
        notifications: config.permission_notifications || 'prompt',
        push: config.permission_push || 'prompt',

        // Media
        camera: config.permission_camera || 'prompt',
        microphone: config.permission_microphone || 'prompt',
        'speaker-selection': config.permission_speaker_selection || 'prompt',
        'display-capture': config.permission_display_capture || 'prompt',

        // MIDI
        midi: config.permission_midi || 'granted',
        'midi-sysex': config.permission_midi_sysex || 'prompt',

        // Clipboard
        'clipboard-read': config.permission_clipboard_read || 'prompt',
        'clipboard-write': config.permission_clipboard_write || 'granted',

        // Storage
        'persistent-storage': config.permission_persistent_storage || 'prompt',

        // Screen
        'screen-wake-lock': config.permission_screen_wake_lock || 'prompt',

        // Sensors
        accelerometer: config.permission_accelerometer || 'granted',
        gyroscope: config.permission_gyroscope || 'granted',
        magnetometer: config.permission_magnetometer || 'granted',
        'ambient-light-sensor': config.permission_ambient_light_sensor || 'granted',

        // Background
        'background-fetch': config.permission_background_fetch || 'prompt',
        'background-sync': config.permission_background_sync || 'granted',

        // Payment
        'payment-handler': config.permission_payment_handler || 'prompt',

        // Idle detection
        'idle-detection': config.permission_idle_detection || 'prompt',

        // Window management
        'window-management': config.permission_window_management || 'prompt',

        // Local fonts
        'local-fonts': config.permission_local_fonts || 'prompt',

        // Storage access
        'storage-access': config.permission_storage_access || 'prompt',
        'top-level-storage-access': config.permission_top_level_storage_access || 'prompt'
    };

    // Create a fake PermissionStatus object
    function createFakePermissionStatus(name, state) {
        const listeners = [];
        let onchangeHandler = null;

        const fakeStatus = {
            name: name,
            state: state,

            get onchange() { return onchangeHandler; },
            set onchange(fn) { onchangeHandler = fn; },

            addEventListener: function(type, listener, options) {
                if (type === 'change') {
                    listeners.push(listener);
                }
            },

            removeEventListener: function(type, listener, options) {
                if (type === 'change') {
                    const idx = listeners.indexOf(listener);
                    if (idx > -1) listeners.splice(idx, 1);
                }
            },

            dispatchEvent: function(event) {
                listeners.forEach(function(l) {
                    try { l.call(this, event); } catch (e) {}
                }.bind(this));
                if (onchangeHandler) {
                    try { onchangeHandler.call(this, event); } catch (e) {}
                }
                return true;
            }
        };

        // Make it look like a PermissionStatus object
        Object.defineProperty(fakeStatus, Symbol.toStringTag, {
            value: 'PermissionStatus',
            configurable: true
        });

        return fakeStatus;
    }

    // Store original query method
    const originalQuery = navigator.permissions.query.bind(navigator.permissions);

    // Override permissions.query
    navigator.permissions.query = function(descriptor) {
        // Validate descriptor
        if (!descriptor || typeof descriptor !== 'object') {
            return Promise.reject(new TypeError('Invalid permission descriptor'));
        }

        const permissionName = descriptor.name;

        if (!permissionName) {
            return Promise.reject(new TypeError('Permission name is required'));
        }

        // Check if we have a configured state for this permission
        const configuredState = permissionStates[permissionName];

        if (configuredState) {
            // Return fake permission status
            return Promise.resolve(createFakePermissionStatus(permissionName, configuredState));
        }

        // For unknown permissions, try the original query
        // but catch errors for unsupported permissions
        return originalQuery(descriptor).catch(function(error) {
            // If the permission is not supported, return a default state
            if (error.name === 'TypeError' || error.message.includes('not supported')) {
                return createFakePermissionStatus(permissionName, 'prompt');
            }
            throw error;
        });
    };

    // Also override revoke if it exists (deprecated but might be checked)
    if (navigator.permissions.revoke) {
        const originalRevoke = navigator.permissions.revoke.bind(navigator.permissions);

        navigator.permissions.revoke = function(descriptor) {
            const permissionName = descriptor && descriptor.name;

            // If we're spoofing this permission, return a fake revoked status
            if (permissionName && permissionStates[permissionName]) {
                return Promise.resolve(createFakePermissionStatus(permissionName, 'prompt'));
            }

            return originalRevoke(descriptor);
        };
    }

    // Override request if it exists
    if (navigator.permissions.request) {
        const originalRequest = navigator.permissions.request.bind(navigator.permissions);

        navigator.permissions.request = function(descriptor) {
            const permissionName = descriptor && descriptor.name;

            // If we're spoofing this permission, return the configured state
            if (permissionName && permissionStates[permissionName]) {
                return Promise.resolve(createFakePermissionStatus(permissionName, permissionStates[permissionName]));
            }

            return originalRequest(descriptor);
        };
    }

    window.__sb_permissions_loaded = true;
})();
