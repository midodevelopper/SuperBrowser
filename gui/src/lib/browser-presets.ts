/**
 * Browser preset data for profile configuration
 * Comprehensive fingerprint settings matching Incogniton features
 */

// Operating System presets
export const OPERATING_SYSTEMS = [
  { label: 'Windows 10', value: 'win10', platform: 'Win32', platformVersion: '10.0.0' },
  { label: 'Windows 11', value: 'win11', platform: 'Win32', platformVersion: '15.0.0' },
  { label: 'macOS Sonoma', value: 'macos14', platform: 'MacIntel', platformVersion: '14.0' },
  { label: 'macOS Ventura', value: 'macos13', platform: 'MacIntel', platformVersion: '13.0' },
  { label: 'macOS Monterey', value: 'macos12', platform: 'MacIntel', platformVersion: '12.0' },
  { label: 'Linux', value: 'linux', platform: 'Linux x86_64', platformVersion: '' },
  { label: 'Android 14', value: 'android14', platform: 'Linux armv81', platformVersion: '14' },
  { label: 'Android 13', value: 'android13', platform: 'Linux armv81', platformVersion: '13' },
  { label: 'iOS 17', value: 'ios17', platform: 'iPhone', platformVersion: '17.0' },
  { label: 'iOS 16', value: 'ios16', platform: 'iPhone', platformVersion: '16.0' },
];

// Browser versions (Chrome-based, as Playwright uses Chromium)
export const BROWSER_VERSIONS = [
  { label: 'Chrome 131 (Latest)', value: '131', major: 131 },
  { label: 'Chrome 130', value: '130', major: 130 },
  { label: 'Chrome 129', value: '129', major: 129 },
  { label: 'Chrome 128', value: '128', major: 128 },
  { label: 'Chrome 125', value: '125', major: 125 },
  { label: 'Chrome 120', value: '120', major: 120 },
  { label: 'Chrome 115', value: '115', major: 115 },
  { label: 'Chrome 110', value: '110', major: 110 },
];

// Platform values for navigator.platform
export const PLATFORMS = [
  { label: 'Windows 32-bit', value: 'Win32' },
  { label: 'Windows 64-bit', value: 'Win32' }, // Note: Windows reports Win32 even on 64-bit
  { label: 'macOS Intel', value: 'MacIntel' },
  { label: 'macOS Apple Silicon', value: 'MacIntel' }, // M1/M2 still reports MacIntel
  { label: 'Linux x86_64', value: 'Linux x86_64' },
  { label: 'Linux i686', value: 'Linux i686' },
  { label: 'Android', value: 'Linux armv81' },
  { label: 'iPhone', value: 'iPhone' },
  { label: 'iPad', value: 'iPad' },
];

// Hardware concurrency (CPU cores) - matches Incogniton values
export const HARDWARE_CONCURRENCY_OPTIONS = [
  { label: '2 cores', value: 2 },
  { label: '4 cores', value: 4 },
  { label: '6 cores', value: 6 },
  { label: '8 cores', value: 8 },
  { label: '12 cores', value: 12 },
  { label: '16 cores', value: 16 },
  { label: '24 cores', value: 24 },
  { label: '32 cores', value: 32 },
];

// Device memory (RAM in GB) - browser standard values
export const DEVICE_MEMORY_OPTIONS = [
  { label: '2 GB', value: 2 },
  { label: '4 GB', value: 4 },
  { label: '8 GB', value: 8 },
  { label: '16 GB', value: 16 },
  { label: '32 GB', value: 32 },
  { label: '64 GB', value: 64 },
];

// WebRTC modes
export const WEBRTC_MODES = [
  { label: 'Real (No protection)', value: 'real', description: 'WebRTC uses real IP addresses' },
  { label: 'Altered (Recommended)', value: 'basic_alter', description: 'Modifies local IPs, uses proxy IP' },
  { label: 'Disabled', value: 'disabled', description: 'WebRTC completely disabled (may break video calls)' },
  { label: 'Proxy Only', value: 'sdp_munge', description: 'Only show proxy IP, block STUN' },
];

// WebGL vendors and renderers
export const WEBGL_VENDORS = [
  { label: 'Google Inc. (NVIDIA)', value: 'Google Inc. (NVIDIA)' },
  { label: 'Google Inc. (Intel)', value: 'Google Inc. (Intel)' },
  { label: 'Google Inc. (AMD)', value: 'Google Inc. (AMD)' },
  { label: 'Google Inc. (Apple)', value: 'Google Inc. (Apple)' },
  { label: 'Apple Inc.', value: 'Apple Inc.' },
  { label: 'Intel Inc.', value: 'Intel Inc.' },
  { label: 'NVIDIA Corporation', value: 'NVIDIA Corporation' },
  { label: 'AMD', value: 'Advanced Micro Devices, Inc.' },
];

export const WEBGL_RENDERERS: Record<string, { label: string; value: string }[]> = {
  'Google Inc. (NVIDIA)': [
    { label: 'NVIDIA GeForce RTX 4090', value: 'ANGLE (NVIDIA, NVIDIA GeForce RTX 4090 Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'NVIDIA GeForce RTX 4080', value: 'ANGLE (NVIDIA, NVIDIA GeForce RTX 4080 Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'NVIDIA GeForce RTX 4070', value: 'ANGLE (NVIDIA, NVIDIA GeForce RTX 4070 Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'NVIDIA GeForce RTX 3090', value: 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3090 Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'NVIDIA GeForce RTX 3080', value: 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3080 Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'NVIDIA GeForce RTX 3070', value: 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3070 Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'NVIDIA GeForce RTX 3060', value: 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'NVIDIA GeForce GTX 1080 Ti', value: 'ANGLE (NVIDIA, NVIDIA GeForce GTX 1080 Ti Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'NVIDIA GeForce GTX 1080', value: 'ANGLE (NVIDIA, NVIDIA GeForce GTX 1080 Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'NVIDIA GeForce GTX 1070', value: 'ANGLE (NVIDIA, NVIDIA GeForce GTX 1070 Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'NVIDIA GeForce GTX 1060', value: 'ANGLE (NVIDIA, NVIDIA GeForce GTX 1060 6GB Direct3D11 vs_5_0 ps_5_0, D3D11)' },
  ],
  'Google Inc. (Intel)': [
    { label: 'Intel UHD Graphics 770', value: 'ANGLE (Intel, Intel(R) UHD Graphics 770 Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'Intel UHD Graphics 730', value: 'ANGLE (Intel, Intel(R) UHD Graphics 730 Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'Intel UHD Graphics 630', value: 'ANGLE (Intel, Intel(R) UHD Graphics 630 Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'Intel UHD Graphics 620', value: 'ANGLE (Intel, Intel(R) UHD Graphics 620 Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'Intel Iris Xe Graphics', value: 'ANGLE (Intel, Intel(R) Iris(R) Xe Graphics Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'Intel Iris Plus Graphics', value: 'ANGLE (Intel, Intel(R) Iris(R) Plus Graphics Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'Intel HD Graphics 630', value: 'ANGLE (Intel, Intel(R) HD Graphics 630 Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'Intel HD Graphics 530', value: 'ANGLE (Intel, Intel(R) HD Graphics 530 Direct3D11 vs_5_0 ps_5_0, D3D11)' },
  ],
  'Google Inc. (AMD)': [
    { label: 'AMD Radeon RX 7900 XTX', value: 'ANGLE (AMD, AMD Radeon RX 7900 XTX Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'AMD Radeon RX 7800 XT', value: 'ANGLE (AMD, AMD Radeon RX 7800 XT Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'AMD Radeon RX 6900 XT', value: 'ANGLE (AMD, AMD Radeon RX 6900 XT Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'AMD Radeon RX 6800 XT', value: 'ANGLE (AMD, AMD Radeon RX 6800 XT Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'AMD Radeon RX 6700 XT', value: 'ANGLE (AMD, AMD Radeon RX 6700 XT Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'AMD Radeon RX 5700 XT', value: 'ANGLE (AMD, AMD Radeon RX 5700 XT Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { label: 'AMD Radeon RX 580', value: 'ANGLE (AMD, AMD Radeon RX 580 Series Direct3D11 vs_5_0 ps_5_0, D3D11)' },
  ],
  'Google Inc. (Apple)': [
    { label: 'Apple M3 Max', value: 'ANGLE (Apple, Apple M3 Max, OpenGL 4.1)' },
    { label: 'Apple M3 Pro', value: 'ANGLE (Apple, Apple M3 Pro, OpenGL 4.1)' },
    { label: 'Apple M3', value: 'ANGLE (Apple, Apple M3, OpenGL 4.1)' },
    { label: 'Apple M2 Max', value: 'ANGLE (Apple, Apple M2 Max, OpenGL 4.1)' },
    { label: 'Apple M2 Pro', value: 'ANGLE (Apple, Apple M2 Pro, OpenGL 4.1)' },
    { label: 'Apple M2', value: 'ANGLE (Apple, Apple M2, OpenGL 4.1)' },
    { label: 'Apple M1 Max', value: 'ANGLE (Apple, Apple M1 Max, OpenGL 4.1)' },
    { label: 'Apple M1 Pro', value: 'ANGLE (Apple, Apple M1 Pro, OpenGL 4.1)' },
    { label: 'Apple M1', value: 'ANGLE (Apple, Apple M1, OpenGL 4.1)' },
  ],
  'Apple Inc.': [
    { label: 'Apple GPU (Metal)', value: 'Apple GPU' },
  ],
  'Intel Inc.': [
    { label: 'Intel Iris OpenGL', value: 'Intel Iris OpenGL Engine' },
    { label: 'Intel HD Graphics OpenGL', value: 'Intel HD Graphics OpenGL Engine' },
  ],
  'NVIDIA Corporation': [
    { label: 'NVIDIA GeForce OpenGL', value: 'NVIDIA GeForce GTX 1080/PCIe/SSE2' },
  ],
  'Advanced Micro Devices, Inc.': [
    { label: 'AMD Radeon OpenGL', value: 'AMD Radeon RX 580 Series' },
  ],
};

// Unmasked WebGL vendor/renderer pairs
export const WEBGL_UNMASKED_VENDORS = [
  { label: 'NVIDIA Corporation', value: 'NVIDIA Corporation' },
  { label: 'Intel Inc.', value: 'Intel Inc.' },
  { label: 'AMD (ATI Technologies Inc.)', value: 'ATI Technologies Inc.' },
  { label: 'Apple Inc.', value: 'Apple Inc.' },
  { label: 'Google Inc. (SwiftShader)', value: 'Google Inc. (Google)' },
];

export const WEBGL_UNMASKED_RENDERERS: Record<string, { label: string; value: string }[]> = {
  'NVIDIA Corporation': [
    { label: 'NVIDIA GeForce RTX 4090/PCIe/SSE2', value: 'NVIDIA GeForce RTX 4090/PCIe/SSE2' },
    { label: 'NVIDIA GeForce RTX 4080/PCIe/SSE2', value: 'NVIDIA GeForce RTX 4080/PCIe/SSE2' },
    { label: 'NVIDIA GeForce RTX 3090/PCIe/SSE2', value: 'NVIDIA GeForce RTX 3090/PCIe/SSE2' },
    { label: 'NVIDIA GeForce RTX 3080/PCIe/SSE2', value: 'NVIDIA GeForce RTX 3080/PCIe/SSE2' },
    { label: 'NVIDIA GeForce RTX 3070/PCIe/SSE2', value: 'NVIDIA GeForce RTX 3070/PCIe/SSE2' },
    { label: 'NVIDIA GeForce RTX 3060/PCIe/SSE2', value: 'NVIDIA GeForce RTX 3060/PCIe/SSE2' },
    { label: 'NVIDIA GeForce GTX 1080 Ti/PCIe/SSE2', value: 'NVIDIA GeForce GTX 1080 Ti/PCIe/SSE2' },
    { label: 'NVIDIA GeForce GTX 1080/PCIe/SSE2', value: 'NVIDIA GeForce GTX 1080/PCIe/SSE2' },
    { label: 'NVIDIA GeForce GTX 1070/PCIe/SSE2', value: 'NVIDIA GeForce GTX 1070/PCIe/SSE2' },
    { label: 'NVIDIA GeForce GTX 1060/PCIe/SSE2', value: 'NVIDIA GeForce GTX 1060 6GB/PCIe/SSE2' },
  ],
  'Intel Inc.': [
    { label: 'Intel UHD Graphics 770', value: 'Intel(R) UHD Graphics 770' },
    { label: 'Intel UHD Graphics 730', value: 'Intel(R) UHD Graphics 730' },
    { label: 'Intel UHD Graphics 630', value: 'Intel(R) UHD Graphics 630' },
    { label: 'Intel UHD Graphics 620', value: 'Intel(R) UHD Graphics 620' },
    { label: 'Intel Iris Xe Graphics', value: 'Intel(R) Iris(R) Xe Graphics' },
    { label: 'Intel Iris Plus Graphics', value: 'Intel(R) Iris(R) Plus Graphics' },
    { label: 'Intel HD Graphics 630', value: 'Intel(R) HD Graphics 630' },
  ],
  'ATI Technologies Inc.': [
    { label: 'AMD Radeon RX 7900 XTX', value: 'AMD Radeon RX 7900 XTX' },
    { label: 'AMD Radeon RX 6900 XT', value: 'AMD Radeon RX 6900 XT' },
    { label: 'AMD Radeon RX 6800 XT', value: 'AMD Radeon RX 6800 XT' },
    { label: 'AMD Radeon RX 5700 XT', value: 'AMD Radeon RX 5700 XT' },
    { label: 'AMD Radeon RX 580', value: 'AMD Radeon RX 580 Series' },
  ],
  'Apple Inc.': [
    { label: 'Apple M3 Max', value: 'Apple M3 Max' },
    { label: 'Apple M3 Pro', value: 'Apple M3 Pro' },
    { label: 'Apple M3', value: 'Apple M3' },
    { label: 'Apple M2 Max', value: 'Apple M2 Max' },
    { label: 'Apple M2', value: 'Apple M2' },
    { label: 'Apple M1 Max', value: 'Apple M1 Max' },
    { label: 'Apple M1', value: 'Apple M1' },
  ],
  'Google Inc. (Google)': [
    { label: 'Google SwiftShader', value: 'Google SwiftShader' },
  ],
};

// Screen resolutions - comprehensive list
export const SCREEN_RESOLUTIONS = [
  // Desktop - Common
  { label: '1920x1080 (Full HD)', width: 1920, height: 1080, devicePixelRatio: 1 },
  { label: '1366x768 (HD)', width: 1366, height: 768, devicePixelRatio: 1 },
  { label: '1536x864', width: 1536, height: 864, devicePixelRatio: 1.25 },
  { label: '1440x900', width: 1440, height: 900, devicePixelRatio: 1 },
  { label: '1280x720 (HD)', width: 1280, height: 720, devicePixelRatio: 1 },
  { label: '1280x800', width: 1280, height: 800, devicePixelRatio: 1 },
  { label: '1280x1024', width: 1280, height: 1024, devicePixelRatio: 1 },
  { label: '1600x900', width: 1600, height: 900, devicePixelRatio: 1 },
  // Desktop - High Resolution
  { label: '2560x1440 (QHD)', width: 2560, height: 1440, devicePixelRatio: 1 },
  { label: '2560x1600', width: 2560, height: 1600, devicePixelRatio: 2 },
  { label: '3840x2160 (4K)', width: 3840, height: 2160, devicePixelRatio: 2 },
  { label: '3440x1440 (Ultrawide)', width: 3440, height: 1440, devicePixelRatio: 1 },
  // Laptop - Retina/HiDPI
  { label: '2880x1800 (MacBook Pro 15")', width: 2880, height: 1800, devicePixelRatio: 2 },
  { label: '2560x1600 (MacBook Pro 13")', width: 2560, height: 1600, devicePixelRatio: 2 },
  { label: '3024x1964 (MacBook Pro 14")', width: 3024, height: 1964, devicePixelRatio: 2 },
  { label: '3456x2234 (MacBook Pro 16")', width: 3456, height: 2234, devicePixelRatio: 2 },
  // Mobile
  { label: '390x844 (iPhone 14/13)', width: 390, height: 844, devicePixelRatio: 3 },
  { label: '393x852 (iPhone 15)', width: 393, height: 852, devicePixelRatio: 3 },
  { label: '430x932 (iPhone 15 Pro Max)', width: 430, height: 932, devicePixelRatio: 3 },
  { label: '375x812 (iPhone X/11 Pro)', width: 375, height: 812, devicePixelRatio: 3 },
  { label: '414x896 (iPhone 11 Pro Max)', width: 414, height: 896, devicePixelRatio: 3 },
  { label: '360x800 (Android Common)', width: 360, height: 800, devicePixelRatio: 3 },
  { label: '393x873 (Pixel 7)', width: 393, height: 873, devicePixelRatio: 2.75 },
  { label: '412x915 (Pixel 7 Pro)', width: 412, height: 915, devicePixelRatio: 3.5 },
  { label: '360x780 (Samsung Galaxy)', width: 360, height: 780, devicePixelRatio: 3 },
  // Tablet
  { label: '768x1024 (iPad)', width: 768, height: 1024, devicePixelRatio: 2 },
  { label: '820x1180 (iPad Air)', width: 820, height: 1180, devicePixelRatio: 2 },
  { label: '1024x1366 (iPad Pro 12.9")', width: 1024, height: 1366, devicePixelRatio: 2 },
  { label: '834x1194 (iPad Pro 11")', width: 834, height: 1194, devicePixelRatio: 2 },
];

// Canvas noise levels
export const CANVAS_NOISE_LEVELS = [
  { label: 'Off', value: 'off' },
  { label: 'Low (Recommended)', value: 'low' },
  { label: 'Medium', value: 'medium' },
  { label: 'High', value: 'high' },
];

// Audio noise intensity presets
export const AUDIO_NOISE_OPTIONS = [
  { label: 'Off', value: 0 },
  { label: 'Minimal', value: 0.00001 },
  { label: 'Low (Recommended)', value: 0.0001 },
  { label: 'Medium', value: 0.0005 },
  { label: 'High', value: 0.001 },
];

// Font lists for masking
export const COMMON_FONTS = [
  'Arial',
  'Arial Black',
  'Arial Narrow',
  'Book Antiqua',
  'Bookman Old Style',
  'Calibri',
  'Cambria',
  'Candara',
  'Century',
  'Century Gothic',
  'Comic Sans MS',
  'Consolas',
  'Constantia',
  'Corbel',
  'Courier',
  'Courier New',
  'Garamond',
  'Georgia',
  'Helvetica',
  'Impact',
  'Lucida Console',
  'Lucida Sans Unicode',
  'Microsoft Sans Serif',
  'MS Gothic',
  'MS PGothic',
  'MS Sans Serif',
  'MS Serif',
  'Palatino Linotype',
  'Segoe UI',
  'Tahoma',
  'Times',
  'Times New Roman',
  'Trebuchet MS',
  'Verdana',
];

// Default allowed fonts for masking (common across all systems)
export const DEFAULT_ALLOWED_FONTS = [
  'Arial',
  'Arial Black',
  'Comic Sans MS',
  'Courier New',
  'Georgia',
  'Helvetica',
  'Impact',
  'Times New Roman',
  'Trebuchet MS',
  'Verdana',
  'Tahoma',
];

// User agent strings (expanded)
export const USER_AGENTS = [
  // Chrome - Windows
  {
    label: 'Chrome 131 - Windows 10',
    value: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    os: 'win10',
    browser: '131',
  },
  {
    label: 'Chrome 131 - Windows 11',
    value: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    os: 'win11',
    browser: '131',
  },
  {
    label: 'Chrome 130 - Windows 10',
    value: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
    os: 'win10',
    browser: '130',
  },
  {
    label: 'Chrome 120 - Windows 10',
    value: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    os: 'win10',
    browser: '120',
  },
  // Chrome - macOS
  {
    label: 'Chrome 131 - macOS Sonoma',
    value: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    os: 'macos14',
    browser: '131',
  },
  {
    label: 'Chrome 130 - macOS',
    value: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
    os: 'macos13',
    browser: '130',
  },
  {
    label: 'Chrome 120 - macOS',
    value: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    os: 'macos12',
    browser: '120',
  },
  // Chrome - Linux
  {
    label: 'Chrome 131 - Linux',
    value: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    os: 'linux',
    browser: '131',
  },
  {
    label: 'Chrome 120 - Linux',
    value: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    os: 'linux',
    browser: '120',
  },
  // Firefox
  {
    label: 'Firefox 122 - Windows 10',
    value: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0',
    os: 'win10',
    browser: 'ff122',
  },
  {
    label: 'Firefox 122 - macOS',
    value: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:122.0) Gecko/20100101 Firefox/122.0',
    os: 'macos13',
    browser: 'ff122',
  },
  {
    label: 'Firefox 121 - Windows 10',
    value: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
    os: 'win10',
    browser: 'ff121',
  },
  // Edge
  {
    label: 'Edge 131 - Windows 10',
    value: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0',
    os: 'win10',
    browser: 'edge131',
  },
  {
    label: 'Edge 120 - Windows 10',
    value: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0',
    os: 'win10',
    browser: 'edge120',
  },
  // Safari
  {
    label: 'Safari 17.2 - macOS Sonoma',
    value: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
    os: 'macos14',
    browser: 'safari17',
  },
  {
    label: 'Safari 17 - macOS',
    value: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15',
    os: 'macos13',
    browser: 'safari17',
  },
  // Mobile
  {
    label: 'Chrome Mobile - Android 14',
    value: 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36',
    os: 'android14',
    browser: '131',
  },
  {
    label: 'Chrome Mobile - Android 13',
    value: 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36',
    os: 'android13',
    browser: '120',
  },
  {
    label: 'Safari Mobile - iOS 17',
    value: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1',
    os: 'ios17',
    browser: 'safari17',
  },
  {
    label: 'Safari Mobile - iOS 16',
    value: 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1',
    os: 'ios16',
    browser: 'safari16',
  },
];

// Keep viewport presets for backwards compatibility
export const VIEWPORT_PRESETS = SCREEN_RESOLUTIONS.slice(0, 10).map((r) => ({
  label: r.label,
  width: r.width,
  height: r.height,
}));

export const LOCALES = [
  { label: 'English (US)', value: 'en-US' },
  { label: 'English (UK)', value: 'en-GB' },
  { label: 'English (Australia)', value: 'en-AU' },
  { label: 'English (Canada)', value: 'en-CA' },
  { label: 'German (Germany)', value: 'de-DE' },
  { label: 'German (Austria)', value: 'de-AT' },
  { label: 'German (Switzerland)', value: 'de-CH' },
  { label: 'French (France)', value: 'fr-FR' },
  { label: 'French (Canada)', value: 'fr-CA' },
  { label: 'French (Belgium)', value: 'fr-BE' },
  { label: 'Spanish (Spain)', value: 'es-ES' },
  { label: 'Spanish (Mexico)', value: 'es-MX' },
  { label: 'Spanish (Argentina)', value: 'es-AR' },
  { label: 'Italian (Italy)', value: 'it-IT' },
  { label: 'Portuguese (Brazil)', value: 'pt-BR' },
  { label: 'Portuguese (Portugal)', value: 'pt-PT' },
  { label: 'Russian (Russia)', value: 'ru-RU' },
  { label: 'Chinese (Simplified)', value: 'zh-CN' },
  { label: 'Chinese (Traditional)', value: 'zh-TW' },
  { label: 'Chinese (Hong Kong)', value: 'zh-HK' },
  { label: 'Japanese (Japan)', value: 'ja-JP' },
  { label: 'Korean (Korea)', value: 'ko-KR' },
  { label: 'Arabic (Saudi Arabia)', value: 'ar-SA' },
  { label: 'Arabic (UAE)', value: 'ar-AE' },
  { label: 'Hindi (India)', value: 'hi-IN' },
  { label: 'Dutch (Netherlands)', value: 'nl-NL' },
  { label: 'Dutch (Belgium)', value: 'nl-BE' },
  { label: 'Polish (Poland)', value: 'pl-PL' },
  { label: 'Turkish (Turkey)', value: 'tr-TR' },
  { label: 'Vietnamese (Vietnam)', value: 'vi-VN' },
  { label: 'Thai (Thailand)', value: 'th-TH' },
  { label: 'Indonesian (Indonesia)', value: 'id-ID' },
  { label: 'Swedish (Sweden)', value: 'sv-SE' },
  { label: 'Norwegian (Norway)', value: 'nb-NO' },
  { label: 'Danish (Denmark)', value: 'da-DK' },
  { label: 'Finnish (Finland)', value: 'fi-FI' },
  { label: 'Czech (Czech Republic)', value: 'cs-CZ' },
  { label: 'Greek (Greece)', value: 'el-GR' },
  { label: 'Hebrew (Israel)', value: 'he-IL' },
  { label: 'Romanian (Romania)', value: 'ro-RO' },
  { label: 'Hungarian (Hungary)', value: 'hu-HU' },
  { label: 'Ukrainian (Ukraine)', value: 'uk-UA' },
];

export const TIMEZONES = [
  { label: 'UTC', value: 'UTC' },
  // Americas
  { label: 'US Eastern (New York)', value: 'America/New_York' },
  { label: 'US Central (Chicago)', value: 'America/Chicago' },
  { label: 'US Mountain (Denver)', value: 'America/Denver' },
  { label: 'US Pacific (Los Angeles)', value: 'America/Los_Angeles' },
  { label: 'US Alaska', value: 'America/Anchorage' },
  { label: 'US Hawaii', value: 'Pacific/Honolulu' },
  { label: 'Canada Eastern (Toronto)', value: 'America/Toronto' },
  { label: 'Canada Pacific (Vancouver)', value: 'America/Vancouver' },
  { label: 'Mexico City', value: 'America/Mexico_City' },
  { label: 'Brazil (Sao Paulo)', value: 'America/Sao_Paulo' },
  { label: 'Argentina (Buenos Aires)', value: 'America/Argentina/Buenos_Aires' },
  { label: 'Colombia (Bogota)', value: 'America/Bogota' },
  { label: 'Chile (Santiago)', value: 'America/Santiago' },
  // Europe
  { label: 'UK (London)', value: 'Europe/London' },
  { label: 'Ireland (Dublin)', value: 'Europe/Dublin' },
  { label: 'Central Europe (Paris)', value: 'Europe/Paris' },
  { label: 'Central Europe (Berlin)', value: 'Europe/Berlin' },
  { label: 'Central Europe (Amsterdam)', value: 'Europe/Amsterdam' },
  { label: 'Central Europe (Brussels)', value: 'Europe/Brussels' },
  { label: 'Central Europe (Rome)', value: 'Europe/Rome' },
  { label: 'Central Europe (Madrid)', value: 'Europe/Madrid' },
  { label: 'Central Europe (Vienna)', value: 'Europe/Vienna' },
  { label: 'Central Europe (Zurich)', value: 'Europe/Zurich' },
  { label: 'Eastern Europe (Warsaw)', value: 'Europe/Warsaw' },
  { label: 'Eastern Europe (Prague)', value: 'Europe/Prague' },
  { label: 'Eastern Europe (Budapest)', value: 'Europe/Budapest' },
  { label: 'Eastern Europe (Bucharest)', value: 'Europe/Bucharest' },
  { label: 'Eastern Europe (Athens)', value: 'Europe/Athens' },
  { label: 'Eastern Europe (Helsinki)', value: 'Europe/Helsinki' },
  { label: 'Russia (Moscow)', value: 'Europe/Moscow' },
  { label: 'Turkey (Istanbul)', value: 'Europe/Istanbul' },
  // Asia
  { label: 'India (Kolkata)', value: 'Asia/Kolkata' },
  { label: 'Pakistan (Karachi)', value: 'Asia/Karachi' },
  { label: 'Bangladesh (Dhaka)', value: 'Asia/Dhaka' },
  { label: 'China (Shanghai/Beijing)', value: 'Asia/Shanghai' },
  { label: 'Japan (Tokyo)', value: 'Asia/Tokyo' },
  { label: 'Korea (Seoul)', value: 'Asia/Seoul' },
  { label: 'Singapore', value: 'Asia/Singapore' },
  { label: 'Hong Kong', value: 'Asia/Hong_Kong' },
  { label: 'Taiwan (Taipei)', value: 'Asia/Taipei' },
  { label: 'Thailand (Bangkok)', value: 'Asia/Bangkok' },
  { label: 'Vietnam (Ho Chi Minh)', value: 'Asia/Ho_Chi_Minh' },
  { label: 'Indonesia (Jakarta)', value: 'Asia/Jakarta' },
  { label: 'Philippines (Manila)', value: 'Asia/Manila' },
  { label: 'Malaysia (Kuala Lumpur)', value: 'Asia/Kuala_Lumpur' },
  { label: 'UAE (Dubai)', value: 'Asia/Dubai' },
  { label: 'Saudi Arabia (Riyadh)', value: 'Asia/Riyadh' },
  { label: 'Israel (Jerusalem)', value: 'Asia/Jerusalem' },
  // Oceania
  { label: 'Australia Eastern (Sydney)', value: 'Australia/Sydney' },
  { label: 'Australia Central (Adelaide)', value: 'Australia/Adelaide' },
  { label: 'Australia Western (Perth)', value: 'Australia/Perth' },
  { label: 'New Zealand (Auckland)', value: 'Pacific/Auckland' },
  // Africa
  { label: 'Egypt (Cairo)', value: 'Africa/Cairo' },
  { label: 'South Africa (Johannesburg)', value: 'Africa/Johannesburg' },
  { label: 'Nigeria (Lagos)', value: 'Africa/Lagos' },
  { label: 'Kenya (Nairobi)', value: 'Africa/Nairobi' },
];

// Generate consistent fingerprint from seed
export function generateFingerprintFromSeed(seed: string): {
  os: string;
  platform: string;
  hardwareConcurrency: number;
  deviceMemory: number;
  screenResolution: typeof SCREEN_RESOLUTIONS[0];
  webglVendor: string;
  webglRenderer: string;
} {
  // Simple hash function for deterministic randomization
  const hash = (str: string, salt: number = 0): number => {
    let h = salt;
    for (let i = 0; i < str.length; i++) {
      h = ((h << 5) - h + str.charCodeAt(i)) | 0;
    }
    return Math.abs(h);
  };

  const osIndex = hash(seed, 1) % OPERATING_SYSTEMS.length;
  const os = OPERATING_SYSTEMS[osIndex];

  const cpuIndex = hash(seed, 2) % HARDWARE_CONCURRENCY_OPTIONS.length;
  const memIndex = hash(seed, 3) % DEVICE_MEMORY_OPTIONS.length;

  // Pick desktop resolution for desktop OS, mobile for mobile
  const isMobile = os.value.includes('android') || os.value.includes('ios');
  const desktopResolutions = SCREEN_RESOLUTIONS.filter(r => r.width >= 1280);
  const mobileResolutions = SCREEN_RESOLUTIONS.filter(r => r.width < 600);
  const resolutions = isMobile ? mobileResolutions : desktopResolutions;
  const resIndex = hash(seed, 4) % resolutions.length;

  // Pick appropriate WebGL vendor based on OS
  const vendorKeys = Object.keys(WEBGL_RENDERERS);
  let vendorIndex = hash(seed, 5) % vendorKeys.length;
  // macOS should use Apple GPU
  if (os.value.includes('macos')) {
    vendorIndex = vendorKeys.indexOf('Google Inc. (Apple)');
    if (vendorIndex === -1) vendorIndex = 0;
  }
  const vendor = vendorKeys[vendorIndex];
  const renderers = WEBGL_RENDERERS[vendor] || [];
  const rendererIndex = hash(seed, 6) % renderers.length;

  return {
    os: os.value,
    platform: os.platform,
    hardwareConcurrency: HARDWARE_CONCURRENCY_OPTIONS[cpuIndex].value,
    deviceMemory: DEVICE_MEMORY_OPTIONS[memIndex].value,
    screenResolution: resolutions[resIndex],
    webglVendor: vendor,
    webglRenderer: renderers[rendererIndex]?.value || '',
  };
}

// Generate random seed
export function generateRandomSeed(): string {
  const array = new Uint8Array(16);
  crypto.getRandomValues(array);
  return Array.from(array, b => b.toString(16).padStart(2, '0')).join('');
}
