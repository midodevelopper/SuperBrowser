"""
Fingerprint Comparison Test

Compares profile settings with actual browser fingerprint values.
Run this test to verify anti-detection scripts are working correctly.

Usage:
    python tests/fingerprint_comparison_test.py [profile_name]

    Default profile: "profile 1"
"""

import asyncio
import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.playwright_manager import PlaywrightManager
from src.db.profile_repository import ProfileRepository


async def get_browser_fingerprint(page) -> dict:
    """Extract all fingerprint values from the browser."""

    fingerprint = {}

    # Basic Navigator
    fingerprint['user_agent'] = await page.evaluate('navigator.userAgent')
    fingerprint['platform'] = await page.evaluate('navigator.platform')
    fingerprint['hardware_concurrency'] = await page.evaluate('navigator.hardwareConcurrency')
    fingerprint['device_memory'] = await page.evaluate('navigator.deviceMemory')
    fingerprint['languages'] = await page.evaluate('navigator.languages')
    fingerprint['language'] = await page.evaluate('navigator.language')
    fingerprint['do_not_track'] = await page.evaluate('navigator.doNotTrack')
    fingerprint['webdriver'] = await page.evaluate('navigator.webdriver')
    fingerprint['vendor'] = await page.evaluate('navigator.vendor')
    fingerprint['max_touch_points'] = await page.evaluate('navigator.maxTouchPoints')
    fingerprint['cookie_enabled'] = await page.evaluate('navigator.cookieEnabled')

    # Screen
    fingerprint['screen_width'] = await page.evaluate('screen.width')
    fingerprint['screen_height'] = await page.evaluate('screen.height')
    fingerprint['screen_avail_width'] = await page.evaluate('screen.availWidth')
    fingerprint['screen_avail_height'] = await page.evaluate('screen.availHeight')
    fingerprint['screen_color_depth'] = await page.evaluate('screen.colorDepth')
    fingerprint['screen_pixel_depth'] = await page.evaluate('screen.pixelDepth')

    # Viewport
    fingerprint['viewport_width'] = await page.evaluate('window.innerWidth')
    fingerprint['viewport_height'] = await page.evaluate('window.innerHeight')
    fingerprint['device_pixel_ratio'] = await page.evaluate('window.devicePixelRatio')

    # WebGL
    try:
        webgl_info = await page.evaluate('''() => {
            const canvas = document.createElement('canvas');
            const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
            if (!gl) return null;

            const debugInfo = gl.getExtension('WEBGL_debug_renderer_info');
            return {
                vendor: gl.getParameter(gl.VENDOR),
                renderer: gl.getParameter(gl.RENDERER),
                unmasked_vendor: debugInfo ? gl.getParameter(debugInfo.UNMASKED_VENDOR_WEBGL) : null,
                unmasked_renderer: debugInfo ? gl.getParameter(debugInfo.UNMASKED_RENDERER_WEBGL) : null,
                version: gl.getParameter(gl.VERSION),
                shading_language_version: gl.getParameter(gl.SHADING_LANGUAGE_VERSION),
            };
        }''')
        fingerprint['webgl'] = webgl_info
    except:
        fingerprint['webgl'] = None

    # Timezone
    fingerprint['timezone'] = await page.evaluate('Intl.DateTimeFormat().resolvedOptions().timeZone')
    fingerprint['timezone_offset'] = await page.evaluate('new Date().getTimezoneOffset()')

    # Media Devices
    try:
        media_devices = await page.evaluate('''async () => {
            try {
                const devices = await navigator.mediaDevices.enumerateDevices();
                return {
                    microphones: devices.filter(d => d.kind === 'audioinput').length,
                    cameras: devices.filter(d => d.kind === 'videoinput').length,
                    speakers: devices.filter(d => d.kind === 'audiooutput').length,
                };
            } catch {
                return null;
            }
        }''')
        fingerprint['media_devices'] = media_devices
    except:
        fingerprint['media_devices'] = None

    # Plugins
    fingerprint['plugins_count'] = await page.evaluate('navigator.plugins.length')

    # Connection
    try:
        connection = await page.evaluate('''() => {
            if (!navigator.connection) return null;
            return {
                effective_type: navigator.connection.effectiveType,
                downlink: navigator.connection.downlink,
                rtt: navigator.connection.rtt,
            };
        }''')
        fingerprint['connection'] = connection
    except:
        fingerprint['connection'] = None

    return fingerprint


def compare_settings(saved: dict, actual: dict) -> list:
    """Compare saved profile settings with actual browser values."""

    results = []

    # User Agent
    saved_ua = saved.get('user_agent', '')
    results.append({
        'setting': 'User Agent',
        'saved': saved_ua[:60] + '...' if len(saved_ua) > 60 else saved_ua,
        'actual': actual['user_agent'][:60] + '...' if len(actual['user_agent']) > 60 else actual['user_agent'],
        'match': saved_ua == actual['user_agent'],
    })

    # Screen Resolution
    vp = saved.get('viewport', {})
    results.append({
        'setting': 'Screen Width',
        'saved': vp.get('width'),
        'actual': actual['screen_width'],
        'match': vp.get('width') == actual['screen_width'],
    })
    results.append({
        'setting': 'Screen Height',
        'saved': vp.get('height'),
        'actual': actual['screen_height'],
        'match': vp.get('height') == actual['screen_height'],
    })
    results.append({
        'setting': 'Device Pixel Ratio',
        'saved': vp.get('devicePixelRatio'),
        'actual': actual['device_pixel_ratio'],
        'match': vp.get('devicePixelRatio') == actual['device_pixel_ratio'],
    })

    # Navigator
    nav = saved.get('navigator', {})
    results.append({
        'setting': 'Platform',
        'saved': nav.get('platform'),
        'actual': actual['platform'],
        'match': nav.get('platform') == actual['platform'],
    })
    results.append({
        'setting': 'Hardware Concurrency',
        'saved': nav.get('hardware_concurrency'),
        'actual': actual['hardware_concurrency'],
        'match': nav.get('hardware_concurrency') == actual['hardware_concurrency'],
    })
    results.append({
        'setting': 'Device Memory',
        'saved': nav.get('device_memory'),
        'actual': actual['device_memory'],
        'match': nav.get('device_memory') == actual['device_memory'],
    })
    results.append({
        'setting': 'Languages',
        'saved': nav.get('languages'),
        'actual': actual['languages'],
        'match': nav.get('languages') == list(actual['languages']) if actual['languages'] else False,
    })
    results.append({
        'setting': 'Do Not Track',
        'saved': nav.get('do_not_track'),
        'actual': actual['do_not_track'],
        'match': str(nav.get('do_not_track', False)).lower() == str(actual['do_not_track']).lower() if actual['do_not_track'] else nav.get('do_not_track') == False,
    })

    # Webdriver (should be hidden)
    results.append({
        'setting': 'Webdriver Hidden',
        'saved': 'false (should be hidden)',
        'actual': actual['webdriver'],
        'match': actual['webdriver'] == False,
    })

    # WebGL
    webgl_saved = saved.get('webgl', {})
    webgl_actual = actual.get('webgl', {}) or {}
    if webgl_saved.get('enabled'):
        results.append({
            'setting': 'WebGL Vendor',
            'saved': webgl_saved.get('vendor'),
            'actual': webgl_actual.get('vendor'),
            'match': webgl_saved.get('vendor') == webgl_actual.get('vendor') if webgl_saved.get('vendor_override') else True,
        })
        results.append({
            'setting': 'WebGL Unmasked Vendor',
            'saved': webgl_saved.get('unmasked_vendor'),
            'actual': webgl_actual.get('unmasked_vendor'),
            'match': webgl_saved.get('unmasked_vendor') == webgl_actual.get('unmasked_vendor') if webgl_saved.get('vendor_override') else True,
        })

    # Media Devices
    media_saved = saved.get('media', {})
    media_actual = actual.get('media_devices', {}) or {}
    if media_saved.get('enabled', True):
        results.append({
            'setting': 'Microphones',
            'saved': media_saved.get('microphones'),
            'actual': media_actual.get('microphones'),
            'match': media_saved.get('microphones') == media_actual.get('microphones'),
        })
        results.append({
            'setting': 'Cameras',
            'saved': media_saved.get('cameras'),
            'actual': media_actual.get('cameras'),
            'match': media_saved.get('cameras') == media_actual.get('cameras'),
        })
        results.append({
            'setting': 'Speakers',
            'saved': media_saved.get('speakers'),
            'actual': media_actual.get('speakers'),
            'match': media_saved.get('speakers') == media_actual.get('speakers'),
        })

    return results


async def run_test(profile_name: str = "profile 1"):
    """Run the fingerprint comparison test."""

    print("=" * 80)
    print("FINGERPRINT COMPARISON TEST")
    print("=" * 80)

    # Get profile
    profiles, _ = await ProfileRepository.get_all(limit=100)
    profile = next((p for p in profiles if p.name == profile_name), None)

    if not profile:
        print(f"ERROR: Profile '{profile_name}' not found!")
        print("Available profiles:")
        for p in profiles:
            print(f"  - {p.name}")
        return

    saved_config = profile.config_json or {}

    print(f"\nProfile: {profile.name} ({profile.id})")
    print(f"User Data Dir: {profile.user_data_dir}")

    # Print saved settings
    print("\n" + "=" * 80)
    print("SAVED PROFILE SETTINGS")
    print("=" * 80)

    print(f"\nUser Agent: {saved_config.get('user_agent', 'NOT SET')}")
    vp = saved_config.get('viewport', {})
    print(f"Screen: {vp.get('width')}x{vp.get('height')} @ {vp.get('devicePixelRatio')}x DPR")
    nav = saved_config.get('navigator', {})
    print(f"Platform: {nav.get('platform')}")
    print(f"Hardware Concurrency: {nav.get('hardware_concurrency')}")
    print(f"Device Memory: {nav.get('device_memory')}")
    print(f"Languages: {nav.get('languages')}")
    print(f"Do Not Track: {nav.get('do_not_track')}")
    webgl = saved_config.get('webgl', {})
    print(f"WebGL Vendor: {webgl.get('vendor')}")
    print(f"WebGL Unmasked Vendor: {webgl.get('unmasked_vendor')}")
    media = saved_config.get('media', {})
    print(f"Media Devices: {media.get('microphones')} mic, {media.get('cameras')} cam, {media.get('speakers')} spk")

    # Launch browser
    print("\n" + "=" * 80)
    print("LAUNCHING BROWSER...")
    print("=" * 80)

    manager = PlaywrightManager()

    try:
        run_id = await manager.launch_profile(profile, headless=False)
        print(f"Browser launched! Run ID: {run_id}")

        # Wait for browser to be ready
        await asyncio.sleep(3)

        context = await manager.get_context(profile.id)
        if not context or not context.pages:
            print("ERROR: No browser context/pages available")
            return

        page = context.pages[0]

        # Test on browserleaks.com
        print("\n" + "-" * 40)
        print("Testing on: browserleaks.com/javascript")
        print("-" * 40)

        await page.goto('https://browserleaks.com/javascript', wait_until='networkidle')
        await asyncio.sleep(2)

        # Get fingerprint
        actual_fingerprint = await get_browser_fingerprint(page)

        # Print actual values
        print("\n" + "=" * 80)
        print("ACTUAL BROWSER VALUES")
        print("=" * 80)

        print(f"\nUser Agent: {actual_fingerprint['user_agent']}")
        print(f"Screen: {actual_fingerprint['screen_width']}x{actual_fingerprint['screen_height']} @ {actual_fingerprint['device_pixel_ratio']}x DPR")
        print(f"Platform: {actual_fingerprint['platform']}")
        print(f"Hardware Concurrency: {actual_fingerprint['hardware_concurrency']}")
        print(f"Device Memory: {actual_fingerprint['device_memory']}")
        print(f"Languages: {actual_fingerprint['languages']}")
        print(f"Do Not Track: {actual_fingerprint['do_not_track']}")
        print(f"Webdriver: {actual_fingerprint['webdriver']}")
        if actual_fingerprint['webgl']:
            print(f"WebGL Vendor: {actual_fingerprint['webgl'].get('vendor')}")
            print(f"WebGL Unmasked Vendor: {actual_fingerprint['webgl'].get('unmasked_vendor')}")
            print(f"WebGL Renderer: {actual_fingerprint['webgl'].get('renderer')}")
            print(f"WebGL Unmasked Renderer: {actual_fingerprint['webgl'].get('unmasked_renderer')}")
        if actual_fingerprint['media_devices']:
            md = actual_fingerprint['media_devices']
            print(f"Media Devices: {md.get('microphones')} mic, {md.get('cameras')} cam, {md.get('speakers')} spk")

        # Compare
        print("\n" + "=" * 80)
        print("COMPARISON RESULTS")
        print("=" * 80)

        comparison = compare_settings(saved_config, actual_fingerprint)

        passed = 0
        failed = 0

        print(f"\n{'Setting':<25} {'Saved':<25} {'Actual':<25} {'Match':<10}")
        print("-" * 85)

        for item in comparison:
            saved_val = str(item['saved'])[:22] + '...' if len(str(item['saved'])) > 25 else str(item['saved'])
            actual_val = str(item['actual'])[:22] + '...' if len(str(item['actual'])) > 25 else str(item['actual'])
            match_str = "PASS" if item['match'] else "FAIL"

            if item['match']:
                passed += 1
            else:
                failed += 1

            print(f"{item['setting']:<25} {saved_val:<25} {actual_val:<25} {match_str:<10}")

        # Summary
        print("\n" + "=" * 80)
        print("TEST SUMMARY")
        print("=" * 80)
        print(f"\nTotal Tests: {passed + failed}")
        print(f"Passed: {passed}")
        print(f"Failed: {failed}")
        print(f"Success Rate: {passed / (passed + failed) * 100:.1f}%")

        if failed > 0:
            print("\n*** ANTI-DETECTION SCRIPT NEEDS FIXING ***")
            print("The following settings are not being applied correctly:")
            for item in comparison:
                if not item['match']:
                    print(f"  - {item['setting']}: expected {item['saved']}, got {item['actual']}")
        else:
            print("\n*** ALL TESTS PASSED ***")

        # Test on iphey.com
        print("\n" + "-" * 40)
        print("Testing on: iphey.com")
        print("-" * 40)

        await page.goto('https://iphey.com/', wait_until='networkidle')
        await asyncio.sleep(5)

        # Take screenshot
        screenshot_path = Path(__file__).parent / "fingerprint_test_iphey.png"
        await page.screenshot(path=str(screenshot_path), full_page=True)
        print(f"Screenshot saved: {screenshot_path}")

        # Keep browser open for manual inspection
        print("\n" + "=" * 80)
        print("Browser open for 30 seconds for manual inspection...")
        print("=" * 80)
        await asyncio.sleep(30)

        await manager.stop_profile(profile.id)
        print("\nProfile stopped.")

    except Exception as e:
        import traceback
        print(f"\nERROR: {e}")
        traceback.print_exc()

    finally:
        await manager.shutdown()


if __name__ == "__main__":
    profile_name = sys.argv[1] if len(sys.argv) > 1 else "profile 1"
    asyncio.run(run_test(profile_name))
