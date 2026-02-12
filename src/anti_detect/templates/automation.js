// Automation Detection Masking
// Hides traces of Playwright, Puppeteer, Selenium, and other automation frameworks
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};

    // Check if automation masking is enabled
    if (!config.automation_masking_enabled) {
        return;
    }

    // =========================================================================
    // 1. Hide WebDriver Property
    // =========================================================================
    if (config.automation_hide_webdriver !== false) {
        // Try to delete the property first
        try {
            delete navigator.webdriver;
        } catch (e) {}

        try {
            delete Navigator.prototype.webdriver;
        } catch (e) {}

        // Override to return undefined (like a real browser)
        try {
            Object.defineProperty(Navigator.prototype, 'webdriver', {
                get: function() { return undefined; },
                configurable: true,
                enumerable: true
            });
        } catch (e) {}

        // Also try on navigator instance
        try {
            Object.defineProperty(navigator, 'webdriver', {
                get: function() { return undefined; },
                configurable: true,
                enumerable: true
            });
        } catch (e) {}
    }

    // =========================================================================
    // 2. Hide Chrome DevTools Protocol (CDP) Markers
    // =========================================================================
    if (config.automation_hide_chrome_cdc !== false) {
        // Remove cdc_ variables (ChromeDriver detection)
        const cdcProps = Object.getOwnPropertyNames(window).filter(function(prop) {
            return prop.startsWith('cdc_') || prop.startsWith('$cdc_');
        });
        cdcProps.forEach(function(prop) {
            try {
                delete window[prop];
            } catch (e) {}
        });

        // Remove document.cdc properties
        try {
            const docCdcProps = Object.getOwnPropertyNames(document).filter(function(prop) {
                return prop.startsWith('cdc_') || prop.startsWith('$cdc_');
            });
            docCdcProps.forEach(function(prop) {
                try {
                    delete document[prop];
                } catch (e) {}
            });
        } catch (e) {}
    }

    // =========================================================================
    // 3. Hide Selenium Markers
    // =========================================================================
    if (config.automation_hide_selenium !== false) {
        const seleniumProps = [
            '__selenium_unwrapped',
            '__webdriver_script_fn',
            '__driver_evaluate',
            '__webdriver_evaluate',
            '__selenium_evaluate',
            '__fxdriver_evaluate',
            '__driver_unwrapped',
            '__webdriver_unwrapped',
            '__fxdriver_unwrapped',
            '_Selenium_IDE_Recorder',
            '_selenium',
            'calledSelenium',
            '$chrome_asyncScriptInfo',
            '__$webdriverAsyncExecutor',
            'webdriver',
            '__webdriver_script_func',
            '__lastWatirAlert',
            '__lastWatirConfirm',
            '__lastWatirPrompt'
        ];

        seleniumProps.forEach(function(prop) {
            try {
                delete window[prop];
            } catch (e) {}
        });

        // Remove selenium from document
        try {
            delete document.__selenium_unwrapped;
            delete document.__webdriver_evaluate;
            delete document.__driver_evaluate;
        } catch (e) {}
    }

    // =========================================================================
    // 4. Hide Puppeteer Markers
    // =========================================================================
    if (config.automation_hide_puppeteer !== false) {
        const puppeteerProps = [
            '__puppeteer_evaluation_script__',
            '__pptr_evaluation_script_id__'
        ];

        puppeteerProps.forEach(function(prop) {
            try {
                delete window[prop];
            } catch (e) {}
        });
    }

    // =========================================================================
    // 5. Hide Playwright Markers
    // =========================================================================
    if (config.automation_hide_playwright !== false) {
        const playwrightProps = [
            '__playwright_evaluation_script__',
            '__pwInitScripts',
            '__playwright'
        ];

        playwrightProps.forEach(function(prop) {
            try {
                delete window[prop];
            } catch (e) {}
        });
    }

    // =========================================================================
    // 6. Fake Plugins Array (Chrome-like)
    // =========================================================================
    if (config.automation_fake_plugins !== false) {
        const pluginCount = config.automation_fake_plugins_count || 5;

        // Create fake plugin entries
        const fakePluginData = [
            { name: 'PDF Viewer', filename: 'internal-pdf-viewer', description: 'Portable Document Format' },
            { name: 'Chrome PDF Viewer', filename: 'internal-pdf-viewer', description: 'Portable Document Format' },
            { name: 'Chromium PDF Viewer', filename: 'internal-pdf-viewer', description: 'Portable Document Format' },
            { name: 'Microsoft Edge PDF Viewer', filename: 'internal-pdf-viewer', description: 'Portable Document Format' },
            { name: 'WebKit built-in PDF', filename: 'internal-pdf-viewer', description: 'Portable Document Format' }
        ];

        const fakePlugins = {
            length: Math.min(pluginCount, fakePluginData.length),
            item: function(index) {
                if (index >= 0 && index < this.length) {
                    return fakePluginData[index];
                }
                return null;
            },
            namedItem: function(name) {
                for (let i = 0; i < this.length; i++) {
                    if (fakePluginData[i].name === name) {
                        return fakePluginData[i];
                    }
                }
                return null;
            },
            refresh: function() {},
            [Symbol.iterator]: function* () {
                for (let i = 0; i < this.length; i++) {
                    yield fakePluginData[i];
                }
            }
        };

        // Add indexed access
        for (let i = 0; i < fakePlugins.length; i++) {
            fakePlugins[i] = fakePluginData[i];
        }

        try {
            Object.defineProperty(Navigator.prototype, 'plugins', {
                get: function() { return fakePlugins; },
                configurable: true,
                enumerable: true
            });
        } catch (e) {}
    }

    // =========================================================================
    // 7. Fake MimeTypes Array
    // =========================================================================
    if (config.automation_fake_mime_types !== false) {
        const fakeMimeTypeData = [
            { type: 'application/pdf', suffixes: 'pdf', description: 'Portable Document Format' },
            { type: 'text/pdf', suffixes: 'pdf', description: 'Portable Document Format' }
        ];

        const fakeMimeTypes = {
            length: fakeMimeTypeData.length,
            item: function(index) {
                return fakeMimeTypeData[index] || null;
            },
            namedItem: function(name) {
                for (let i = 0; i < fakeMimeTypeData.length; i++) {
                    if (fakeMimeTypeData[i].type === name) {
                        return fakeMimeTypeData[i];
                    }
                }
                return null;
            },
            [Symbol.iterator]: function* () {
                for (let i = 0; i < fakeMimeTypeData.length; i++) {
                    yield fakeMimeTypeData[i];
                }
            }
        };

        // Add indexed access
        for (let i = 0; i < fakeMimeTypes.length; i++) {
            fakeMimeTypes[i] = fakeMimeTypeData[i];
        }

        try {
            Object.defineProperty(Navigator.prototype, 'mimeTypes', {
                get: function() { return fakeMimeTypes; },
                configurable: true,
                enumerable: true
            });
        } catch (e) {}
    }

    // =========================================================================
    // 8. Fake chrome.runtime Object
    // =========================================================================
    if (config.automation_fake_chrome_runtime !== false) {
        if (typeof chrome === 'undefined') {
            window.chrome = {};
        }

        if (!chrome.runtime) {
            chrome.runtime = {
                connect: function() {
                    return {
                        onMessage: { addListener: function() {} },
                        onDisconnect: { addListener: function() {} },
                        postMessage: function() {},
                        disconnect: function() {}
                    };
                },
                sendMessage: function(message, callback) {
                    if (callback) callback(undefined);
                },
                onMessage: {
                    addListener: function() {},
                    removeListener: function() {},
                    hasListener: function() { return false; }
                },
                onConnect: {
                    addListener: function() {},
                    removeListener: function() {}
                },
                id: undefined,
                getManifest: function() { return undefined; },
                getURL: function(path) { return ''; }
            };
        }

        // Add chrome.csi (Chrome-specific timing)
        if (!chrome.csi) {
            chrome.csi = function() {
                return {
                    pageT: Date.now(),
                    startE: Date.now(),
                    onloadT: Date.now()
                };
            };
        }

        // Add chrome.loadTimes (deprecated but still checked)
        if (!chrome.loadTimes) {
            chrome.loadTimes = function() {
                return {
                    requestTime: Date.now() / 1000,
                    startLoadTime: Date.now() / 1000,
                    commitLoadTime: Date.now() / 1000,
                    finishDocumentLoadTime: Date.now() / 1000,
                    finishLoadTime: Date.now() / 1000,
                    firstPaintTime: Date.now() / 1000,
                    firstPaintAfterLoadTime: 0,
                    navigationType: 'Navigate',
                    wasFetchedViaSpdy: false,
                    wasNpnNegotiated: true,
                    npnNegotiatedProtocol: 'h2',
                    wasAlternateProtocolAvailable: false,
                    connectionInfo: 'h2'
                };
            };
        }
    }

    // =========================================================================
    // 9. Fake chrome.app Object
    // =========================================================================
    if (config.automation_fake_chrome_app !== false && typeof chrome !== 'undefined') {
        if (!chrome.app) {
            chrome.app = {
                isInstalled: false,
                InstallState: {
                    DISABLED: 'disabled',
                    INSTALLED: 'installed',
                    NOT_INSTALLED: 'not_installed'
                },
                RunningState: {
                    CANNOT_RUN: 'cannot_run',
                    READY_TO_RUN: 'ready_to_run',
                    RUNNING: 'running'
                },
                getDetails: function() { return null; },
                getIsInstalled: function() { return false; },
                runningState: function() { return 'cannot_run'; }
            };
        }
    }

    // =========================================================================
    // 10. Override Permissions API for Notifications
    // =========================================================================
    if (config.automation_notification_permission) {
        const permissionState = config.automation_notification_permission; // 'prompt', 'granted', 'denied'

        try {
            const originalQuery = navigator.permissions.query.bind(navigator.permissions);

            navigator.permissions.query = function(descriptor) {
                if (descriptor && descriptor.name === 'notifications') {
                    return Promise.resolve({
                        state: permissionState,
                        onchange: null,
                        addEventListener: function() {},
                        removeEventListener: function() {},
                        dispatchEvent: function() { return true; }
                    });
                }
                return originalQuery(descriptor);
            };
        } catch (e) {}
    }

    // =========================================================================
    // 11. Remove Automation-Related Error Stack Traces
    // =========================================================================
    // Modify Error.prototype.stack to remove automation framework traces
    try {
        const originalStackGetter = Object.getOwnPropertyDescriptor(Error.prototype, 'stack');
        if (originalStackGetter && originalStackGetter.get) {
            Object.defineProperty(Error.prototype, 'stack', {
                get: function() {
                    const stack = originalStackGetter.get.call(this);
                    if (typeof stack === 'string') {
                        // Remove common automation traces
                        return stack
                            .split('\n')
                            .filter(function(line) {
                                return !line.includes('puppeteer') &&
                                       !line.includes('playwright') &&
                                       !line.includes('selenium') &&
                                       !line.includes('webdriver') &&
                                       !line.includes('__puppeteer') &&
                                       !line.includes('__playwright');
                            })
                            .join('\n');
                    }
                    return stack;
                },
                configurable: true
            });
        }
    } catch (e) {}

    window.__sb_automation_masked = true;
})();
