// Network Information API Spoofing
// Overrides navigator.connection to prevent network-based fingerprinting
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};

    // Check if network info spoofing is enabled
    if (!config.network_info_enabled) {
        return;
    }

    // Network configuration
    const networkConfig = {
        effectiveType: config.network_effective_type || '4g',
        type: config.network_type || 'wifi',
        downlink: config.network_downlink !== undefined ? config.network_downlink : 10.0,
        downlinkMax: config.network_downlink_max || 100.0,
        rtt: config.network_rtt !== undefined ? config.network_rtt : 50,
        saveData: config.network_save_data || false
    };

    // Validate effectiveType
    const validEffectiveTypes = ['slow-2g', '2g', '3g', '4g'];
    if (validEffectiveTypes.indexOf(networkConfig.effectiveType) === -1) {
        networkConfig.effectiveType = '4g';
    }

    // Validate type
    const validTypes = ['bluetooth', 'cellular', 'ethernet', 'wifi', 'wimax', 'other', 'none', 'unknown'];
    if (validTypes.indexOf(networkConfig.type) === -1) {
        networkConfig.type = 'wifi';
    }

    // Create fake NetworkInformation object
    const fakeNetworkInfo = {
        // Effective connection type (4g, 3g, 2g, slow-2g)
        effectiveType: networkConfig.effectiveType,

        // Connection type
        type: networkConfig.type,

        // Downlink speed in Mbps
        downlink: networkConfig.downlink,

        // Maximum downlink speed (for cellular)
        downlinkMax: networkConfig.downlinkMax,

        // Round-trip time in milliseconds
        rtt: networkConfig.rtt,

        // Data saver mode
        saveData: networkConfig.saveData,

        // Event handlers
        _onchange: null,
        _ontypechange: null,

        get onchange() { return this._onchange; },
        set onchange(fn) { this._onchange = fn; },

        get ontypechange() { return this._ontypechange; },
        set ontypechange(fn) { this._ontypechange = fn; },

        // Event listener storage
        _listeners: {
            change: [],
            typechange: []
        },

        // EventTarget methods
        addEventListener: function(type, listener, options) {
            if (this._listeners[type]) {
                this._listeners[type].push(listener);
            }
        },

        removeEventListener: function(type, listener, options) {
            if (this._listeners[type]) {
                const index = this._listeners[type].indexOf(listener);
                if (index > -1) {
                    this._listeners[type].splice(index, 1);
                }
            }
        },

        dispatchEvent: function(event) {
            const type = event.type;
            if (this._listeners[type]) {
                this._listeners[type].forEach(function(listener) {
                    try {
                        listener.call(this, event);
                    } catch (e) {}
                }.bind(this));
            }
            return true;
        }
    };

    // Make it look like a NetworkInformation object
    Object.defineProperty(fakeNetworkInfo, Symbol.toStringTag, {
        value: 'NetworkInformation',
        configurable: true
    });

    // Override navigator.connection
    try {
        Object.defineProperty(Navigator.prototype, 'connection', {
            get: function() {
                return fakeNetworkInfo;
            },
            configurable: true,
            enumerable: true
        });
    } catch (e) {
        // Try on navigator instance
        try {
            Object.defineProperty(navigator, 'connection', {
                get: function() {
                    return fakeNetworkInfo;
                },
                configurable: true,
                enumerable: true
            });
        } catch (e2) {
            console.warn('[SuperBrowser] Failed to override navigator.connection');
        }
    }

    // Also override mozConnection and webkitConnection for older browsers
    try {
        Object.defineProperty(Navigator.prototype, 'mozConnection', {
            get: function() { return fakeNetworkInfo; },
            configurable: true,
            enumerable: true
        });
    } catch (e) {}

    try {
        Object.defineProperty(Navigator.prototype, 'webkitConnection', {
            get: function() { return fakeNetworkInfo; },
            configurable: true,
            enumerable: true
        });
    } catch (e) {}

    window.__sb_network_info_loaded = true;
})();
