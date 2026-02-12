// Battery Status API Spoofing
// Overrides navigator.getBattery() to prevent battery-based fingerprinting
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};
    const rng = window.__sb_rng;

    // Check if battery spoofing is enabled
    if (!config.battery_enabled) {
        return;
    }

    // Battery configuration
    const batteryConfig = {
        charging: config.battery_charging !== undefined ? config.battery_charging : true,
        chargingTime: config.battery_charging_time || 0,
        dischargingTime: config.battery_discharging_time || Infinity,
        level: config.battery_level !== undefined ? config.battery_level : 1.0
    };

    // Validate level is between 0 and 1
    if (batteryConfig.level < 0) batteryConfig.level = 0;
    if (batteryConfig.level > 1) batteryConfig.level = 1;

    // Round level to 2 decimal places (like real browsers)
    batteryConfig.level = Math.round(batteryConfig.level * 100) / 100;

    // Create a fake BatteryManager object
    const fakeBatteryManager = {
        charging: batteryConfig.charging,
        chargingTime: batteryConfig.chargingTime,
        dischargingTime: batteryConfig.dischargingTime,
        level: batteryConfig.level,

        // Event handlers (stored internally)
        _onchargingchange: null,
        _onchargingtimechange: null,
        _ondischargingtimechange: null,
        _onlevelchange: null,

        // Event listeners storage
        _listeners: {
            chargingchange: [],
            chargingtimechange: [],
            dischargingtimechange: [],
            levelchange: []
        },

        // Event handler getters/setters
        get onchargingchange() { return this._onchargingchange; },
        set onchargingchange(fn) { this._onchargingchange = fn; },

        get onchargingtimechange() { return this._onchargingtimechange; },
        set onchargingtimechange(fn) { this._onchargingtimechange = fn; },

        get ondischargingtimechange() { return this._ondischargingtimechange; },
        set ondischargingtimechange(fn) { this._ondischargingtimechange = fn; },

        get onlevelchange() { return this._onlevelchange; },
        set onlevelchange(fn) { this._onlevelchange = fn; },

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

    // Make it look like a BatteryManager
    Object.defineProperty(fakeBatteryManager, Symbol.toStringTag, {
        value: 'BatteryManager',
        configurable: true
    });

    // Freeze the object to prevent modifications that might reveal spoofing
    Object.freeze(fakeBatteryManager);

    // Override navigator.getBattery
    if (navigator.getBattery) {
        Navigator.prototype.getBattery = function() {
            return Promise.resolve(fakeBatteryManager);
        };

        // Also override on navigator instance
        navigator.getBattery = function() {
            return Promise.resolve(fakeBatteryManager);
        };
    }

    // Simulate battery level changes if randomization is enabled
    if (config.battery_randomize_on_session && rng) {
        // Randomly adjust battery level slightly over time
        // This makes the fingerprint less static
        setInterval(function() {
            // Small random fluctuation (like real battery)
            const fluctuation = (rng.random() - 0.5) * 0.01;
            let newLevel = batteryConfig.level + fluctuation;

            // Clamp to valid range
            if (newLevel < 0) newLevel = 0;
            if (newLevel > 1) newLevel = 1;

            // Only update if charging state allows
            if (batteryConfig.charging && newLevel > batteryConfig.level) {
                // Level can increase while charging
                batteryConfig.level = Math.round(newLevel * 100) / 100;
            } else if (!batteryConfig.charging && newLevel < batteryConfig.level) {
                // Level can decrease while discharging
                batteryConfig.level = Math.round(newLevel * 100) / 100;
            }
        }, 60000); // Every minute
    }

    window.__sb_battery_loaded = true;
})();
