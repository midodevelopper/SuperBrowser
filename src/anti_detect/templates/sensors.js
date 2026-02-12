// Device Sensors Spoofing
// Overrides Accelerometer, Gyroscope, Magnetometer, and Device Motion/Orientation APIs
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};
    const rng = window.__sb_rng;

    // Check if sensors spoofing is enabled
    if (!config.sensors_enabled) {
        return;
    }

    // Helper: Add noise to sensor values
    function addNoise(value, amplitude) {
        if (!rng || !amplitude) return value;
        return value + (rng.random() - 0.5) * 2 * amplitude;
    }

    // =========================================================================
    // Accelerometer Configuration
    // =========================================================================
    const accelConfig = {
        enabled: config.accelerometer_enabled || false,
        x: config.accelerometer_x !== undefined ? config.accelerometer_x : 0,
        y: config.accelerometer_y !== undefined ? config.accelerometer_y : 9.8,
        z: config.accelerometer_z !== undefined ? config.accelerometer_z : 0,
        addNoise: config.accelerometer_noise !== false,
        noiseAmplitude: config.accelerometer_noise_amplitude || 0.1
    };

    // =========================================================================
    // Gyroscope Configuration
    // =========================================================================
    const gyroConfig = {
        enabled: config.gyroscope_enabled || false,
        x: config.gyroscope_x !== undefined ? config.gyroscope_x : 0,
        y: config.gyroscope_y !== undefined ? config.gyroscope_y : 0,
        z: config.gyroscope_z !== undefined ? config.gyroscope_z : 0,
        addNoise: config.gyroscope_noise !== false,
        noiseAmplitude: config.gyroscope_noise_amplitude || 0.01
    };

    // =========================================================================
    // Magnetometer Configuration
    // =========================================================================
    const magConfig = {
        enabled: config.magnetometer_enabled || false,
        x: config.magnetometer_x !== undefined ? config.magnetometer_x : 0,
        y: config.magnetometer_y !== undefined ? config.magnetometer_y : 0,
        z: config.magnetometer_z !== undefined ? config.magnetometer_z : -45
    };

    // =========================================================================
    // Override Accelerometer
    // =========================================================================
    if (window.Accelerometer) {
        if (!accelConfig.enabled) {
            // Block accelerometer access
            window.Accelerometer = function() {
                throw new DOMException(
                    'Accelerometer is not allowed by Permissions Policy',
                    'NotAllowedError'
                );
            };
        } else {
            // Create fake accelerometer
            const OriginalAccelerometer = window.Accelerometer;

            window.Accelerometer = function(options) {
                const sensor = this;
                let started = false;
                let intervalId = null;

                // Properties
                Object.defineProperties(this, {
                    x: {
                        get: function() {
                            const value = accelConfig.addNoise ?
                                addNoise(accelConfig.x, accelConfig.noiseAmplitude) :
                                accelConfig.x;
                            return value;
                        },
                        enumerable: true
                    },
                    y: {
                        get: function() {
                            const value = accelConfig.addNoise ?
                                addNoise(accelConfig.y, accelConfig.noiseAmplitude) :
                                accelConfig.y;
                            return value;
                        },
                        enumerable: true
                    },
                    z: {
                        get: function() {
                            const value = accelConfig.addNoise ?
                                addNoise(accelConfig.z, accelConfig.noiseAmplitude) :
                                accelConfig.z;
                            return value;
                        },
                        enumerable: true
                    },
                    activated: {
                        get: function() { return started; },
                        enumerable: true
                    },
                    hasReading: {
                        get: function() { return started; },
                        enumerable: true
                    },
                    timestamp: {
                        get: function() { return started ? performance.now() : null; },
                        enumerable: true
                    }
                });

                // Event handlers
                this.onreading = null;
                this.onactivate = null;
                this.onerror = null;
                this._listeners = { reading: [], activate: [], error: [] };

                this.addEventListener = function(type, listener) {
                    if (this._listeners[type]) {
                        this._listeners[type].push(listener);
                    }
                };

                this.removeEventListener = function(type, listener) {
                    if (this._listeners[type]) {
                        const idx = this._listeners[type].indexOf(listener);
                        if (idx > -1) this._listeners[type].splice(idx, 1);
                    }
                };

                this.start = function() {
                    if (started) return;
                    started = true;

                    // Fire activate event
                    const activateEvent = new Event('activate');
                    if (this.onactivate) this.onactivate(activateEvent);
                    this._listeners.activate.forEach(function(l) { l(activateEvent); });

                    // Fire reading events periodically
                    const frequency = (options && options.frequency) || 60;
                    const interval = 1000 / frequency;

                    intervalId = setInterval(function() {
                        const readingEvent = new Event('reading');
                        if (sensor.onreading) sensor.onreading(readingEvent);
                        sensor._listeners.reading.forEach(function(l) { l(readingEvent); });
                    }, interval);
                };

                this.stop = function() {
                    if (!started) return;
                    started = false;
                    if (intervalId) {
                        clearInterval(intervalId);
                        intervalId = null;
                    }
                };
            };

            window.Accelerometer.prototype = Object.create(EventTarget.prototype);
        }
    }

    // =========================================================================
    // Override Gyroscope
    // =========================================================================
    if (window.Gyroscope) {
        if (!gyroConfig.enabled) {
            window.Gyroscope = function() {
                throw new DOMException(
                    'Gyroscope is not allowed by Permissions Policy',
                    'NotAllowedError'
                );
            };
        } else {
            window.Gyroscope = function(options) {
                const sensor = this;
                let started = false;
                let intervalId = null;

                Object.defineProperties(this, {
                    x: {
                        get: function() {
                            return gyroConfig.addNoise ?
                                addNoise(gyroConfig.x, gyroConfig.noiseAmplitude) :
                                gyroConfig.x;
                        },
                        enumerable: true
                    },
                    y: {
                        get: function() {
                            return gyroConfig.addNoise ?
                                addNoise(gyroConfig.y, gyroConfig.noiseAmplitude) :
                                gyroConfig.y;
                        },
                        enumerable: true
                    },
                    z: {
                        get: function() {
                            return gyroConfig.addNoise ?
                                addNoise(gyroConfig.z, gyroConfig.noiseAmplitude) :
                                gyroConfig.z;
                        },
                        enumerable: true
                    },
                    activated: { get: function() { return started; }, enumerable: true },
                    hasReading: { get: function() { return started; }, enumerable: true },
                    timestamp: { get: function() { return started ? performance.now() : null; }, enumerable: true }
                });

                this.onreading = null;
                this.onactivate = null;
                this.onerror = null;
                this._listeners = { reading: [], activate: [], error: [] };

                this.addEventListener = function(type, listener) {
                    if (this._listeners[type]) this._listeners[type].push(listener);
                };
                this.removeEventListener = function(type, listener) {
                    if (this._listeners[type]) {
                        const idx = this._listeners[type].indexOf(listener);
                        if (idx > -1) this._listeners[type].splice(idx, 1);
                    }
                };

                this.start = function() {
                    if (started) return;
                    started = true;
                    const activateEvent = new Event('activate');
                    if (this.onactivate) this.onactivate(activateEvent);
                    this._listeners.activate.forEach(function(l) { l(activateEvent); });

                    const frequency = (options && options.frequency) || 60;
                    intervalId = setInterval(function() {
                        const readingEvent = new Event('reading');
                        if (sensor.onreading) sensor.onreading(readingEvent);
                        sensor._listeners.reading.forEach(function(l) { l(readingEvent); });
                    }, 1000 / frequency);
                };

                this.stop = function() {
                    if (!started) return;
                    started = false;
                    if (intervalId) clearInterval(intervalId);
                };
            };

            window.Gyroscope.prototype = Object.create(EventTarget.prototype);
        }
    }

    // =========================================================================
    // Override Magnetometer
    // =========================================================================
    if (window.Magnetometer) {
        if (!magConfig.enabled) {
            window.Magnetometer = function() {
                throw new DOMException(
                    'Magnetometer is not allowed by Permissions Policy',
                    'NotAllowedError'
                );
            };
        }
        // Similar implementation as Accelerometer if enabled
    }

    // =========================================================================
    // Override DeviceMotionEvent
    // =========================================================================
    if (!config.device_motion_enabled) {
        // Block device motion events
        const originalAddEventListener = EventTarget.prototype.addEventListener;

        EventTarget.prototype.addEventListener = function(type, listener, options) {
            if (type === 'devicemotion') {
                // Silently ignore
                return;
            }
            return originalAddEventListener.call(this, type, listener, options);
        };
    } else if (window.DeviceMotionEvent) {
        // Provide fake device motion events
        const originalAddEventListener = EventTarget.prototype.addEventListener;
        const deviceMotionListeners = [];

        EventTarget.prototype.addEventListener = function(type, listener, options) {
            if (type === 'devicemotion' && this === window) {
                deviceMotionListeners.push(listener);

                // Start sending fake events if this is the first listener
                if (deviceMotionListeners.length === 1) {
                    setInterval(function() {
                        const event = new DeviceMotionEvent('devicemotion', {
                            acceleration: {
                                x: accelConfig.addNoise ? addNoise(0, 0.1) : 0,
                                y: accelConfig.addNoise ? addNoise(0, 0.1) : 0,
                                z: accelConfig.addNoise ? addNoise(0, 0.1) : 0
                            },
                            accelerationIncludingGravity: {
                                x: accelConfig.addNoise ? addNoise(accelConfig.x, accelConfig.noiseAmplitude) : accelConfig.x,
                                y: accelConfig.addNoise ? addNoise(accelConfig.y, accelConfig.noiseAmplitude) : accelConfig.y,
                                z: accelConfig.addNoise ? addNoise(accelConfig.z, accelConfig.noiseAmplitude) : accelConfig.z
                            },
                            rotationRate: {
                                alpha: gyroConfig.addNoise ? addNoise(gyroConfig.z, gyroConfig.noiseAmplitude) : gyroConfig.z,
                                beta: gyroConfig.addNoise ? addNoise(gyroConfig.x, gyroConfig.noiseAmplitude) : gyroConfig.x,
                                gamma: gyroConfig.addNoise ? addNoise(gyroConfig.y, gyroConfig.noiseAmplitude) : gyroConfig.y
                            },
                            interval: 16
                        });

                        deviceMotionListeners.forEach(function(l) {
                            try { l(event); } catch (e) {}
                        });
                    }, 16); // ~60fps
                }
                return;
            }
            return originalAddEventListener.call(this, type, listener, options);
        };
    }

    // =========================================================================
    // Override DeviceOrientationEvent
    // =========================================================================
    if (!config.device_orientation_enabled) {
        const originalAddEventListener2 = EventTarget.prototype.addEventListener;

        // Note: We already overrode addEventListener above, so we need to chain
        const currentAddEventListener = EventTarget.prototype.addEventListener;

        EventTarget.prototype.addEventListener = function(type, listener, options) {
            if (type === 'deviceorientation' || type === 'deviceorientationabsolute') {
                return; // Silently ignore
            }
            return currentAddEventListener.call(this, type, listener, options);
        };
    }

    window.__sb_sensors_loaded = true;
})();
