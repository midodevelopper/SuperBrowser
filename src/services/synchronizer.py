"""
Profile Synchronizer Service

Mirrors input events (mouse, keyboard, scroll, navigation) from a master
profile to follower profiles using Chrome DevTools Protocol.

Improved implementation uses CDP Runtime.addBinding for low-latency
event capture and native CDP Input.dispatch* methods for replay.
"""

import asyncio
import json
import random
from datetime import datetime
from typing import Any, Callable

import structlog
from playwright.async_api import BrowserContext, CDPSession, Page

from src.db.synchronizer_repository import SynchronizerRepository, SynchronizerSession
from src.core.playwright_manager import PlaywrightManager

logger = structlog.get_logger(__name__)

# CDP Input button mapping
CDP_MOUSE_BUTTONS = {
    0: "left",
    1: "middle",
    2: "right",
}

# Key code to text mapping for special keys
SPECIAL_KEYS = {
    "Enter": "\r",
    "Tab": "\t",
    "Backspace": "",
    "Delete": "",
    "Escape": "",
    "ArrowUp": "",
    "ArrowDown": "",
    "ArrowLeft": "",
    "ArrowRight": "",
}


class SynchronizerError(Exception):
    """Base exception for synchronizer errors."""
    pass


class SessionNotFoundError(SynchronizerError):
    """Session not found."""
    pass


class ProfileNotRunningError(SynchronizerError):
    """Required profile is not running."""
    pass


class SessionAlreadyActiveError(SynchronizerError):
    """Session is already active."""
    pass


class ProfileSynchronizer:
    """
    Profile Synchronizer - Mirrors input across browser profiles.

    Uses Chrome DevTools Protocol to:
    - Capture input events from master profile
    - Replay events to follower profiles with optional delay variance
    """

    def __init__(self, playwright_manager: PlaywrightManager | None = None):
        self._manager = playwright_manager or PlaywrightManager()
        self._active_sessions: dict[str, dict[str, Any]] = {}  # session_id -> session state
        self._cdp_sessions: dict[str, CDPSession] = {}  # profile_id -> cdp session

    async def start_session(self, session_id: str) -> bool:
        """
        Start synchronizing a session.

        Args:
            session_id: Session ID to start

        Returns:
            True if started successfully

        Raises:
            SessionNotFoundError: If session doesn't exist
            ProfileNotRunningError: If master or any follower isn't running
            SessionAlreadyActiveError: If session is already active
        """
        # Get session config
        session = await SynchronizerRepository.get_by_id(session_id)
        if not session:
            raise SessionNotFoundError(f"Session {session_id} not found")

        if session_id in self._active_sessions:
            raise SessionAlreadyActiveError(f"Session {session_id} is already active")

        # Verify all profiles are running
        master_context = self._manager._contexts.get(session.master_profile_id)
        if not master_context:
            raise ProfileNotRunningError(
                f"Master profile {session.master_profile_id} is not running"
            )

        follower_contexts = []
        for follower_id in session.follower_profile_ids:
            ctx = self._manager._contexts.get(follower_id)
            if not ctx:
                raise ProfileNotRunningError(f"Follower profile {follower_id} is not running")
            follower_contexts.append((follower_id, ctx))

        # Get master page (first page)
        if not master_context.pages:
            raise ProfileNotRunningError("Master profile has no open pages")
        master_page = master_context.pages[0]

        # Create CDP session for master
        master_cdp = await master_page.context.new_cdp_session(master_page)
        self._cdp_sessions[session.master_profile_id] = master_cdp

        # Create CDP sessions for followers
        follower_cdps = []
        for follower_id, ctx in follower_contexts:
            if ctx.pages:
                follower_page = ctx.pages[0]
                follower_cdp = await ctx.new_cdp_session(follower_page)
                self._cdp_sessions[follower_id] = follower_cdp
                follower_cdps.append((follower_id, follower_cdp, follower_page))

        # Store session state
        self._active_sessions[session_id] = {
            "session": session,
            "master_page": master_page,
            "master_cdp": master_cdp,
            "follower_cdps": follower_cdps,
            "running": True,
        }

        # Set up event handlers
        await self._setup_event_handlers(session_id)

        # Update status in DB
        await SynchronizerRepository.update_status(session_id, "active")

        logger.info(
            "synchronizer_session_started",
            session_id=session_id,
            master=session.master_profile_id,
            followers=len(follower_cdps),
        )

        return True

    async def stop_session(self, session_id: str) -> bool:
        """
        Stop a synchronization session.

        Args:
            session_id: Session ID to stop

        Returns:
            True if stopped
        """
        state = self._active_sessions.get(session_id)
        if not state:
            return False

        state["running"] = False

        # Clean up CDP sessions
        session = state["session"]

        # Detach master CDP
        if session.master_profile_id in self._cdp_sessions:
            try:
                await self._cdp_sessions[session.master_profile_id].detach()
            except Exception:
                pass
            del self._cdp_sessions[session.master_profile_id]

        # Detach follower CDPs
        for follower_id, cdp, _ in state.get("follower_cdps", []):
            try:
                await cdp.detach()
            except Exception:
                pass
            if follower_id in self._cdp_sessions:
                del self._cdp_sessions[follower_id]

        # Remove from active sessions
        del self._active_sessions[session_id]

        # Update status in DB
        await SynchronizerRepository.update_status(session_id, "inactive")

        logger.info("synchronizer_session_stopped", session_id=session_id)

        return True

    async def _setup_event_handlers(self, session_id: str) -> None:
        """
        Set up CDP event handlers for input mirroring.

        Uses Runtime.addBinding for low-latency event capture when available,
        with fallback to JavaScript polling for compatibility.

        Args:
            session_id: Session ID
        """
        state = self._active_sessions[session_id]
        session = state["session"]
        master_page = state["master_page"]
        master_cdp = state["master_cdp"]

        # Try to use native CDP bindings for faster event capture
        use_native_bindings = await self._try_setup_native_bindings(session_id, master_cdp, master_page)

        if not use_native_bindings:
            # Fall back to JavaScript polling
            logger.debug("synchronizer_using_polling_fallback", session_id=session_id)

            if session.mirror_mouse:
                await self._setup_mouse_tracking_polling(session_id, master_page)

            if session.mirror_keyboard:
                await self._setup_keyboard_tracking_polling(session_id, master_page)

            if session.mirror_scroll:
                await self._setup_scroll_tracking_polling(session_id, master_page)
        else:
            logger.debug("synchronizer_using_native_bindings", session_id=session_id)

        # Set up navigation handler if enabled (always uses Playwright events)
        if session.mirror_navigation:
            async def on_navigation(url: str):
                if not state["running"]:
                    return
                await self._replay_navigation(session_id, url)

            master_page.on("framenavigated", lambda frame: asyncio.create_task(
                on_navigation(frame.url) if frame == master_page.main_frame else None
            ))

    async def _try_setup_native_bindings(
        self,
        session_id: str,
        cdp: CDPSession,
        page: Page,
    ) -> bool:
        """
        Try to set up native CDP bindings for event capture.

        Returns True if successful, False if should use polling fallback.
        """
        state = self._active_sessions[session_id]
        session = state["session"]

        try:
            # Add binding for synchronizer events
            binding_name = f"__sb_sync_{session_id[:8]}"

            # Enable Runtime domain
            await cdp.send("Runtime.enable")

            # Add the binding
            await cdp.send("Runtime.addBinding", {"name": binding_name})

            # Set up binding callback handler
            def handle_binding_call(event: dict):
                if event.get("name") == binding_name:
                    payload = event.get("payload", "")
                    try:
                        data = json.loads(payload)
                        asyncio.create_task(self._handle_native_event(session_id, data))
                    except Exception as e:
                        logger.debug("binding_parse_error", error=str(e))

            cdp.on("Runtime.bindingCalled", handle_binding_call)

            # Inject native event listeners
            await page.evaluate(f"""
                (function() {{
                    const binding = window['{binding_name}'];
                    if (!binding) return false;

                    // Mouse events with high precision
                    const sendMouse = (type, e) => {{
                        binding(JSON.stringify({{
                            kind: 'mouse',
                            type: type,
                            x: e.clientX,
                            y: e.clientY,
                            button: e.button,
                            buttons: e.buttons,
                            modifiers: (e.altKey ? 1 : 0) | (e.ctrlKey ? 2 : 0) | (e.metaKey ? 4 : 0) | (e.shiftKey ? 8 : 0)
                        }}));
                    }};

                    // Keyboard events
                    const sendKey = (type, e) => {{
                        binding(JSON.stringify({{
                            kind: 'keyboard',
                            type: type,
                            key: e.key,
                            code: e.code,
                            keyCode: e.keyCode,
                            modifiers: (e.altKey ? 1 : 0) | (e.ctrlKey ? 2 : 0) | (e.metaKey ? 4 : 0) | (e.shiftKey ? 8 : 0)
                        }}));
                    }};

                    // Scroll events (throttled)
                    let scrollTimeout = null;
                    const sendScroll = () => {{
                        if (scrollTimeout) return;
                        scrollTimeout = setTimeout(() => {{
                            binding(JSON.stringify({{
                                kind: 'scroll',
                                x: window.scrollX,
                                y: window.scrollY
                            }}));
                            scrollTimeout = null;
                        }}, 16); // ~60fps
                    }};

                    // Wheel events for smoother scroll mirroring
                    const sendWheel = (e) => {{
                        binding(JSON.stringify({{
                            kind: 'wheel',
                            x: e.clientX,
                            y: e.clientY,
                            deltaX: e.deltaX,
                            deltaY: e.deltaY,
                            deltaMode: e.deltaMode
                        }}));
                    }};

                    // Add listeners
                    {f"if ({str(session.mirror_mouse).lower()}) {{" if session.mirror_mouse else "if (false) {"}
                        document.addEventListener('mousemove', e => sendMouse('move', e), {{passive: true}});
                        document.addEventListener('mousedown', e => sendMouse('down', e));
                        document.addEventListener('mouseup', e => sendMouse('up', e));
                        document.addEventListener('click', e => sendMouse('click', e));
                        document.addEventListener('dblclick', e => sendMouse('dblclick', e));
                        document.addEventListener('contextmenu', e => sendMouse('contextmenu', e));
                    }}

                    {f"if ({str(session.mirror_keyboard).lower()}) {{" if session.mirror_keyboard else "if (false) {"}
                        document.addEventListener('keydown', e => sendKey('down', e));
                        document.addEventListener('keyup', e => sendKey('up', e));
                    }}

                    {f"if ({str(session.mirror_scroll).lower()}) {{" if session.mirror_scroll else "if (false) {"}
                        document.addEventListener('scroll', sendScroll, {{passive: true}});
                        document.addEventListener('wheel', sendWheel, {{passive: true}});
                    }}

                    window.__sb_sync_active = true;
                    return true;
                }})();
            """)

            return True

        except Exception as e:
            logger.debug("native_bindings_failed", session_id=session_id, error=str(e))
            return False

    async def _handle_native_event(self, session_id: str, data: dict) -> None:
        """Handle an event received via native CDP binding."""
        state = self._active_sessions.get(session_id)
        if not state or not state["running"]:
            return

        kind = data.get("kind")

        if kind == "mouse":
            await self._replay_mouse_event(session_id, {
                "type": data["type"],
                "x": data["x"],
                "y": data["y"],
                "button": data.get("button", 0),
                "buttons": data.get("buttons", 0),
                "modifiers": data.get("modifiers", 0),
            })
        elif kind == "keyboard":
            await self._replay_keyboard_event(session_id, {
                "type": data["type"],
                "key": data["key"],
                "code": data["code"],
                "keyCode": data.get("keyCode", 0),
                "modifiers": data.get("modifiers", 0),
            })
        elif kind == "scroll":
            await self._replay_scroll_event(session_id, {
                "x": data["x"],
                "y": data["y"],
            })
        elif kind == "wheel":
            await self._replay_wheel_event(session_id, {
                "x": data["x"],
                "y": data["y"],
                "deltaX": data["deltaX"],
                "deltaY": data["deltaY"],
                "deltaMode": data.get("deltaMode", 0),
            })

    async def _setup_mouse_tracking_polling(self, session_id: str, master_page: Page) -> None:
        """Set up mouse event tracking on master page using polling fallback."""
        state = self._active_sessions[session_id]

        # Inject mouse tracking script
        await master_page.evaluate("""
            window.__sb_mouse_events = [];
            document.addEventListener('mousemove', (e) => {
                window.__sb_mouse_events.push({type: 'move', x: e.clientX, y: e.clientY, ts: Date.now()});
                if (window.__sb_mouse_events.length > 100) window.__sb_mouse_events.shift();
            });
            document.addEventListener('mousedown', (e) => {
                window.__sb_mouse_events.push({type: 'down', x: e.clientX, y: e.clientY, button: e.button, ts: Date.now()});
            });
            document.addEventListener('mouseup', (e) => {
                window.__sb_mouse_events.push({type: 'up', x: e.clientX, y: e.clientY, button: e.button, ts: Date.now()});
            });
            document.addEventListener('click', (e) => {
                window.__sb_mouse_events.push({type: 'click', x: e.clientX, y: e.clientY, button: e.button, ts: Date.now()});
            });
        """)

        # Start polling for events
        async def poll_mouse_events():
            while state["running"]:
                try:
                    events = await master_page.evaluate("() => { const e = window.__sb_mouse_events; window.__sb_mouse_events = []; return e; }")
                    for event in events:
                        await self._replay_mouse_event(session_id, event)
                except Exception:
                    pass
                await asyncio.sleep(0.05)  # 50ms polling

        asyncio.create_task(poll_mouse_events())

    async def _setup_keyboard_tracking_polling(self, session_id: str, master_page: Page) -> None:
        """Set up keyboard event tracking on master page using polling fallback."""
        state = self._active_sessions[session_id]

        # Inject keyboard tracking script
        await master_page.evaluate("""
            window.__sb_key_events = [];
            document.addEventListener('keydown', (e) => {
                window.__sb_key_events.push({type: 'down', key: e.key, code: e.code, ts: Date.now()});
                if (window.__sb_key_events.length > 50) window.__sb_key_events.shift();
            });
            document.addEventListener('keyup', (e) => {
                window.__sb_key_events.push({type: 'up', key: e.key, code: e.code, ts: Date.now()});
            });
        """)

        # Start polling for events
        async def poll_key_events():
            while state["running"]:
                try:
                    events = await master_page.evaluate("() => { const e = window.__sb_key_events; window.__sb_key_events = []; return e; }")
                    for event in events:
                        await self._replay_keyboard_event(session_id, event)
                except Exception:
                    pass
                await asyncio.sleep(0.05)

        asyncio.create_task(poll_key_events())

    async def _setup_scroll_tracking_polling(self, session_id: str, master_page: Page) -> None:
        """Set up scroll event tracking on master page using polling fallback."""
        state = self._active_sessions[session_id]

        # Inject scroll tracking script
        await master_page.evaluate("""
            window.__sb_scroll_events = [];
            let lastScroll = 0;
            document.addEventListener('scroll', (e) => {
                const now = Date.now();
                if (now - lastScroll > 50) {  // Throttle to 50ms
                    window.__sb_scroll_events.push({
                        x: window.scrollX,
                        y: window.scrollY,
                        ts: now
                    });
                    lastScroll = now;
                    if (window.__sb_scroll_events.length > 20) window.__sb_scroll_events.shift();
                }
            });
        """)

        # Start polling for events
        async def poll_scroll_events():
            while state["running"]:
                try:
                    events = await master_page.evaluate("() => { const e = window.__sb_scroll_events; window.__sb_scroll_events = []; return e; }")
                    for event in events:
                        await self._replay_scroll_event(session_id, event)
                except Exception:
                    pass
                await asyncio.sleep(0.1)

        asyncio.create_task(poll_scroll_events())

    async def _replay_mouse_event(self, session_id: str, event: dict) -> None:
        """Replay a mouse event to followers."""
        state = self._active_sessions.get(session_id)
        if not state or not state["running"]:
            return

        session = state["session"]
        delay_variance = session.delay_variance_ms

        # Convert modifiers to CDP format
        modifiers = event.get("modifiers", 0)

        for follower_id, cdp, page in state.get("follower_cdps", []):
            try:
                # Add random delay variance
                if delay_variance > 0:
                    delay = random.uniform(0, delay_variance / 1000)
                    await asyncio.sleep(delay)

                button = CDP_MOUSE_BUTTONS.get(event.get("button", 0), "left")
                click_count = 2 if event["type"] == "dblclick" else 1

                if event["type"] == "move":
                    await cdp.send("Input.dispatchMouseEvent", {
                        "type": "mouseMoved",
                        "x": event["x"],
                        "y": event["y"],
                        "modifiers": modifiers,
                    })
                elif event["type"] in ("down", "click", "dblclick"):
                    # For click events, send both press and release
                    await cdp.send("Input.dispatchMouseEvent", {
                        "type": "mousePressed",
                        "x": event["x"],
                        "y": event["y"],
                        "button": button,
                        "clickCount": click_count,
                        "modifiers": modifiers,
                    })
                    if event["type"] in ("click", "dblclick"):
                        await cdp.send("Input.dispatchMouseEvent", {
                            "type": "mouseReleased",
                            "x": event["x"],
                            "y": event["y"],
                            "button": button,
                            "clickCount": click_count,
                            "modifiers": modifiers,
                        })
                elif event["type"] == "up":
                    await cdp.send("Input.dispatchMouseEvent", {
                        "type": "mouseReleased",
                        "x": event["x"],
                        "y": event["y"],
                        "button": button,
                        "clickCount": 1,
                        "modifiers": modifiers,
                    })
                elif event["type"] == "contextmenu":
                    # Right-click context menu
                    await cdp.send("Input.dispatchMouseEvent", {
                        "type": "mousePressed",
                        "x": event["x"],
                        "y": event["y"],
                        "button": "right",
                        "clickCount": 1,
                        "modifiers": modifiers,
                    })
                    await cdp.send("Input.dispatchMouseEvent", {
                        "type": "mouseReleased",
                        "x": event["x"],
                        "y": event["y"],
                        "button": "right",
                        "clickCount": 1,
                        "modifiers": modifiers,
                    })

            except Exception as e:
                logger.debug(
                    "mouse_replay_failed",
                    session_id=session_id,
                    follower=follower_id,
                    error=str(e),
                )

    async def _replay_keyboard_event(self, session_id: str, event: dict) -> None:
        """Replay a keyboard event to followers."""
        state = self._active_sessions.get(session_id)
        if not state or not state["running"]:
            return

        session = state["session"]
        delay_variance = session.delay_variance_ms
        modifiers = event.get("modifiers", 0)

        for follower_id, cdp, page in state.get("follower_cdps", []):
            try:
                if delay_variance > 0:
                    delay = random.uniform(0, delay_variance / 1000)
                    await asyncio.sleep(delay)

                key = event["key"]
                code = event["code"]
                text = SPECIAL_KEYS.get(key, key if len(key) == 1 else "")

                if event["type"] == "down":
                    await cdp.send("Input.dispatchKeyEvent", {
                        "type": "keyDown",
                        "key": key,
                        "code": code,
                        "text": text,
                        "modifiers": modifiers,
                        "windowsVirtualKeyCode": event.get("keyCode", 0),
                    })
                    # Also send char event for text input
                    if text and len(text) == 1:
                        await cdp.send("Input.dispatchKeyEvent", {
                            "type": "char",
                            "text": text,
                            "modifiers": modifiers,
                        })
                elif event["type"] == "up":
                    await cdp.send("Input.dispatchKeyEvent", {
                        "type": "keyUp",
                        "key": key,
                        "code": code,
                        "modifiers": modifiers,
                        "windowsVirtualKeyCode": event.get("keyCode", 0),
                    })

            except Exception as e:
                logger.debug(
                    "keyboard_replay_failed",
                    session_id=session_id,
                    follower=follower_id,
                    error=str(e),
                )

    async def _replay_wheel_event(self, session_id: str, event: dict) -> None:
        """Replay a wheel event to followers using CDP Input.dispatchMouseEvent."""
        state = self._active_sessions.get(session_id)
        if not state or not state["running"]:
            return

        session = state["session"]
        delay_variance = session.delay_variance_ms

        for follower_id, cdp, page in state.get("follower_cdps", []):
            try:
                if delay_variance > 0:
                    delay = random.uniform(0, delay_variance / 1000)
                    await asyncio.sleep(delay)

                # Convert deltaMode to pixels if needed
                delta_x = event.get("deltaX", 0)
                delta_y = event.get("deltaY", 0)
                delta_mode = event.get("deltaMode", 0)

                # deltaMode: 0=pixel, 1=line, 2=page
                if delta_mode == 1:  # Line mode
                    delta_x *= 40  # Approximate line height in pixels
                    delta_y *= 40
                elif delta_mode == 2:  # Page mode
                    delta_x *= 800  # Approximate page height
                    delta_y *= 800

                await cdp.send("Input.dispatchMouseEvent", {
                    "type": "mouseWheel",
                    "x": event["x"],
                    "y": event["y"],
                    "deltaX": delta_x,
                    "deltaY": delta_y,
                })

            except Exception as e:
                logger.debug(
                    "wheel_replay_failed",
                    session_id=session_id,
                    follower=follower_id,
                    error=str(e),
                )

    async def _replay_scroll_event(self, session_id: str, event: dict) -> None:
        """Replay a scroll event to followers."""
        state = self._active_sessions.get(session_id)
        if not state or not state["running"]:
            return

        session = state["session"]
        delay_variance = session.delay_variance_ms

        for follower_id, cdp, page in state.get("follower_cdps", []):
            try:
                if delay_variance > 0:
                    delay = random.uniform(0, delay_variance / 1000)
                    await asyncio.sleep(delay)

                # Use page evaluate for scroll
                await page.evaluate(f"window.scrollTo({event['x']}, {event['y']})")

            except Exception as e:
                logger.debug(
                    "scroll_replay_failed",
                    session_id=session_id,
                    follower=follower_id,
                    error=str(e),
                )

    async def _replay_navigation(self, session_id: str, url: str) -> None:
        """Replay navigation to followers."""
        state = self._active_sessions.get(session_id)
        if not state or not state["running"]:
            return

        session = state["session"]
        delay_variance = session.delay_variance_ms

        for follower_id, cdp, page in state.get("follower_cdps", []):
            try:
                if delay_variance > 0:
                    delay = random.uniform(0, delay_variance / 1000)
                    await asyncio.sleep(delay)

                await page.goto(url, wait_until="domcontentloaded", timeout=30000)

                logger.debug(
                    "navigation_replayed",
                    session_id=session_id,
                    follower=follower_id,
                    url=url,
                )

            except Exception as e:
                logger.warning(
                    "navigation_replay_failed",
                    session_id=session_id,
                    follower=follower_id,
                    url=url,
                    error=str(e),
                )

    def get_active_session_ids(self) -> list[str]:
        """Get list of active session IDs."""
        return list(self._active_sessions.keys())

    def is_session_active(self, session_id: str) -> bool:
        """Check if a session is currently active."""
        return session_id in self._active_sessions


# Singleton instance
_synchronizer: ProfileSynchronizer | None = None


def get_synchronizer() -> ProfileSynchronizer:
    """Get or create the singleton ProfileSynchronizer instance."""
    global _synchronizer
    if _synchronizer is None:
        _synchronizer = ProfileSynchronizer()
    return _synchronizer
