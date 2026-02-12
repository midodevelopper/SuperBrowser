"""
Script Generator

Generates combined JavaScript code for anti-detection based on policy configuration.
M3 milestone implementation.

Updated for M4 to support advanced anti-detection features:
- Client Hints (SEC-CH-UA)
- Automation Masking
- WebGPU Fingerprinting
- Port Scan Protection
- Battery/Network/Sensor APIs
- Permissions and Privacy Mode
- Speech Synthesis and DRM
- Display properties
"""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from src.anti_detect.seed_manager import generate_seed_manager_js
from src.anti_detect.presets import get_preset, BALANCED_PRESET


# Get the templates directory
TEMPLATES_DIR = Path(__file__).parent / "templates"

# Comprehensive list of common fonts for fingerprint masking
# Ordered from most common to less common
COMMON_FONTS = [
    # Web-safe fonts (most common)
    "Arial", "Arial Black", "Comic Sans MS", "Courier New", "Georgia",
    "Impact", "Times New Roman", "Trebuchet MS", "Verdana", "Helvetica",
    "Tahoma", "Palatino Linotype", "Lucida Console", "Lucida Sans Unicode",
    "MS Sans Serif", "MS Serif",
    # Windows common fonts
    "Segoe UI", "Calibri", "Cambria", "Candara", "Consolas", "Constantia",
    "Corbel", "Franklin Gothic Medium", "Gabriola", "Garamond",
    "Century Gothic", "Book Antiqua", "Bookman Old Style",
    # More Windows fonts
    "Arial Narrow", "Arial Rounded MT Bold", "Baskerville Old Face",
    "Bauhaus 93", "Bell MT", "Berlin Sans FB", "Bernard MT Condensed",
    "Blackadder ITC", "Bodoni MT", "Bookshelf Symbol 7", "Bradley Hand ITC",
    "Britannic Bold", "Broadway", "Brush Script MT", "Californian FB",
    "Calisto MT", "Castellar", "Centaur", "Century", "Century Schoolbook",
    "Chiller", "Colonna MT", "Cooper Black", "Copperplate Gothic Bold",
    "Copperplate Gothic Light", "Curlz MT", "Dubai", "Ebrima", "Edwardian Script ITC",
    "Elephant", "Engravers MT", "Eras Bold ITC", "Eras Demi ITC", "Eras Light ITC",
    "Eras Medium ITC", "Felix Titling", "Footlight MT Light", "Forte",
    "Franklin Gothic Book", "Franklin Gothic Demi", "Franklin Gothic Heavy",
    "Freestyle Script", "French Script MT", "Gadugi", "Gigi", "Gill Sans MT",
    "Gill Sans MT Condensed", "Gloucester MT Extra Condensed", "Goudy Old Style",
    "Goudy Stout", "Haettenschweiler", "Harlow Solid Italic", "Harrington",
    "High Tower Text", "HoloLens MDL2 Assets", "Imprint MT Shadow", "Informal Roman",
    "Javanese Text", "Jokerman", "Juice ITC", "Kristen ITC", "Kunstler Script",
    "Leelawadee UI", "Lucida Bright", "Lucida Calligraphy", "Lucida Fax",
    "Lucida Handwriting", "Lucida Sans", "Lucida Sans Typewriter", "Magneto",
    "Maiandra GD", "Malgun Gothic", "Marlett", "Matura MT Script Capitals",
    "Microsoft Himalaya", "Microsoft JhengHei", "Microsoft New Tai Lue",
    "Microsoft PhagsPa", "Microsoft Sans Serif", "Microsoft Tai Le",
    "Microsoft YaHei", "Microsoft Yi Baiti", "MingLiU-ExtB", "Mistral",
    "Modern No. 20", "Mongolian Baiti", "Monotype Corsiva", "MS Gothic",
    "MS Outlook", "MS PGothic", "MS Reference Sans Serif", "MS Reference Specialty",
    "MS UI Gothic", "MT Extra", "MV Boli", "Myanmar Text", "Niagara Engraved",
    "Niagara Solid", "Nirmala UI", "OCR A Extended", "Old English Text MT",
    "Onyx", "Palace Script MT", "Papyrus", "Parchment", "Perpetua",
    "Perpetua Titling MT", "Playbill", "PMingLiU-ExtB", "Poor Richard",
    "Pristina", "Rage Italic", "Ravie", "Rockwell", "Rockwell Condensed",
    "Rockwell Extra Bold", "Script MT Bold", "Segoe MDL2 Assets", "Segoe Print",
    "Segoe Script", "Segoe UI Emoji", "Segoe UI Historic", "Segoe UI Symbol",
    "Showcard Gothic", "SimSun", "SimSun-ExtB", "Sitka Banner", "Sitka Display",
    "Sitka Heading", "Sitka Small", "Sitka Subheading", "Sitka Text", "Snap ITC",
    "Stencil", "Sylfaen", "Symbol", "System", "Tempus Sans ITC", "Tw Cen MT",
    "Tw Cen MT Condensed", "Tw Cen MT Condensed Extra Bold", "Viner Hand ITC",
    "Vivaldi", "Vladimir Script", "Webdings", "Wide Latin", "Wingdings",
    "Wingdings 2", "Wingdings 3", "Yu Gothic", "Yu Gothic UI",
]


def _generate_font_list(count: int) -> list[str]:
    """
    Generate a list of fonts based on the requested count.

    Args:
        count: Number of fonts to include in the list

    Returns:
        List of font names
    """
    # Cap at available fonts
    count = min(count, len(COMMON_FONTS))
    return COMMON_FONTS[:count]


def _map_canvas_noise_level(value: float | None) -> str:
    """Map a float noise value to canvas noise level labels."""
    if value is None:
        return "medium"
    if value <= 0.0002:
        return "low"
    if value <= 0.0008:
        return "medium"
    return "high"


def load_template(name: str) -> str:
    """Load a JS template file."""
    template_path = TEMPLATES_DIR / f"{name}.js"
    if template_path.exists():
        return template_path.read_text(encoding="utf-8")
    return ""


def _generate_advanced_config(advanced: dict[str, Any]) -> dict[str, Any]:
    """
    Convert advanced features config to browser config format.

    Args:
        advanced: Advanced features configuration dict

    Returns:
        Browser config dict with advanced settings
    """
    config = {}

    # =========================================================================
    # Client Hints
    # =========================================================================
    client_hints = advanced.get("client_hints", {})
    if client_hints.get("enabled", False):
        config["client_hints_enabled"] = True
        config["client_hints_brands"] = client_hints.get("brands", [
            {"brand": "Google Chrome", "version": "131"},
            {"brand": "Chromium", "version": "131"},
            {"brand": "Not_A Brand", "version": "24"}
        ])
        config["client_hints_mobile"] = client_hints.get("mobile", False)
        config["client_hints_platform"] = client_hints.get("platform", "Windows")
        config["client_hints_platform_version"] = client_hints.get("platform_version", "15.0.0")
        config["client_hints_architecture"] = client_hints.get("architecture", "x86")
        config["client_hints_bitness"] = client_hints.get("bitness", "64")
        config["client_hints_model"] = client_hints.get("model", "")
        config["client_hints_full_version"] = client_hints.get("full_version", "131.0.0.0")
        config["client_hints_full_version_list"] = client_hints.get("full_version_list")
        config["client_hints_wow64"] = client_hints.get("wow64", False)

    # =========================================================================
    # Automation Masking
    # =========================================================================
    automation = advanced.get("automation", {})
    if automation.get("enabled", False):
        config["automation_masking_enabled"] = True
        config["automation_hide_webdriver"] = automation.get("hide_webdriver", True)
        config["automation_hide_chrome_cdc"] = automation.get("hide_chrome_cdc", True)
        config["automation_hide_selenium"] = automation.get("hide_selenium", True)
        config["automation_hide_puppeteer"] = automation.get("hide_puppeteer", True)
        config["automation_hide_playwright"] = automation.get("hide_playwright", True)
        config["automation_fake_plugins"] = automation.get("fake_plugins", True)
        config["automation_fake_plugins_count"] = automation.get("fake_plugins_count", 5)
        config["automation_fake_mime_types"] = automation.get("fake_mime_types", True)
        config["automation_fake_chrome_runtime"] = automation.get("fake_chrome_runtime", True)
        config["automation_fake_chrome_app"] = automation.get("fake_chrome_app", True)
        config["automation_notification_permission"] = automation.get("notification_permission", "prompt")

    # =========================================================================
    # WebGPU
    # =========================================================================
    webgpu = advanced.get("webgpu", {})
    if webgpu.get("enabled", False):
        config["webgpu_enabled"] = True
        config["webgpu_vendor"] = webgpu.get("vendor", "NVIDIA Corporation")
        config["webgpu_architecture"] = webgpu.get("architecture", "Ampere")
        config["webgpu_device"] = webgpu.get("description", "NVIDIA GeForce RTX 3060")
        config["webgpu_description"] = webgpu.get("description", "NVIDIA GeForce RTX 3060")
        config["webgpu_vendor_id"] = webgpu.get("vendor_id", "0x10de")
        config["webgpu_device_id"] = webgpu.get("device_id", "0x2484")
        config["webgpu_features"] = webgpu.get("features", [
            "depth-clip-control", "depth32float-stencil8", "texture-compression-bc"
        ])
        limits = webgpu.get("limits", {})
        if isinstance(limits, dict):
            config["webgpu_limits"] = limits
        config["webgpu_noise_enabled"] = webgpu.get("noise_enabled", True)
        config["webgpu_noise_level"] = webgpu.get("noise_level", 0.0001)

    # =========================================================================
    # Port Scan Protection
    # =========================================================================
    port_scan = advanced.get("port_scan_protection", {})
    if port_scan.get("enabled", False):
        config["port_scan_protection_enabled"] = True
        config["port_scan_block_localhost"] = port_scan.get("block_localhost", True)
        config["port_scan_block_private_networks"] = port_scan.get("block_private_networks", True)
        config["port_scan_block_link_local"] = port_scan.get("block_link_local", True)
        config["port_scan_blocked_ports"] = port_scan.get("blocked_ports", [22, 3389, 5900, 5938, 6881])
        config["port_scan_allowed_ports"] = port_scan.get("allowed_ports", [])
        config["port_scan_whitelist_domains"] = port_scan.get("whitelist_domains", [])
        config["port_scan_fail_silently"] = port_scan.get("fail_silently", True)

    # =========================================================================
    # Battery
    # =========================================================================
    battery = advanced.get("battery", {})
    if battery.get("enabled", False):
        config["battery_enabled"] = True
        config["battery_level"] = battery.get("level", 1.0)
        config["battery_charging"] = battery.get("charging", True)
        config["battery_charging_time"] = battery.get("charging_time", 0)
        config["battery_discharging_time"] = battery.get("discharging_time", 0)  # 0 = Infinity
        config["battery_randomize_on_session"] = battery.get("randomize_on_session", False)

    # =========================================================================
    # Network Info
    # =========================================================================
    network = advanced.get("network_info", {})
    if network.get("enabled", False):
        config["network_info_enabled"] = True
        config["network_effective_type"] = network.get("effective_type", "4g")
        config["network_type"] = network.get("type", "wifi")
        config["network_downlink"] = network.get("downlink", 10.0)
        config["network_downlink_max"] = network.get("downlink_max", 100.0)
        config["network_rtt"] = network.get("rtt", 50)
        config["network_save_data"] = network.get("save_data", False)

    # =========================================================================
    # Sensors
    # =========================================================================
    sensors = advanced.get("sensors", {})
    if sensors.get("enabled", False):
        config["sensors_enabled"] = True

        accel = sensors.get("accelerometer", {})
        config["accelerometer_enabled"] = accel.get("enabled", False)
        config["accelerometer_x"] = accel.get("x", 0)
        config["accelerometer_y"] = accel.get("y", 9.8)
        config["accelerometer_z"] = accel.get("z", 0)
        config["accelerometer_noise"] = accel.get("add_noise", True)
        config["accelerometer_noise_amplitude"] = accel.get("noise_amplitude", 0.1)

        gyro = sensors.get("gyroscope", {})
        config["gyroscope_enabled"] = gyro.get("enabled", False)
        config["gyroscope_x"] = gyro.get("x", 0)
        config["gyroscope_y"] = gyro.get("y", 0)
        config["gyroscope_z"] = gyro.get("z", 0)
        config["gyroscope_noise"] = gyro.get("add_noise", True)
        config["gyroscope_noise_amplitude"] = gyro.get("noise_amplitude", 0.01)

        mag = sensors.get("magnetometer", {})
        config["magnetometer_enabled"] = mag.get("enabled", False)
        config["magnetometer_x"] = mag.get("x", 0)
        config["magnetometer_y"] = mag.get("y", 0)
        config["magnetometer_z"] = mag.get("z", -45)

        config["device_motion_enabled"] = sensors.get("device_motion_enabled", False)
        config["device_orientation_enabled"] = sensors.get("device_orientation_enabled", False)

    # =========================================================================
    # Preferences (prefers-* media queries)
    # =========================================================================
    preferences = advanced.get("preferences", {})
    if preferences.get("enabled", False):
        config["preferences_enabled"] = True
        config["preferences_color_scheme"] = preferences.get("color_scheme", "light")
        config["preferences_reduced_motion"] = preferences.get("reduced_motion", "no-preference")
        config["preferences_contrast"] = preferences.get("contrast", "no-preference")
        config["preferences_reduced_transparency"] = preferences.get("reduced_transparency", "no-preference")
        config["preferences_forced_colors"] = preferences.get("forced_colors", "none")
        config["preferences_reduced_data"] = preferences.get("reduced_data", "no-preference")

    # =========================================================================
    # Permissions
    # =========================================================================
    permissions = advanced.get("permissions", {})
    if permissions.get("enabled", False):
        config["permissions_enabled"] = True
        config["permission_geolocation"] = permissions.get("geolocation", "prompt")
        config["permission_notifications"] = permissions.get("notifications", "prompt")
        config["permission_push"] = permissions.get("push", "prompt")
        config["permission_midi"] = permissions.get("midi", "granted")
        config["permission_camera"] = permissions.get("camera", "prompt")
        config["permission_microphone"] = permissions.get("microphone", "prompt")
        config["permission_clipboard_read"] = permissions.get("clipboard_read", "prompt")
        config["permission_clipboard_write"] = permissions.get("clipboard_write", "granted")
        config["permission_persistent_storage"] = permissions.get("persistent_storage", "prompt")
        config["permission_screen_wake_lock"] = permissions.get("screen_wake_lock", "prompt")
        config["permission_accelerometer"] = permissions.get("accelerometer", "granted")
        config["permission_gyroscope"] = permissions.get("gyroscope", "granted")
        config["permission_magnetometer"] = permissions.get("magnetometer", "granted")
        config["permission_ambient_light_sensor"] = permissions.get("ambient_light_sensor", "granted")

    # =========================================================================
    # Speech Synthesis
    # =========================================================================
    speech = advanced.get("speech_synthesis", {})
    if speech.get("enabled", False):
        config["speech_enabled"] = True
        config["speech_voices"] = speech.get("voices", [])
        config["speech_match_os"] = speech.get("match_os", True)

    # =========================================================================
    # DRM
    # =========================================================================
    drm = advanced.get("drm", {})
    if drm.get("enabled", False):
        config["drm_enabled"] = True
        config["drm_widevine"] = drm.get("widevine_enabled", True)
        config["drm_widevine_level"] = drm.get("widevine_level", "L1")
        config["drm_playready"] = drm.get("playready_enabled", False)
        config["drm_fairplay"] = drm.get("fairplay_enabled", False)
        config["drm_clearkey"] = drm.get("clearkey_enabled", True)
        config["drm_video_robustness"] = drm.get("video_robustness", "SW_SECURE_CRYPTO")
        config["drm_audio_robustness"] = drm.get("audio_robustness", "SW_SECURE_CRYPTO")

    # =========================================================================
    # Privacy Mode
    # =========================================================================
    privacy = advanced.get("privacy_mode", {})
    if privacy.get("enabled", False):
        config["privacy_mode_enabled"] = True
        config["privacy_hide_reduced_storage"] = privacy.get("hide_reduced_storage", True)
        config["privacy_fake_storage_estimate"] = privacy.get("fake_storage_estimate", True)
        config["privacy_fake_storage_quota"] = privacy.get("fake_storage_quota_bytes", 10737418240)
        config["privacy_fake_storage_usage"] = privacy.get("fake_storage_usage_bytes", 0)
        config["privacy_normalize_indexeddb"] = privacy.get("normalize_indexeddb", True)
        config["privacy_normalize_service_workers"] = privacy.get("normalize_service_workers", True)

    # =========================================================================
    # Display
    # =========================================================================
    display = advanced.get("display", {})
    if display.get("enabled", False):
        config["display_enabled"] = True
        config["display_color_depth"] = display.get("color_depth", 24)
        config["display_pixel_depth"] = display.get("pixel_depth", 24)
        config["display_color_gamut"] = display.get("color_gamut", "srgb")
        config["display_hdr_enabled"] = display.get("hdr_enabled", False)
        config["display_dynamic_range"] = display.get("dynamic_range", "standard")
        if display.get("device_pixel_ratio") is not None:
            config["display_device_pixel_ratio"] = display.get("device_pixel_ratio")

    # =========================================================================
    # Hardware Noise (unified noise settings)
    # =========================================================================
    hw_noise = advanced.get("hardware_noise", {})
    if hw_noise.get("enabled", False):
        config["hardware_noise_enabled"] = True
        config["hardware_noise_canvas"] = hw_noise.get("canvas_noise", 0.0001)
        config["hardware_noise_webgl"] = hw_noise.get("webgl_noise", 0.0001)
        config["hardware_noise_audio"] = hw_noise.get("audio_noise", 0.0001)
        config["hardware_noise_webgpu"] = hw_noise.get("webgpu_noise", 0.0001)
        config["hardware_noise_clientrects"] = hw_noise.get("clientrects_noise", 0.1)
        config["hardware_noise_use_session_seed"] = hw_noise.get("use_session_seed", True)
        config["hardware_noise_use_profile_seed"] = hw_noise.get("use_profile_seed", True)

        # Bridge unified noise settings into existing template knobs
        config["webgl_noise_intensity"] = hw_noise.get("webgl_noise", 0.0001)
        config["audio_noise_intensity"] = hw_noise.get("audio_noise", 0.0001)
        config["clientrects_noise"] = hw_noise.get("clientrects_noise", 0.1)
        config["webgpu_noise_level"] = hw_noise.get("webgpu_noise", 0.0001)
        config["canvas_noise_level"] = _map_canvas_noise_level(hw_noise.get("canvas_noise"))

    # =========================================================================
    # Media Codecs
    # =========================================================================
    media_codecs = advanced.get("media_codecs", {})
    if media_codecs.get("enabled", False):
        config["media_codecs_enabled"] = True
        def _codec_value(key: str, default: bool) -> bool:
            return media_codecs.get(f"{key}_supported", media_codecs.get(key, default))
        # Video codecs
        config["codec_h264"] = _codec_value("h264", True)
        config["codec_h265"] = _codec_value("h265", False)
        config["codec_vp8"] = _codec_value("vp8", True)
        config["codec_vp9"] = _codec_value("vp9", True)
        config["codec_av1"] = _codec_value("av1", True)
        config["codec_theora"] = _codec_value("theora", False)
        # Audio codecs
        config["codec_aac"] = _codec_value("aac", True)
        config["codec_opus"] = _codec_value("opus", True)
        config["codec_vorbis"] = _codec_value("vorbis", True)
        config["codec_mp3"] = _codec_value("mp3", True)
        config["codec_flac"] = _codec_value("flac", True)
        config["codec_ac3"] = _codec_value("ac3", False)
        config["codec_eac3"] = _codec_value("eac3", False)

    # =========================================================================
    # Keyboard Layout
    # =========================================================================
    keyboard = advanced.get("keyboard_layout", {})
    if keyboard.get("enabled", False):
        config["keyboard_layout_enabled"] = True
        config["keyboard_layout"] = keyboard.get("layout", "US")
        config["keyboard_language"] = keyboard.get("language", "en")

    return config


def generate_config_js(
    techniques: dict[str, Any],
    advanced_config: dict[str, Any] | None = None,
) -> str:
    """
    Generate JavaScript code to set up the config object.

    Args:
        techniques: Dict of technique configurations
        advanced_config: Dict of advanced feature configurations

    Returns:
        JavaScript code as string
    """
    # Convert techniques to browser config format
    config = {}

    # Process advanced config first (if provided)
    if advanced_config:
        config.update(_generate_advanced_config(advanced_config))

    # Canvas
    canvas = techniques.get("canvas", {})
    if canvas.get("enabled", False):
        config["canvas_noise_level"] = canvas.get("noise_level", "medium")

    # WebGL
    webgl = techniques.get("webgl", {})
    if webgl.get("enabled", False):
        if webgl.get("vendor_override"):
            config["webgl_vendor"] = webgl.get("vendor", "Google Inc. (NVIDIA)")
            config["webgl_unmasked_vendor"] = webgl.get("unmasked_vendor", "NVIDIA Corporation")
        if webgl.get("renderer_override"):
            config["webgl_renderer"] = webgl.get("renderer", "ANGLE (NVIDIA, NVIDIA GeForce GTX 1080 Direct3D11 vs_5_0 ps_5_0, D3D11)")
            config["webgl_unmasked_renderer"] = webgl.get("unmasked_renderer", "NVIDIA GeForce GTX 1080/PCIe/SSE2")
        config["webgl_shader_noise"] = webgl.get("shader_noise", True)
        config["webgl_noise_intensity"] = webgl.get("noise_intensity", 0.0001)

    # Audio
    audio = techniques.get("audio", {})
    if audio.get("enabled", False):
        config["audio_enabled"] = True
        config["audio_noise_intensity"] = audio.get("noise_intensity", 0.0001)
    else:
        config["audio_enabled"] = False

    # Navigator
    nav = techniques.get("navigator", {})
    if nav.get("enabled", False):
        config["nav_webdriver"] = not nav.get("hide_webdriver", True)
        if nav.get("platform_override"):
            config["nav_platform"] = nav.get("platform", "Win32")
        if nav.get("hardware_concurrency_override"):
            config["nav_hardware_concurrency"] = nav.get("hardware_concurrency", 8)
        if nav.get("device_memory_override"):
            config["nav_device_memory"] = nav.get("device_memory", 8)
        if nav.get("language_override"):
            config["nav_language"] = nav.get("language", "en-US")
            config["nav_languages"] = nav.get("languages", ["en-US", "en"])
        if nav.get("max_touch_points") is not None:
            config["nav_max_touch_points"] = nav.get("max_touch_points")
        # Do Not Track - returns "1" if enabled, null if not
        if nav.get("do_not_track"):
            config["nav_do_not_track"] = "1"
        config["nav_fake_battery"] = nav.get("fake_battery", False)
        config["nav_hide_permissions"] = nav.get("hide_permissions", False)

    # ClientRects
    clientrects = techniques.get("clientrects", {})
    if clientrects.get("enabled", False):
        config["clientrects_enabled"] = True
        config["clientrects_noise"] = clientrects.get("noise_level", 0.1)
    else:
        config["clientrects_enabled"] = False

    # Fonts
    fonts = techniques.get("fonts", {})
    if fonts.get("enabled", False):
        config["fonts_enabled"] = True
        allowed_fonts = fonts.get("allowed_fonts", [])
        font_count = fonts.get("font_count")

        # If no allowed_fonts specified but font_count is set, generate a list
        if not allowed_fonts and font_count and font_count > 0:
            allowed_fonts = _generate_font_list(font_count)

        config["fonts_allowed"] = allowed_fonts
    else:
        config["fonts_enabled"] = False

    # Media
    media = techniques.get("media", {})
    if media.get("enabled", False):
        config["media_enabled"] = True
        config["media_microphones"] = media.get("microphones", 1)
        config["media_cameras"] = media.get("cameras", 1)
        config["media_speakers"] = media.get("speakers", 1)
    else:
        config["media_enabled"] = False

    # WebRTC
    webrtc = techniques.get("webrtc", {})
    webrtc_enabled = webrtc.get("enabled", True)  # Default to True for backwards compatibility
    webrtc_mode = webrtc.get("mode", "basic_alter")

    # If enabled=false, treat as disabled mode
    if not webrtc_enabled:
        config["webrtc_mode"] = "disabled"
    elif webrtc_mode != "real":
        config["webrtc_mode"] = webrtc_mode
        config["webrtc_public_ip"] = webrtc.get("public_ip")
        config["webrtc_local_ip"] = webrtc.get("local_ip")
        config["webrtc_remove_candidates"] = webrtc.get("remove_candidates", False)
        config["webrtc_no_stun"] = webrtc.get("no_stun", False)
    else:
        config["webrtc_mode"] = "real"

    return f"""
// Anti-Detection Configuration
(function() {{
    'use strict';
    window.__sb_config = {json.dumps(config, indent=2)};
}})();
"""


def generate_anti_detect_script(
    seed: str | None = None,
    techniques: dict[str, Any] | None = None,
    advanced_config: dict[str, Any] | None = None,
    aggressiveness: str = "balanced",
) -> str:
    """
    Generate complete anti-detection JavaScript code.

    Args:
        seed: Seed for deterministic RNG (generated if not provided)
        techniques: Dict of technique configurations
        advanced_config: Dict of advanced feature configurations
        aggressiveness: Preset to use if techniques not provided

    Returns:
        Complete JavaScript code as string
    """
    # If no techniques provided, use preset
    if techniques is None:
        preset = get_preset(aggressiveness)
        if preset:
            techniques = preset.get("techniques", {})
        else:
            techniques = BALANCED_PRESET.get("techniques", {})

    # Generate seed if not provided
    if not seed:
        from src.anti_detect.seed_manager import generate_seed
        seed = generate_seed()

    # Build the complete script
    scripts = []

    # 1. Config must come first (includes both techniques and advanced config)
    scripts.append(generate_config_js(techniques, advanced_config))

    # 2. Seed manager (RNG) must come second
    scripts.append(generate_seed_manager_js(seed))

    # 3. Add enabled templates for base techniques
    canvas = techniques.get("canvas", {})
    if canvas.get("enabled", False):
        scripts.append(load_template("canvas"))

    webgl = techniques.get("webgl", {})
    if webgl.get("enabled", False):
        scripts.append(load_template("webgl"))

    audio = techniques.get("audio", {})
    if audio.get("enabled", False):
        scripts.append(load_template("audio"))

    nav = techniques.get("navigator", {})
    if nav.get("enabled", False):
        scripts.append(load_template("navigator"))

    clientrects = techniques.get("clientrects", {})
    if clientrects.get("enabled", False):
        scripts.append(load_template("clientrects"))

    fonts = techniques.get("fonts", {})
    if fonts.get("enabled", False):
        scripts.append(load_template("fonts"))

    media = techniques.get("media", {})
    if media.get("enabled", False):
        scripts.append(load_template("media"))

    webrtc = techniques.get("webrtc", {})
    # Load webrtc template if: enabled=false (to disable), OR mode is not "real" (to control)
    webrtc_enabled = webrtc.get("enabled", True)
    webrtc_mode = webrtc.get("mode", "real")
    if not webrtc_enabled or webrtc_mode != "real":
        scripts.append(load_template("webrtc"))

    # 4. Add enabled templates for advanced features
    if advanced_config:
        scripts.extend(_load_advanced_templates(advanced_config))

    # Combine all scripts
    combined = "\n\n".join(filter(None, scripts))

    # Determine if advanced features are enabled for header comment
    advanced_enabled = bool(advanced_config and any(
        advanced_config.get(key, {}).get("enabled", False)
        for key in advanced_config
        if isinstance(advanced_config.get(key), dict)
    ))

    # Wrap in IIFE for safety
    return f"""
// SuperBrowser Anti-Detection Script
// Seed: {seed}
// Aggressiveness: {aggressiveness}
// Advanced Features: {"enabled" if advanced_enabled else "disabled"}
// Generated at: {datetime.now(UTC).isoformat()}Z
{combined}

// Mark as loaded
window.__sb_anti_detect_loaded = true;
window.__sb_anti_detect_seed = '{seed}';
"""


def _load_advanced_templates(advanced_config: dict[str, Any]) -> list[str]:
    """
    Load advanced feature templates based on configuration.

    Args:
        advanced_config: Advanced features configuration dict

    Returns:
        List of JavaScript template strings
    """
    templates = []

    # Client Hints (Priority 1 - Critical)
    client_hints = advanced_config.get("client_hints", {})
    if client_hints.get("enabled", False):
        templates.append(load_template("client_hints"))

    # Automation Masking (Priority 1 - Critical)
    automation = advanced_config.get("automation", {})
    if automation.get("enabled", False):
        templates.append(load_template("automation"))

    # WebGPU (Priority 1 - Critical)
    webgpu = advanced_config.get("webgpu", {})
    if webgpu.get("enabled", False):
        templates.append(load_template("webgpu"))

    # Port Scan Protection (Priority 1 - Critical)
    port_scan = advanced_config.get("port_scan_protection", {})
    if port_scan.get("enabled", False):
        templates.append(load_template("port_scan_protection"))

    # Battery (Priority 2 - High)
    battery = advanced_config.get("battery", {})
    if battery.get("enabled", False):
        templates.append(load_template("battery"))

    # Sensors (Priority 2 - High)
    sensors = advanced_config.get("sensors", {})
    if sensors.get("enabled", False):
        templates.append(load_template("sensors"))

    # Network Info (Priority 2 - High)
    network = advanced_config.get("network_info", {})
    if network.get("enabled", False):
        templates.append(load_template("network_info"))

    # Preferences (Priority 3 - Medium)
    preferences = advanced_config.get("preferences", {})
    if preferences.get("enabled", False):
        templates.append(load_template("preferences"))

    # Permissions (Priority 3 - Medium)
    permissions = advanced_config.get("permissions", {})
    if permissions.get("enabled", False):
        templates.append(load_template("permissions"))

    # Speech Synthesis (Priority 3 - Medium)
    speech = advanced_config.get("speech_synthesis", {})
    if speech.get("enabled", False):
        templates.append(load_template("speech"))

    # DRM (Priority 3 - Medium)
    drm = advanced_config.get("drm", {})
    if drm.get("enabled", False):
        templates.append(load_template("drm"))

    # Privacy Mode (Priority 3 - Medium)
    privacy = advanced_config.get("privacy_mode", {})
    if privacy.get("enabled", False):
        templates.append(load_template("privacy_mode"))

    # Display (Priority 3 - Medium)
    display = advanced_config.get("display", {})
    if display.get("enabled", False):
        templates.append(load_template("display"))

    # Media Codecs (Priority 3 - Medium)
    media_codecs = advanced_config.get("media_codecs", {})
    if media_codecs.get("enabled", False):
        templates.append(load_template("media_codecs"))

    # Keyboard Layout (Priority 3 - Medium)
    keyboard = advanced_config.get("keyboard_layout", {})
    if keyboard.get("enabled", False):
        templates.append(load_template("keyboard_layout"))

    return templates


def generate_minimal_script(seed: str) -> str:
    """
    Generate a minimal anti-detection script with just the seed manager.
    Useful for testing seed determinism.

    Args:
        seed: Seed string

    Returns:
        JavaScript code with seed manager only
    """
    return generate_seed_manager_js(seed)
