// Privacy/Incognito Mode Detection Bypass
// Prevents websites from detecting private browsing mode
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};

    // Check if privacy mode bypass is enabled
    if (!config.privacy_mode_enabled) {
        return;
    }

    // Configuration
    const privacyConfig = {
        hideReducedStorage: config.privacy_hide_reduced_storage !== false,
        fakeStorageEstimate: config.privacy_fake_storage_estimate !== false,
        fakeStorageQuota: config.privacy_fake_storage_quota || 10737418240, // 10GB
        fakeStorageUsage: config.privacy_fake_storage_usage || 0,
        normalizeIndexedDB: config.privacy_normalize_indexeddb !== false,
        normalizeServiceWorkers: config.privacy_normalize_service_workers !== false
    };

    // =========================================================================
    // 1. Override navigator.storage.estimate()
    // Incognito mode typically reports smaller storage quota
    // =========================================================================
    if (privacyConfig.fakeStorageEstimate && navigator.storage && navigator.storage.estimate) {
        const originalEstimate = navigator.storage.estimate.bind(navigator.storage);

        navigator.storage.estimate = function() {
            return Promise.resolve({
                quota: privacyConfig.fakeStorageQuota,
                usage: privacyConfig.fakeStorageUsage,
                usageDetails: {
                    indexedDB: 0,
                    caches: 0,
                    serviceWorkerRegistrations: 0
                }
            });
        };
    }

    // =========================================================================
    // 2. Override navigator.storage.persist()
    // Incognito mode usually returns false for persistence
    // =========================================================================
    if (navigator.storage && navigator.storage.persist) {
        const originalPersist = navigator.storage.persist.bind(navigator.storage);

        navigator.storage.persist = function() {
            // Return true to indicate persistence is possible (like normal mode)
            return Promise.resolve(true);
        };
    }

    // =========================================================================
    // 3. Override navigator.storage.persisted()
    // =========================================================================
    if (navigator.storage && navigator.storage.persisted) {
        navigator.storage.persisted = function() {
            return Promise.resolve(false); // Normal default is false until user grants
        };
    }

    // =========================================================================
    // 4. Normalize IndexedDB behavior
    // Some incognito detection uses IndexedDB quota limits
    // =========================================================================
    if (privacyConfig.normalizeIndexedDB && window.indexedDB) {
        // Store original open
        const originalOpen = indexedDB.open.bind(indexedDB);

        // Wrap to catch quota errors that might indicate incognito
        indexedDB.open = function(name, version) {
            const request = version !== undefined ?
                           originalOpen(name, version) :
                           originalOpen(name);

            // Don't modify behavior, just ensure errors aren't obviously incognito-related
            return request;
        };
    }

    // =========================================================================
    // 5. Normalize Service Worker behavior
    // =========================================================================
    if (privacyConfig.normalizeServiceWorkers && navigator.serviceWorker) {
        // Service Workers are typically available in incognito but with some differences
        // The main thing is to ensure getRegistrations doesn't fail unexpectedly
    }

    // =========================================================================
    // 6. Override FileSystem API (if available)
    // FileSystem API behavior differs in incognito mode
    // =========================================================================
    if (window.webkitRequestFileSystem || window.requestFileSystem) {
        const originalRequestFileSystem = window.webkitRequestFileSystem || window.requestFileSystem;

        const fakeRequestFileSystem = function(type, size, successCallback, errorCallback) {
            // Create a fake filesystem interface
            const fakeFilesystem = {
                name: 'temporary',
                root: {
                    isFile: false,
                    isDirectory: true,
                    name: '',
                    fullPath: '/',
                    filesystem: null, // Will be set below
                    getFile: function(path, options, successCallback, errorCallback) {
                        if (errorCallback) {
                            errorCallback(new DOMException('File not found', 'NotFoundError'));
                        }
                    },
                    getDirectory: function(path, options, successCallback, errorCallback) {
                        if (successCallback) {
                            successCallback(this);
                        }
                    },
                    createReader: function() {
                        return {
                            readEntries: function(successCallback) {
                                if (successCallback) successCallback([]);
                            }
                        };
                    },
                    toURL: function() {
                        return 'filesystem:' + window.location.origin + '/temporary/';
                    }
                }
            };

            fakeFilesystem.root.filesystem = fakeFilesystem;

            if (successCallback) {
                setTimeout(function() {
                    successCallback(fakeFilesystem);
                }, 0);
            }
        };

        if (window.webkitRequestFileSystem) {
            window.webkitRequestFileSystem = fakeRequestFileSystem;
        }
        if (window.requestFileSystem) {
            window.requestFileSystem = fakeRequestFileSystem;
        }
    }

    // =========================================================================
    // 7. Override Storage quota query (deprecated but still used for detection)
    // =========================================================================
    if (navigator.webkitTemporaryStorage) {
        navigator.webkitTemporaryStorage.queryUsageAndQuota = function(usageCallback, errorCallback) {
            if (usageCallback) {
                usageCallback(
                    privacyConfig.fakeStorageUsage,
                    privacyConfig.fakeStorageQuota
                );
            }
        };
    }

    if (navigator.webkitPersistentStorage) {
        navigator.webkitPersistentStorage.queryUsageAndQuota = function(usageCallback, errorCallback) {
            if (usageCallback) {
                usageCallback(
                    privacyConfig.fakeStorageUsage,
                    privacyConfig.fakeStorageQuota
                );
            }
        };
    }

    // =========================================================================
    // 8. Prevent detection via CSS :visited
    // Incognito mode clears history, so :visited never matches
    // This is hard to spoof, but we can try to normalize getComputedStyle behavior
    // =========================================================================
    // Note: Modern browsers already restrict :visited styling, so this is less critical

    // =========================================================================
    // 9. Handle cache-related detection
    // Some sites check if caches.open() works properly
    // =========================================================================
    if (window.caches) {
        const originalCachesOpen = window.caches.open.bind(window.caches);

        window.caches.open = function(cacheName) {
            return originalCachesOpen(cacheName).catch(function(error) {
                // If it fails (which might happen in incognito on some browsers),
                // try to return a mock cache object
                return {
                    match: function() { return Promise.resolve(undefined); },
                    matchAll: function() { return Promise.resolve([]); },
                    add: function() { return Promise.resolve(); },
                    addAll: function() { return Promise.resolve(); },
                    put: function() { return Promise.resolve(); },
                    delete: function() { return Promise.resolve(false); },
                    keys: function() { return Promise.resolve([]); }
                };
            });
        };
    }

    window.__sb_privacy_mode_loaded = true;
})();
