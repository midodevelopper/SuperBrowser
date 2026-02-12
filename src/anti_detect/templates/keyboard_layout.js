// Keyboard Layout Spoofing
// Overrides navigator.keyboard.getLayoutMap()
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};

    if (!config.keyboard_layout_enabled) {
        return;
    }

    const layout = config.keyboard_layout || 'US';
    const language = config.keyboard_language || 'en';

    function buildLayoutMap() {
        const map = new Map();
        const letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
        for (let i = 0; i < letters.length; i++) {
            const letter = letters[i];
            map.set('Key' + letter, letter.toLowerCase());
        }
        for (let i = 0; i <= 9; i++) {
            map.set('Digit' + i, String(i));
        }
        map.set('Space', ' ');
        map.set('Minus', '-');
        map.set('Equal', '=');
        map.set('BracketLeft', '[');
        map.set('BracketRight', ']');
        map.set('Backslash', '\\');
        map.set('Semicolon', ';');
        map.set('Quote', "'");
        map.set('Comma', ',');
        map.set('Period', '.');
        map.set('Slash', '/');
        map.set('Backquote', '`');
        return map;
    }

    const layoutMap = buildLayoutMap();
    const existingKeyboard = navigator.keyboard || {};

    const getLayoutMap = function() {
        return Promise.resolve(layoutMap);
    };

    try {
        existingKeyboard.getLayoutMap = getLayoutMap;
        existingKeyboard.layout = layout;
        existingKeyboard.language = language;

        Object.defineProperty(navigator, 'keyboard', {
            get: function() {
                return existingKeyboard;
            },
            configurable: true,
            enumerable: true,
        });
    } catch (e) {
        // Ignore failures silently
    }

    window.__sb_keyboard_layout_loaded = true;
})();
