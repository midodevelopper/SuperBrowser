-- 0022_add_advanced_features.sql
-- UP migration: Add tables for advanced anti-detection features
-- Includes: TLS presets, Client Hints, WebGPU, Speech Voices, Media Codecs,
--           Real Fingerprints, Cookie Robot, and Synchronizer

PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

-- ============================================================================
-- TLS FINGERPRINT PRESETS
-- Stores JA3/JA4 and HTTP/2 fingerprints for different browsers/OS
-- ============================================================================
CREATE TABLE IF NOT EXISTS tls_fingerprint_presets (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    browser_type TEXT NOT NULL,              -- chrome, firefox, safari, edge
    browser_version TEXT,
    os_type TEXT NOT NULL,                   -- windows, macos, linux, android, ios
    ja3_string TEXT NOT NULL,
    ja4_string TEXT,
    http2_fingerprint TEXT,
    cipher_suites TEXT,                      -- JSON array
    extensions TEXT,                         -- JSON array
    is_default BOOLEAN DEFAULT FALSE,
    created_at INTEGER DEFAULT (strftime('%s', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_tls_presets_browser ON tls_fingerprint_presets(browser_type, os_type);
CREATE INDEX IF NOT EXISTS idx_tls_presets_default ON tls_fingerprint_presets(is_default);

-- ============================================================================
-- CLIENT HINTS PRESETS
-- SEC-CH-UA header values for different browsers/OS
-- ============================================================================
CREATE TABLE IF NOT EXISTS client_hints_presets (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    browser_type TEXT NOT NULL,
    browser_version TEXT NOT NULL,
    os_type TEXT NOT NULL,
    sec_ch_ua TEXT NOT NULL,
    sec_ch_ua_mobile BOOLEAN NOT NULL,
    sec_ch_ua_platform TEXT NOT NULL,
    sec_ch_ua_platform_version TEXT,
    sec_ch_ua_arch TEXT,
    sec_ch_ua_bitness TEXT,
    sec_ch_ua_model TEXT,
    sec_ch_ua_full_version_list TEXT,
    is_default BOOLEAN DEFAULT FALSE,
    created_at INTEGER DEFAULT (strftime('%s', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_client_hints_browser ON client_hints_presets(browser_type, os_type);
CREATE INDEX IF NOT EXISTS idx_client_hints_default ON client_hints_presets(is_default);

-- ============================================================================
-- WEBGPU PRESETS
-- GPU vendor, device, features, and limits
-- ============================================================================
CREATE TABLE IF NOT EXISTS webgpu_presets (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    vendor_id TEXT NOT NULL,
    device_id TEXT NOT NULL,
    vendor TEXT NOT NULL,
    architecture TEXT,
    gpu_description TEXT,
    features TEXT NOT NULL,                  -- JSON array
    limits TEXT NOT NULL,                    -- JSON object
    is_default BOOLEAN DEFAULT FALSE,
    created_at INTEGER DEFAULT (strftime('%s', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_webgpu_vendor ON webgpu_presets(vendor);
CREATE INDEX IF NOT EXISTS idx_webgpu_default ON webgpu_presets(is_default);

-- ============================================================================
-- SPEECH VOICES PRESETS
-- Speech synthesis voices by OS and locale
-- ============================================================================
CREATE TABLE IF NOT EXISTS speech_voices_presets (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    os_type TEXT NOT NULL,
    locale TEXT NOT NULL,
    voices TEXT NOT NULL,                    -- JSON array
    is_default BOOLEAN DEFAULT FALSE,
    created_at INTEGER DEFAULT (strftime('%s', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_speech_voices_os ON speech_voices_presets(os_type, locale);
CREATE INDEX IF NOT EXISTS idx_speech_voices_default ON speech_voices_presets(is_default);

-- ============================================================================
-- MEDIA CODECS PRESETS
-- Video/audio codec support by browser/OS
-- ============================================================================
CREATE TABLE IF NOT EXISTS media_codecs_presets (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    browser_type TEXT NOT NULL,
    os_type TEXT NOT NULL,
    video_codecs TEXT NOT NULL,              -- JSON array
    audio_codecs TEXT NOT NULL,              -- JSON array
    h265_supported BOOLEAN,
    av1_supported BOOLEAN,
    is_default BOOLEAN DEFAULT FALSE,
    created_at INTEGER DEFAULT (strftime('%s', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_media_codecs_browser ON media_codecs_presets(browser_type, os_type);
CREATE INDEX IF NOT EXISTS idx_media_codecs_default ON media_codecs_presets(is_default);

-- ============================================================================
-- REAL FINGERPRINT DATABASE
-- Imported real device fingerprints for high-fidelity spoofing
-- ============================================================================
CREATE TABLE IF NOT EXISTS real_fingerprints (
    id TEXT PRIMARY KEY,
    name TEXT,
    platform TEXT NOT NULL,
    browser TEXT NOT NULL,
    browser_version TEXT,
    os_version TEXT,
    location_hint TEXT,
    fingerprint_json TEXT NOT NULL,          -- Complete fingerprint data
    canvas_hash TEXT,
    webgl_hash TEXT,
    audio_hash TEXT,
    fonts_hash TEXT,
    is_exclusive BOOLEAN DEFAULT FALSE,      -- Can only be used by one profile
    reserved_by_profile_id TEXT,
    usage_count INTEGER DEFAULT 0,
    source TEXT,                             -- Where fingerprint came from
    created_at INTEGER DEFAULT (strftime('%s', 'now')),
    FOREIGN KEY(reserved_by_profile_id) REFERENCES profiles(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_real_fp_platform ON real_fingerprints(platform, browser);
CREATE INDEX IF NOT EXISTS idx_real_fp_reserved ON real_fingerprints(reserved_by_profile_id);
CREATE INDEX IF NOT EXISTS idx_real_fp_exclusive ON real_fingerprints(is_exclusive);

-- ============================================================================
-- COOKIE ROBOT SITES
-- Sites to visit for profile warming
-- ============================================================================
CREATE TABLE IF NOT EXISTS cookie_robot_sites (
    id TEXT PRIMARY KEY,
    url TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    category TEXT,                           -- search, social, shopping, video, news, etc.
    warm_duration_seconds INTEGER DEFAULT 30,
    scroll_behavior TEXT DEFAULT 'medium',   -- none, light, medium, heavy
    click_elements TEXT,                     -- JSON array of CSS selectors to click
    actions TEXT,                            -- JSON array of custom actions
    enabled BOOLEAN DEFAULT TRUE,
    is_default BOOLEAN DEFAULT TRUE,
    created_at INTEGER DEFAULT (strftime('%s', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_cookie_robot_sites_category ON cookie_robot_sites(category);
CREATE INDEX IF NOT EXISTS idx_cookie_robot_sites_enabled ON cookie_robot_sites(enabled);

-- ============================================================================
-- COOKIE ROBOT RUNS
-- History of profile warming runs
-- ============================================================================
CREATE TABLE IF NOT EXISTS cookie_robot_runs (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    status TEXT NOT NULL,                    -- pending, running, completed, failed, cancelled
    sites_total INTEGER DEFAULT 0,
    sites_visited INTEGER DEFAULT 0,
    sites_failed INTEGER DEFAULT 0,
    cookies_collected INTEGER DEFAULT 0,
    localstorage_items INTEGER DEFAULT 0,
    started_at INTEGER,
    completed_at INTEGER,
    duration_seconds INTEGER,
    error_message TEXT,
    log TEXT,                                -- JSON array of log entries
    created_at INTEGER DEFAULT (strftime('%s', 'now')),
    FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_cookie_robot_runs_profile ON cookie_robot_runs(profile_id);
CREATE INDEX IF NOT EXISTS idx_cookie_robot_runs_status ON cookie_robot_runs(status);
CREATE INDEX IF NOT EXISTS idx_cookie_robot_runs_created ON cookie_robot_runs(created_at DESC);

-- ============================================================================
-- SYNCHRONIZER SESSIONS
-- Multi-profile synchronization sessions
-- ============================================================================
CREATE TABLE IF NOT EXISTS synchronizer_sessions (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    master_profile_id TEXT NOT NULL,
    follower_profile_ids TEXT NOT NULL,      -- JSON array of profile IDs
    mirror_mouse BOOLEAN DEFAULT TRUE,
    mirror_keyboard BOOLEAN DEFAULT TRUE,
    mirror_scroll BOOLEAN DEFAULT TRUE,
    mirror_navigation BOOLEAN DEFAULT TRUE,
    delay_variance_ms INTEGER DEFAULT 100,   -- Random delay variance
    status TEXT DEFAULT 'inactive',          -- inactive, active, paused
    last_active_at INTEGER,
    created_at INTEGER DEFAULT (strftime('%s', 'now')),
    FOREIGN KEY(master_profile_id) REFERENCES profiles(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sync_sessions_master ON synchronizer_sessions(master_profile_id);
CREATE INDEX IF NOT EXISTS idx_sync_sessions_status ON synchronizer_sessions(status);

-- ============================================================================
-- INSERT DEFAULT TLS PRESETS
-- ============================================================================
INSERT INTO tls_fingerprint_presets (id, name, description, browser_type, browser_version, os_type, ja3_string, ja4_string, http2_fingerprint, is_default) VALUES
('tls-chrome-win-131', 'Chrome 131 Windows', 'Google Chrome 131 on Windows 10/11', 'chrome', '131', 'windows',
 '771,4865-4867-4866-49195-49199-52393-52392-49196-49200-49162-49161-49171-49172-156-157-47-53,0-23-65281-10-11-35-16-5-51-43-13-45-28-21,29-23-24-25-256-257,0',
 't13d1517h2_8daaf6152771_b0da82dd1658',
 '1:65536;2:0;3:1000;4:6291456;6:262144|15663105|0|m,a,s,p', TRUE),

('tls-chrome-mac-131', 'Chrome 131 macOS', 'Google Chrome 131 on macOS', 'chrome', '131', 'macos',
 '771,4865-4867-4866-49195-49199-52393-52392-49196-49200-49162-49161-49171-49172-156-157-47-53,0-23-65281-10-11-35-16-5-51-43-13-45-28-21,29-23-24-25-256-257,0',
 't13d1517h2_8daaf6152771_b0da82dd1658',
 '1:65536;2:0;3:1000;4:6291456;6:262144|15663105|0|m,a,s,p', FALSE),

('tls-chrome-android-131', 'Chrome 131 Android', 'Google Chrome 131 on Android', 'chrome', '131', 'android',
 '771,4865-4867-4866-49195-49199-52393-52392-49196-49200-49162-49161-49171-49172-156-157-47-53,0-23-65281-10-11-35-16-5-51-43-13-45-28-21,29-23-24-25-256-257,0',
 't13d1517h2_8daaf6152771_e5627efa2ab1',
 '1:65536;2:0;3:1000;4:6291456;6:262144|15663105|0|m,a,s,p', FALSE),

('tls-firefox-win-122', 'Firefox 122 Windows', 'Mozilla Firefox 122 on Windows', 'firefox', '122', 'windows',
 '771,4865-4867-4866-49195-49199-52393-52392-49196-49200-49162-49161-49171-49172-156-157-47-53,0-23-65281-10-11-35-16-5-34-51-43-13-45-28-21,29-23-24-25-256-257,0',
 't13d1516h2_firefox',
 '1:65536;4:131072;5:16384|12517377|0|m,p,a,s', FALSE),

('tls-firefox-mac-122', 'Firefox 122 macOS', 'Mozilla Firefox 122 on macOS', 'firefox', '122', 'macos',
 '771,4865-4867-4866-49195-49199-52393-52392-49196-49200-49162-49161-49171-49172-156-157-47-53,0-23-65281-10-11-35-16-5-34-51-43-13-45-28-21,29-23-24-25-256-257,0',
 't13d1516h2_firefox',
 '1:65536;4:131072;5:16384|12517377|0|m,p,a,s', FALSE),

('tls-safari-mac-17', 'Safari 17 macOS', 'Apple Safari 17 on macOS', 'safari', '17', 'macos',
 '771,4865-4866-4867-49196-49195-52393-49200-49199-52392-49188-49187-49162-49161-49192-49191-49172-49171-157-156-61-60-53-47-255,0-23-65281-10-11-16-5-13-18-51-45-43-27-21,29-23-24-25,0',
 't13d1516h2_safari',
 '1:65536;3:1000;4:6291456|15663105|0|m,s,a,p', FALSE),

('tls-edge-win-131', 'Edge 131 Windows', 'Microsoft Edge 131 on Windows', 'edge', '131', 'windows',
 '771,4865-4867-4866-49195-49199-52393-52392-49196-49200-49162-49161-49171-49172-156-157-47-53,0-23-65281-10-11-35-16-5-51-43-13-45-28-21,29-23-24-25-256-257,0',
 't13d1517h2_8daaf6152771_b0da82dd1658',
 '1:65536;2:0;3:1000;4:6291456;6:262144|15663105|0|m,a,s,p', FALSE);

-- ============================================================================
-- INSERT DEFAULT CLIENT HINTS PRESETS
-- ============================================================================
INSERT INTO client_hints_presets (id, name, description, browser_type, browser_version, os_type, sec_ch_ua, sec_ch_ua_mobile, sec_ch_ua_platform, sec_ch_ua_platform_version, sec_ch_ua_arch, sec_ch_ua_bitness, is_default) VALUES
('ch-chrome-win-131', 'Chrome 131 Windows', 'Chrome 131 on Windows 10/11', 'chrome', '131', 'windows',
 '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
 FALSE, 'Windows', '15.0.0', 'x86', '64', TRUE),

('ch-chrome-mac-131', 'Chrome 131 macOS', 'Chrome 131 on macOS Sonoma', 'chrome', '131', 'macos',
 '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
 FALSE, 'macOS', '14.2.1', 'arm', '64', FALSE),

('ch-chrome-mac-intel-131', 'Chrome 131 macOS Intel', 'Chrome 131 on macOS Intel', 'chrome', '131', 'macos',
 '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
 FALSE, 'macOS', '14.2.1', 'x86', '64', FALSE),

('ch-chrome-android-131', 'Chrome 131 Android', 'Chrome 131 on Android 14', 'chrome', '131', 'android',
 '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
 TRUE, 'Android', '14', 'arm', '64', FALSE),

('ch-chrome-linux-131', 'Chrome 131 Linux', 'Chrome 131 on Linux', 'chrome', '131', 'linux',
 '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
 FALSE, 'Linux', '6.5.0', 'x86', '64', FALSE),

('ch-edge-win-131', 'Edge 131 Windows', 'Microsoft Edge 131 on Windows', 'edge', '131', 'windows',
 '"Microsoft Edge";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
 FALSE, 'Windows', '15.0.0', 'x86', '64', FALSE),

('ch-firefox-win-122', 'Firefox 122 Windows', 'Firefox 122 on Windows (limited CH)', 'firefox', '122', 'windows',
 '"Not A(Brand";v="99", "Firefox";v="122"',
 FALSE, 'Windows', '', '', '', FALSE);

-- ============================================================================
-- INSERT DEFAULT WEBGPU PRESETS
-- ============================================================================
INSERT INTO webgpu_presets (id, name, description, vendor_id, device_id, vendor, architecture, gpu_description, features, limits, is_default) VALUES
('webgpu-nvidia-rtx4090', 'NVIDIA RTX 4090', 'High-end NVIDIA Ada Lovelace GPU', '0x10de', '0x2684', 'NVIDIA Corporation', 'Ada Lovelace', 'NVIDIA GeForce RTX 4090',
 '["depth-clip-control","depth32float-stencil8","texture-compression-bc","texture-compression-etc2","texture-compression-astc","timestamp-query","indirect-first-instance","shader-f16","rg11b10ufloat-renderable","bgra8unorm-storage","float32-filterable"]',
 '{"maxTextureDimension1D":16384,"maxTextureDimension2D":16384,"maxTextureDimension3D":2048,"maxTextureArrayLayers":2048,"maxBindGroups":4,"maxBindingsPerBindGroup":1000,"maxDynamicUniformBuffersPerPipelineLayout":10,"maxDynamicStorageBuffersPerPipelineLayout":8,"maxSampledTexturesPerShaderStage":16,"maxSamplersPerShaderStage":16,"maxStorageBuffersPerShaderStage":10,"maxStorageTexturesPerShaderStage":8,"maxUniformBuffersPerShaderStage":12,"maxUniformBufferBindingSize":65536,"maxStorageBufferBindingSize":4294967292,"maxVertexBuffers":8,"maxBufferSize":4294967296,"maxVertexAttributes":16,"maxVertexBufferArrayStride":2048,"maxInterStageShaderComponents":120,"maxColorAttachments":8,"maxColorAttachmentBytesPerSample":32,"maxComputeWorkgroupStorageSize":32768,"maxComputeInvocationsPerWorkgroup":1024,"maxComputeWorkgroupSizeX":1024,"maxComputeWorkgroupSizeY":1024,"maxComputeWorkgroupSizeZ":64,"maxComputeWorkgroupsPerDimension":65535}', TRUE),

('webgpu-nvidia-rtx3060', 'NVIDIA RTX 3060', 'Mid-range NVIDIA Ampere GPU', '0x10de', '0x2484', 'NVIDIA Corporation', 'Ampere', 'NVIDIA GeForce RTX 3060',
 '["depth-clip-control","depth32float-stencil8","texture-compression-bc","timestamp-query","indirect-first-instance"]',
 '{"maxTextureDimension1D":16384,"maxTextureDimension2D":16384,"maxTextureDimension3D":2048,"maxTextureArrayLayers":2048,"maxBindGroups":4,"maxBindingsPerBindGroup":1000,"maxDynamicUniformBuffersPerPipelineLayout":10,"maxDynamicStorageBuffersPerPipelineLayout":8,"maxSampledTexturesPerShaderStage":16,"maxSamplersPerShaderStage":16,"maxStorageBuffersPerShaderStage":10,"maxStorageTexturesPerShaderStage":8,"maxUniformBuffersPerShaderStage":12,"maxUniformBufferBindingSize":65536,"maxStorageBufferBindingSize":2147483644,"maxVertexBuffers":8,"maxBufferSize":2147483648,"maxVertexAttributes":16,"maxVertexBufferArrayStride":2048,"maxInterStageShaderComponents":120,"maxColorAttachments":8,"maxColorAttachmentBytesPerSample":32}', FALSE),

('webgpu-nvidia-gtx1650', 'NVIDIA GTX 1650', 'Entry-level NVIDIA Turing GPU', '0x10de', '0x1f82', 'NVIDIA Corporation', 'Turing', 'NVIDIA GeForce GTX 1650',
 '["depth-clip-control","depth32float-stencil8","texture-compression-bc","timestamp-query"]',
 '{"maxTextureDimension1D":16384,"maxTextureDimension2D":16384,"maxTextureDimension3D":2048,"maxTextureArrayLayers":2048,"maxBindGroups":4,"maxBindingsPerBindGroup":640,"maxDynamicUniformBuffersPerPipelineLayout":8,"maxDynamicStorageBuffersPerPipelineLayout":4,"maxSampledTexturesPerShaderStage":16,"maxSamplersPerShaderStage":16,"maxStorageBuffersPerShaderStage":8,"maxStorageTexturesPerShaderStage":4,"maxUniformBuffersPerShaderStage":12,"maxUniformBufferBindingSize":65536,"maxStorageBufferBindingSize":1073741824,"maxVertexBuffers":8,"maxBufferSize":1073741824,"maxVertexAttributes":16,"maxVertexBufferArrayStride":2048}', FALSE),

('webgpu-amd-rx6800', 'AMD RX 6800', 'AMD RDNA 2 GPU', '0x1002', '0x73bf', 'AMD', 'RDNA 2', 'AMD Radeon RX 6800',
 '["depth-clip-control","depth32float-stencil8","texture-compression-bc","timestamp-query","indirect-first-instance"]',
 '{"maxTextureDimension1D":16384,"maxTextureDimension2D":16384,"maxTextureDimension3D":2048,"maxTextureArrayLayers":2048,"maxBindGroups":4,"maxBindingsPerBindGroup":1000,"maxDynamicUniformBuffersPerPipelineLayout":10,"maxDynamicStorageBuffersPerPipelineLayout":8,"maxSampledTexturesPerShaderStage":16,"maxSamplersPerShaderStage":16,"maxStorageBuffersPerShaderStage":10,"maxStorageTexturesPerShaderStage":8,"maxUniformBuffersPerShaderStage":12}', FALSE),

('webgpu-intel-uhd630', 'Intel UHD 630', 'Intel integrated graphics', '0x8086', '0x3e92', 'Intel Inc.', 'Coffee Lake', 'Intel(R) UHD Graphics 630',
 '["depth-clip-control","depth32float-stencil8","texture-compression-bc"]',
 '{"maxTextureDimension1D":8192,"maxTextureDimension2D":8192,"maxTextureDimension3D":2048,"maxTextureArrayLayers":2048,"maxBindGroups":4,"maxBindingsPerBindGroup":640,"maxDynamicUniformBuffersPerPipelineLayout":8,"maxDynamicStorageBuffersPerPipelineLayout":4,"maxSampledTexturesPerShaderStage":16,"maxSamplersPerShaderStage":16,"maxStorageBuffersPerShaderStage":8,"maxStorageTexturesPerShaderStage":4,"maxUniformBuffersPerShaderStage":12}', FALSE),

('webgpu-intel-iris-xe', 'Intel Iris Xe', 'Intel Iris Xe integrated graphics', '0x8086', '0x9a49', 'Intel Inc.', 'Tiger Lake', 'Intel(R) Iris(R) Xe Graphics',
 '["depth-clip-control","depth32float-stencil8","texture-compression-bc","timestamp-query"]',
 '{"maxTextureDimension1D":16384,"maxTextureDimension2D":16384,"maxTextureDimension3D":2048,"maxTextureArrayLayers":2048,"maxBindGroups":4,"maxBindingsPerBindGroup":1000,"maxSampledTexturesPerShaderStage":16,"maxSamplersPerShaderStage":16,"maxStorageBuffersPerShaderStage":10}', FALSE),

('webgpu-apple-m1', 'Apple M1', 'Apple Silicon M1 GPU', '0x106b', '0x0001', 'Apple', 'Apple GPU', 'Apple M1',
 '["depth-clip-control","depth32float-stencil8","texture-compression-bc","texture-compression-etc2","texture-compression-astc","timestamp-query","indirect-first-instance","shader-f16"]',
 '{"maxTextureDimension1D":16384,"maxTextureDimension2D":16384,"maxTextureDimension3D":2048,"maxTextureArrayLayers":2048,"maxBindGroups":4,"maxBindingsPerBindGroup":500000,"maxSampledTexturesPerShaderStage":128,"maxSamplersPerShaderStage":16,"maxStorageBuffersPerShaderStage":31}', FALSE),

('webgpu-apple-m3', 'Apple M3', 'Apple Silicon M3 GPU', '0x106b', '0x0003', 'Apple', 'Apple GPU', 'Apple M3',
 '["depth-clip-control","depth32float-stencil8","texture-compression-bc","texture-compression-etc2","texture-compression-astc","timestamp-query","indirect-first-instance","shader-f16","rg11b10ufloat-renderable","bgra8unorm-storage","float32-filterable"]',
 '{"maxTextureDimension1D":16384,"maxTextureDimension2D":16384,"maxTextureDimension3D":2048,"maxTextureArrayLayers":2048,"maxBindGroups":4,"maxBindingsPerBindGroup":500000,"maxSampledTexturesPerShaderStage":128,"maxSamplersPerShaderStage":16,"maxStorageBuffersPerShaderStage":31}', FALSE);

-- ============================================================================
-- INSERT DEFAULT SPEECH VOICES PRESETS
-- ============================================================================
INSERT INTO speech_voices_presets (id, name, os_type, locale, voices, is_default) VALUES
('speech-windows-en', 'Windows English', 'windows', 'en-US',
 '[{"name":"Microsoft David - English (United States)","lang":"en-US","localService":true,"default":true},{"name":"Microsoft Zira - English (United States)","lang":"en-US","localService":true,"default":false},{"name":"Microsoft Mark - English (United States)","lang":"en-US","localService":true,"default":false}]', TRUE),

('speech-macos-en', 'macOS English', 'macos', 'en-US',
 '[{"name":"Samantha","lang":"en-US","localService":true,"default":true},{"name":"Alex","lang":"en-US","localService":true,"default":false},{"name":"Victoria","lang":"en-US","localService":true,"default":false},{"name":"Fred","lang":"en-US","localService":true,"default":false}]', FALSE),

('speech-linux-en', 'Linux English', 'linux', 'en-US',
 '[{"name":"English (America)","lang":"en-US","localService":true,"default":true}]', FALSE),

('speech-android-en', 'Android English', 'android', 'en-US',
 '[{"name":"English United States","lang":"en-US","localService":true,"default":true}]', FALSE),

('speech-windows-multi', 'Windows Multilingual', 'windows', 'multi',
 '[{"name":"Microsoft David - English (United States)","lang":"en-US","localService":true,"default":true},{"name":"Microsoft Zira - English (United States)","lang":"en-US","localService":true,"default":false},{"name":"Microsoft Hazel - English (United Kingdom)","lang":"en-GB","localService":true,"default":false},{"name":"Microsoft Helena - Spanish (Spain)","lang":"es-ES","localService":true,"default":false},{"name":"Microsoft Hortense - French (France)","lang":"fr-FR","localService":true,"default":false},{"name":"Microsoft Hedda - German (Germany)","lang":"de-DE","localService":true,"default":false}]', FALSE);

-- ============================================================================
-- INSERT DEFAULT MEDIA CODECS PRESETS
-- ============================================================================
INSERT INTO media_codecs_presets (id, name, browser_type, os_type, video_codecs, audio_codecs, h265_supported, av1_supported, is_default) VALUES
('codecs-chrome-win', 'Chrome Windows', 'chrome', 'windows',
 '["video/mp4; codecs=\"avc1.42E01E\"","video/mp4; codecs=\"avc1.4D401E\"","video/mp4; codecs=\"avc1.64001E\"","video/webm; codecs=\"vp8\"","video/webm; codecs=\"vp9\"","video/webm; codecs=\"av01.0.01M.08\""]',
 '["audio/mp4; codecs=\"mp4a.40.2\"","audio/webm; codecs=\"opus\"","audio/webm; codecs=\"vorbis\"","audio/ogg; codecs=\"opus\"","audio/ogg; codecs=\"vorbis\"","audio/mpeg"]',
 FALSE, TRUE, TRUE),

('codecs-chrome-mac', 'Chrome macOS', 'chrome', 'macos',
 '["video/mp4; codecs=\"avc1.42E01E\"","video/mp4; codecs=\"avc1.4D401E\"","video/mp4; codecs=\"avc1.64001E\"","video/mp4; codecs=\"hev1.1.6.L93.B0\"","video/webm; codecs=\"vp8\"","video/webm; codecs=\"vp9\"","video/webm; codecs=\"av01.0.01M.08\""]',
 '["audio/mp4; codecs=\"mp4a.40.2\"","audio/webm; codecs=\"opus\"","audio/webm; codecs=\"vorbis\"","audio/ogg; codecs=\"opus\"","audio/aac"]',
 TRUE, TRUE, FALSE),

('codecs-firefox-win', 'Firefox Windows', 'firefox', 'windows',
 '["video/mp4; codecs=\"avc1.42E01E\"","video/webm; codecs=\"vp8\"","video/webm; codecs=\"vp9\"","video/webm; codecs=\"av1\"","video/ogg; codecs=\"theora\""]',
 '["audio/mp4; codecs=\"mp4a.40.2\"","audio/webm; codecs=\"opus\"","audio/webm; codecs=\"vorbis\"","audio/ogg; codecs=\"opus\"","audio/ogg; codecs=\"vorbis\"","audio/mpeg"]',
 FALSE, TRUE, FALSE),

('codecs-safari-mac', 'Safari macOS', 'safari', 'macos',
 '["video/mp4; codecs=\"avc1.42E01E\"","video/mp4; codecs=\"avc1.4D401E\"","video/mp4; codecs=\"avc1.64001E\"","video/mp4; codecs=\"hev1.1.6.L93.B0\""]',
 '["audio/mp4; codecs=\"mp4a.40.2\"","audio/aac","audio/mpeg"]',
 TRUE, FALSE, FALSE);

-- ============================================================================
-- INSERT DEFAULT COOKIE ROBOT SITES
-- ============================================================================
INSERT INTO cookie_robot_sites (id, url, name, category, warm_duration_seconds, scroll_behavior, enabled, is_default) VALUES
('site-google', 'https://www.google.com', 'Google', 'search', 15, 'light', TRUE, TRUE),
('site-youtube', 'https://www.youtube.com', 'YouTube', 'video', 25, 'medium', TRUE, TRUE),
('site-facebook', 'https://www.facebook.com', 'Facebook', 'social', 20, 'medium', TRUE, TRUE),
('site-amazon', 'https://www.amazon.com', 'Amazon', 'shopping', 30, 'heavy', TRUE, TRUE),
('site-twitter', 'https://www.x.com', 'X (Twitter)', 'social', 20, 'medium', TRUE, TRUE),
('site-reddit', 'https://www.reddit.com', 'Reddit', 'social', 25, 'heavy', TRUE, TRUE),
('site-linkedin', 'https://www.linkedin.com', 'LinkedIn', 'social', 20, 'medium', TRUE, TRUE),
('site-instagram', 'https://www.instagram.com', 'Instagram', 'social', 20, 'medium', TRUE, TRUE),
('site-ebay', 'https://www.ebay.com', 'eBay', 'shopping', 25, 'medium', TRUE, TRUE),
('site-wikipedia', 'https://www.wikipedia.org', 'Wikipedia', 'reference', 15, 'light', TRUE, TRUE),
('site-bing', 'https://www.bing.com', 'Bing', 'search', 15, 'light', TRUE, TRUE),
('site-yahoo', 'https://www.yahoo.com', 'Yahoo', 'portal', 20, 'medium', TRUE, TRUE),
('site-netflix', 'https://www.netflix.com', 'Netflix', 'streaming', 15, 'none', TRUE, TRUE),
('site-twitch', 'https://www.twitch.tv', 'Twitch', 'streaming', 20, 'light', TRUE, TRUE),
('site-github', 'https://www.github.com', 'GitHub', 'development', 15, 'light', TRUE, TRUE),
('site-stackoverflow', 'https://www.stackoverflow.com', 'Stack Overflow', 'development', 20, 'medium', TRUE, TRUE);

COMMIT;
PRAGMA foreign_keys = ON;

-- ============================================================================
-- DOWN migration (commented out):
-- ============================================================================
-- DROP INDEX IF EXISTS idx_sync_sessions_status;
-- DROP INDEX IF EXISTS idx_sync_sessions_master;
-- DROP TABLE IF EXISTS synchronizer_sessions;
-- DROP INDEX IF EXISTS idx_cookie_robot_runs_created;
-- DROP INDEX IF EXISTS idx_cookie_robot_runs_status;
-- DROP INDEX IF EXISTS idx_cookie_robot_runs_profile;
-- DROP TABLE IF EXISTS cookie_robot_runs;
-- DROP INDEX IF EXISTS idx_cookie_robot_sites_enabled;
-- DROP INDEX IF EXISTS idx_cookie_robot_sites_category;
-- DROP TABLE IF EXISTS cookie_robot_sites;
-- DROP INDEX IF EXISTS idx_real_fp_exclusive;
-- DROP INDEX IF EXISTS idx_real_fp_reserved;
-- DROP INDEX IF EXISTS idx_real_fp_platform;
-- DROP TABLE IF EXISTS real_fingerprints;
-- DROP INDEX IF EXISTS idx_media_codecs_default;
-- DROP INDEX IF EXISTS idx_media_codecs_browser;
-- DROP TABLE IF EXISTS media_codecs_presets;
-- DROP INDEX IF EXISTS idx_speech_voices_default;
-- DROP INDEX IF EXISTS idx_speech_voices_os;
-- DROP TABLE IF EXISTS speech_voices_presets;
-- DROP INDEX IF EXISTS idx_webgpu_default;
-- DROP INDEX IF EXISTS idx_webgpu_vendor;
-- DROP TABLE IF EXISTS webgpu_presets;
-- DROP INDEX IF EXISTS idx_client_hints_default;
-- DROP INDEX IF EXISTS idx_client_hints_browser;
-- DROP TABLE IF EXISTS client_hints_presets;
-- DROP INDEX IF EXISTS idx_tls_presets_default;
-- DROP INDEX IF EXISTS idx_tls_presets_browser;
-- DROP TABLE IF EXISTS tls_fingerprint_presets;
