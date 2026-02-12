// Media Codecs Fingerprint Control
// Overrides HTMLMediaElement.canPlayType() and MediaCapabilities.decodingInfo()
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};

    if (!config.media_codecs_enabled) {
        return;
    }

    // Codec support flags from config
    const codecSupport = {
        // Video codecs
        h264: config.codec_h264 !== false,
        h265: config.codec_h265 === true,
        vp8: config.codec_vp8 !== false,
        vp9: config.codec_vp9 !== false,
        av1: config.codec_av1 !== false,
        theora: config.codec_theora === true,
        // Audio codecs
        aac: config.codec_aac !== false,
        opus: config.codec_opus !== false,
        vorbis: config.codec_vorbis !== false,
        mp3: config.codec_mp3 !== false,
        flac: config.codec_flac !== false,
        ac3: config.codec_ac3 === true,
        eac3: config.codec_eac3 === true,
    };

    // Codec MIME type patterns
    const codecPatterns = {
        // H.264/AVC
        h264: [
            /^video\/mp4;\s*codecs="?avc1\./i,
            /^video\/mp4;\s*codecs="?avc3\./i,
            /^video\/webm;\s*codecs="?avc1\./i,
        ],
        // H.265/HEVC
        h265: [
            /^video\/mp4;\s*codecs="?hev1\./i,
            /^video\/mp4;\s*codecs="?hvc1\./i,
            /^video\/mp4;\s*codecs="?hevc/i,
        ],
        // VP8
        vp8: [
            /^video\/webm;\s*codecs="?vp8/i,
            /^video\/webm.*vp8/i,
        ],
        // VP9
        vp9: [
            /^video\/webm;\s*codecs="?vp9/i,
            /^video\/webm;\s*codecs="?vp09\./i,
            /^video\/mp4;\s*codecs="?vp09\./i,
        ],
        // AV1
        av1: [
            /^video\/mp4;\s*codecs="?av01\./i,
            /^video\/webm;\s*codecs="?av01\./i,
            /^video\/av1/i,
        ],
        // Theora
        theora: [
            /^video\/ogg;\s*codecs="?theora/i,
        ],
        // AAC
        aac: [
            /^audio\/mp4;\s*codecs="?mp4a\.40\./i,
            /^audio\/aac/i,
            /^audio\/aacp/i,
        ],
        // Opus
        opus: [
            /^audio\/webm;\s*codecs="?opus/i,
            /^audio\/ogg;\s*codecs="?opus/i,
            /^audio\/opus/i,
        ],
        // Vorbis
        vorbis: [
            /^audio\/webm;\s*codecs="?vorbis/i,
            /^audio\/ogg;\s*codecs="?vorbis/i,
        ],
        // MP3
        mp3: [
            /^audio\/mpeg/i,
            /^audio\/mp3/i,
        ],
        // FLAC
        flac: [
            /^audio\/flac/i,
            /^audio\/x-flac/i,
        ],
        // AC3/Dolby Digital
        ac3: [
            /^audio\/ac3/i,
            /^audio\/mp4;\s*codecs="?ac-3/i,
        ],
        // E-AC3/Dolby Digital Plus
        eac3: [
            /^audio\/eac3/i,
            /^audio\/mp4;\s*codecs="?ec-3/i,
        ],
    };

    // Determine if a MIME type matches a codec
    function getCodecFromMime(mimeType) {
        if (!mimeType) return null;

        const normalizedMime = mimeType.toLowerCase().trim();

        for (const [codec, patterns] of Object.entries(codecPatterns)) {
            for (const pattern of patterns) {
                if (pattern.test(normalizedMime)) {
                    return codec;
                }
            }
        }
        return null;
    }

    // Determine support level for a MIME type
    function getCanPlayTypeResult(mimeType) {
        if (!mimeType) return '';

        const codec = getCodecFromMime(mimeType);

        // If we can identify the codec, check our support config
        if (codec) {
            if (!codecSupport[codec]) {
                return '';
            }
            // Known supported codec - return 'probably' for complete MIME types
            if (mimeType.includes('codecs=')) {
                return 'probably';
            }
            return 'maybe';
        }

        // For basic container types without codec specification
        const normalizedMime = mimeType.toLowerCase().trim();

        // Video containers
        if (/^video\/mp4$/i.test(normalizedMime)) {
            return codecSupport.h264 ? 'maybe' : '';
        }
        if (/^video\/webm$/i.test(normalizedMime)) {
            return (codecSupport.vp8 || codecSupport.vp9) ? 'maybe' : '';
        }
        if (/^video\/ogg$/i.test(normalizedMime)) {
            return codecSupport.theora ? 'maybe' : '';
        }

        // Audio containers
        if (/^audio\/mp4$/i.test(normalizedMime)) {
            return codecSupport.aac ? 'maybe' : '';
        }
        if (/^audio\/webm$/i.test(normalizedMime)) {
            return (codecSupport.opus || codecSupport.vorbis) ? 'maybe' : '';
        }
        if (/^audio\/ogg$/i.test(normalizedMime)) {
            return (codecSupport.opus || codecSupport.vorbis) ? 'maybe' : '';
        }

        // Unknown type - don't interfere
        return undefined;
    }

    // =========================================================================
    // Override HTMLMediaElement.canPlayType()
    // =========================================================================

    const originalCanPlayType = HTMLMediaElement.prototype.canPlayType;

    HTMLMediaElement.prototype.canPlayType = function(mimeType) {
        const result = getCanPlayTypeResult(mimeType);

        // If we have a definitive result, return it
        if (result !== undefined) {
            return result;
        }

        // Otherwise, fall through to native implementation
        return originalCanPlayType.call(this, mimeType);
    };

    // =========================================================================
    // Override MediaSource.isTypeSupported() if available
    // =========================================================================

    if (typeof MediaSource !== 'undefined' && MediaSource.isTypeSupported) {
        const originalIsTypeSupported = MediaSource.isTypeSupported;

        MediaSource.isTypeSupported = function(mimeType) {
            const result = getCanPlayTypeResult(mimeType);

            // If we determined it's not supported, return false
            if (result === '') {
                return false;
            }

            // If we determined it's supported, return true
            if (result === 'probably' || result === 'maybe') {
                return true;
            }

            // Otherwise, fall through to native implementation
            return originalIsTypeSupported.call(this, mimeType);
        };
    }

    // =========================================================================
    // Override MediaCapabilities.decodingInfo()
    // =========================================================================

    if (typeof navigator !== 'undefined' && navigator.mediaCapabilities) {
        const originalDecodingInfo = navigator.mediaCapabilities.decodingInfo;

        navigator.mediaCapabilities.decodingInfo = function(configuration) {
            // Extract video and audio codecs from configuration
            let videoSupported = true;
            let audioSupported = true;

            if (configuration.video) {
                const videoCodec = getCodecFromMime(configuration.video.contentType);
                if (videoCodec && !codecSupport[videoCodec]) {
                    videoSupported = false;
                }
            }

            if (configuration.audio) {
                const audioCodec = getCodecFromMime(configuration.audio.contentType);
                if (audioCodec && !codecSupport[audioCodec]) {
                    audioSupported = false;
                }
            }

            // If any required codec is not supported, return unsupported result
            if (!videoSupported || !audioSupported) {
                return Promise.resolve({
                    supported: false,
                    smooth: false,
                    powerEfficient: false,
                });
            }

            // For supported codecs, call original and potentially modify result
            return originalDecodingInfo.call(this, configuration).then(result => {
                // If original says unsupported but we say supported, override
                // This handles cases where browser doesn't support but we want to fake it
                // For now, we trust the browser's assessment of smooth/powerEfficient
                return result;
            }).catch(() => {
                // On error, return basic supported result
                return {
                    supported: true,
                    smooth: true,
                    powerEfficient: true,
                };
            });
        };
    }

    // =========================================================================
    // Override MediaCapabilities.encodingInfo() if available
    // =========================================================================

    if (typeof navigator !== 'undefined' &&
        navigator.mediaCapabilities &&
        navigator.mediaCapabilities.encodingInfo) {

        const originalEncodingInfo = navigator.mediaCapabilities.encodingInfo;

        navigator.mediaCapabilities.encodingInfo = function(configuration) {
            // Similar logic to decodingInfo
            let videoSupported = true;
            let audioSupported = true;

            if (configuration.video) {
                const videoCodec = getCodecFromMime(configuration.video.contentType);
                if (videoCodec && !codecSupport[videoCodec]) {
                    videoSupported = false;
                }
            }

            if (configuration.audio) {
                const audioCodec = getCodecFromMime(configuration.audio.contentType);
                if (audioCodec && !codecSupport[audioCodec]) {
                    audioSupported = false;
                }
            }

            if (!videoSupported || !audioSupported) {
                return Promise.resolve({
                    supported: false,
                    smooth: false,
                    powerEfficient: false,
                });
            }

            return originalEncodingInfo.call(this, configuration);
        };
    }

    // Mark as loaded
    window.__sb_media_codecs_loaded = true;
})();
