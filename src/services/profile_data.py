"""
Profile Data Service

Provides offline access to profile data (cookies, bookmarks, sessions)
by directly reading/writing to the user data directory.

This allows operations on stopped browsers.
"""

import json
import sqlite3
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


class ProfileDataService:
    """Service for accessing profile data from user data directory."""

    @staticmethod
    def get_cookies_db_path(user_data_dir: str) -> Path:
        """Get path to Chrome's Cookies SQLite database."""
        return Path(user_data_dir) / "Default" / "Network" / "Cookies"

    @staticmethod
    def get_bookmarks_path(user_data_dir: str) -> Path:
        """Get path to Chrome's Bookmarks JSON file."""
        return Path(user_data_dir) / "Default" / "Bookmarks"

    @staticmethod
    def get_local_storage_path(user_data_dir: str) -> Path:
        """Get path to Chrome's Local Storage directory."""
        return Path(user_data_dir) / "Default" / "Local Storage"

    # =========================================================================
    # COOKIES - Offline Operations
    # =========================================================================

    @staticmethod
    def read_cookies_offline(user_data_dir: str) -> list[dict[str, Any]]:
        """
        Read cookies directly from Chrome's SQLite database.

        Args:
            user_data_dir: Path to profile's user data directory

        Returns:
            List of cookie dictionaries
        """
        cookies_db = ProfileDataService.get_cookies_db_path(user_data_dir)

        if not cookies_db.exists():
            logger.warning("cookies_db_not_found", path=str(cookies_db))
            return []

        cookies = []

        try:
            # Copy database to temp location (Chrome may lock it)
            temp_db = cookies_db.parent / "Cookies_temp_read"
            shutil.copy2(cookies_db, temp_db)

            conn = sqlite3.connect(str(temp_db))
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # Query cookies table
            cursor.execute("""
                SELECT
                    host_key as domain,
                    name,
                    value,
                    path,
                    expires_utc,
                    is_secure,
                    is_httponly,
                    samesite
                FROM cookies
                ORDER BY host_key, name
            """)

            for row in cursor.fetchall():
                # Convert Chrome's timestamp (microseconds since 1601) to Unix timestamp
                expires = None
                if row["expires_utc"] and row["expires_utc"] > 0:
                    # Chrome epoch: Jan 1, 1601. Unix epoch: Jan 1, 1970
                    # Difference in microseconds: 11644473600000000
                    chrome_epoch_diff = 11644473600000000
                    expires = (row["expires_utc"] - chrome_epoch_diff) / 1000000

                cookies.append({
                    "name": row["name"],
                    "value": row["value"] or "",
                    "domain": row["domain"],
                    "path": row["path"],
                    "expires": expires,
                    "httpOnly": bool(row["is_httponly"]),
                    "secure": bool(row["is_secure"]),
                    "sameSite": ["None", "Lax", "Strict"][row["samesite"]] if row["samesite"] in [0, 1, 2] else "Lax",
                })

            conn.close()
            temp_db.unlink()  # Clean up temp file

            logger.info("cookies_read_offline", count=len(cookies))
            return cookies

        except Exception as e:
            logger.error("cookies_read_offline_failed", error=str(e))
            # Clean up temp file if exists
            temp_db = cookies_db.parent / "Cookies_temp_read"
            if temp_db.exists():
                temp_db.unlink()
            return []

    @staticmethod
    def write_cookies_offline(
        user_data_dir: str,
        cookies: list[dict[str, Any]],
        merge: bool = True,
    ) -> tuple[int, list[str]]:
        """
        Write cookies directly to Chrome's SQLite database.

        Args:
            user_data_dir: Path to profile's user data directory
            cookies: List of cookie dictionaries to import
            merge: If True, merge with existing cookies; if False, replace all

        Returns:
            Tuple of (imported count, list of errors)
        """
        cookies_db = ProfileDataService.get_cookies_db_path(user_data_dir)
        errors = []
        imported = 0

        # Ensure directory exists
        cookies_db.parent.mkdir(parents=True, exist_ok=True)

        try:
            conn = sqlite3.connect(str(cookies_db))
            cursor = conn.cursor()

            # Create table if not exists (for new profiles)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cookies (
                    creation_utc INTEGER NOT NULL,
                    host_key TEXT NOT NULL,
                    top_frame_site_key TEXT NOT NULL DEFAULT '',
                    name TEXT NOT NULL,
                    value TEXT NOT NULL,
                    encrypted_value BLOB DEFAULT '',
                    path TEXT NOT NULL,
                    expires_utc INTEGER NOT NULL,
                    is_secure INTEGER NOT NULL,
                    is_httponly INTEGER NOT NULL,
                    last_access_utc INTEGER NOT NULL,
                    has_expires INTEGER NOT NULL DEFAULT 1,
                    is_persistent INTEGER NOT NULL DEFAULT 1,
                    priority INTEGER NOT NULL DEFAULT 1,
                    samesite INTEGER NOT NULL DEFAULT -1,
                    source_scheme INTEGER NOT NULL DEFAULT 0,
                    source_port INTEGER NOT NULL DEFAULT -1,
                    last_update_utc INTEGER NOT NULL DEFAULT 0,
                    source_type INTEGER NOT NULL DEFAULT 0,
                    has_cross_site_ancestor INTEGER NOT NULL DEFAULT 0,
                    UNIQUE (host_key, top_frame_site_key, name, path)
                )
            """)

            if not merge:
                cursor.execute("DELETE FROM cookies")

            # Current time in Chrome format
            chrome_epoch_diff = 11644473600000000
            now_chrome = int(datetime.utcnow().timestamp() * 1000000) + chrome_epoch_diff

            for cookie in cookies:
                try:
                    domain = cookie.get("domain", "")
                    name = cookie.get("name", "")
                    value = cookie.get("value", "")
                    path = cookie.get("path", "/")

                    # Convert expires to Chrome format
                    expires = cookie.get("expires")
                    if expires and expires > 0:
                        expires_chrome = int(expires * 1000000) + chrome_epoch_diff
                    else:
                        # Default: 1 year from now
                        expires_chrome = now_chrome + (365 * 24 * 60 * 60 * 1000000)

                    is_secure = 1 if cookie.get("secure", False) else 0
                    is_httponly = 1 if cookie.get("httpOnly", False) else 0

                    # Map sameSite
                    samesite_map = {"None": 0, "Lax": 1, "Strict": 2}
                    samesite = samesite_map.get(cookie.get("sameSite", "Lax"), 1)

                    cursor.execute("""
                        INSERT OR REPLACE INTO cookies (
                            creation_utc, host_key, top_frame_site_key, name, value,
                            encrypted_value, path, expires_utc, is_secure, is_httponly,
                            last_access_utc, has_expires, is_persistent, priority,
                            samesite, source_scheme, source_port, last_update_utc,
                            source_type, has_cross_site_ancestor
                        ) VALUES (?, ?, '', ?, ?, '', ?, ?, ?, ?, ?, 1, 1, 1, ?, 0, -1, ?, 0, 0)
                    """, (
                        now_chrome, domain, name, value, path,
                        expires_chrome, is_secure, is_httponly, now_chrome,
                        samesite, now_chrome
                    ))
                    imported += 1

                except Exception as e:
                    errors.append(f"Failed to import cookie {cookie.get('name', 'unknown')}: {e}")

            conn.commit()
            conn.close()

            logger.info("cookies_written_offline", imported=imported, errors=len(errors))
            return imported, errors

        except Exception as e:
            logger.error("cookies_write_offline_failed", error=str(e))
            errors.append(f"Database error: {e}")
            return imported, errors

    @staticmethod
    def export_cookies_to_file(
        user_data_dir: str,
        export_path: Path,
        format: str = "json",
    ) -> int:
        """
        Export cookies from profile to a file.

        Args:
            user_data_dir: Path to profile's user data directory
            export_path: Path to export file
            format: Export format (json, playwright, netscape)

        Returns:
            Number of cookies exported
        """
        cookies = ProfileDataService.read_cookies_offline(user_data_dir)

        export_path.parent.mkdir(parents=True, exist_ok=True)

        if format == "netscape":
            lines = ["# Netscape HTTP Cookie File"]
            for c in cookies:
                lines.append(
                    f"{c['domain']}\tTRUE\t{c['path']}\t"
                    f"{'TRUE' if c.get('secure') else 'FALSE'}\t"
                    f"{int(c.get('expires', 0))}\t{c['name']}\t{c['value']}"
                )
            export_path.write_text("\n".join(lines))
        elif format == "playwright":
            state = {"cookies": cookies, "origins": []}
            with open(export_path, "w") as f:
                json.dump(state, f, indent=2)
        else:  # json
            with open(export_path, "w") as f:
                json.dump(cookies, f, indent=2)

        return len(cookies)

    # =========================================================================
    # BOOKMARKS - Sync to Chrome
    # =========================================================================

    @staticmethod
    def get_chrome_bookmarks(user_data_dir: str) -> dict[str, Any]:
        """
        Read Chrome's bookmarks file.

        Args:
            user_data_dir: Path to profile's user data directory

        Returns:
            Bookmarks data structure
        """
        bookmarks_path = ProfileDataService.get_bookmarks_path(user_data_dir)

        if not bookmarks_path.exists():
            # Return empty bookmarks structure
            return {
                "checksum": "",
                "roots": {
                    "bookmark_bar": {"children": [], "id": "1", "name": "Bookmarks bar", "type": "folder"},
                    "other": {"children": [], "id": "2", "name": "Other bookmarks", "type": "folder"},
                    "synced": {"children": [], "id": "3", "name": "Mobile bookmarks", "type": "folder"},
                },
                "version": 1,
            }

        try:
            with open(bookmarks_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error("bookmarks_read_failed", error=str(e))
            return ProfileDataService.get_chrome_bookmarks.__func__(None, "/nonexistent")  # Return empty

    @staticmethod
    def save_chrome_bookmarks(user_data_dir: str, bookmarks_data: dict[str, Any]) -> bool:
        """
        Write to Chrome's bookmarks file.

        Args:
            user_data_dir: Path to profile's user data directory
            bookmarks_data: Bookmarks data structure

        Returns:
            True if successful
        """
        bookmarks_path = ProfileDataService.get_bookmarks_path(user_data_dir)
        bookmarks_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(bookmarks_path, "w", encoding="utf-8") as f:
                json.dump(bookmarks_data, f, indent=3)
            logger.info("bookmarks_saved", path=str(bookmarks_path))
            return True
        except Exception as e:
            logger.error("bookmarks_save_failed", error=str(e))
            return False

    @staticmethod
    def add_bookmark_to_chrome(
        user_data_dir: str,
        name: str,
        url: str,
        folder: str | None = None,
    ) -> dict[str, Any] | None:
        """
        Add a bookmark to Chrome's bookmarks file.

        Args:
            user_data_dir: Path to profile's user data directory
            name: Bookmark name
            url: Bookmark URL
            folder: Folder name (None for bookmark bar)

        Returns:
            Created bookmark dict or None if failed
        """
        bookmarks_data = ProfileDataService.get_chrome_bookmarks(user_data_dir)

        # Find the target folder
        target = bookmarks_data["roots"]["bookmark_bar"]
        if folder:
            # Look for folder in bookmark bar
            for child in target.get("children", []):
                if child.get("type") == "folder" and child.get("name") == folder:
                    target = child
                    break
            else:
                # Create folder if not exists
                new_folder = {
                    "children": [],
                    "id": str(int(datetime.utcnow().timestamp() * 1000)),
                    "name": folder,
                    "type": "folder",
                    "date_added": str(int(datetime.utcnow().timestamp() * 1000000)),
                }
                target["children"].append(new_folder)
                target = new_folder

        # Create bookmark
        bookmark_id = str(int(datetime.utcnow().timestamp() * 1000) + len(target.get("children", [])))
        new_bookmark = {
            "id": bookmark_id,
            "name": name,
            "type": "url",
            "url": url,
            "date_added": str(int(datetime.utcnow().timestamp() * 1000000)),
        }

        if "children" not in target:
            target["children"] = []
        target["children"].append(new_bookmark)

        # Save
        if ProfileDataService.save_chrome_bookmarks(user_data_dir, bookmarks_data):
            return new_bookmark
        return None

    @staticmethod
    def remove_bookmark_from_chrome(
        user_data_dir: str,
        url: str,
        name: str | None = None,
    ) -> bool:
        """
        Remove a bookmark from Chrome's bookmarks file.

        Args:
            user_data_dir: Path to profile's user data directory
            url: Bookmark URL to remove
            name: Optional name to match

        Returns:
            True if removed
        """
        bookmarks_data = ProfileDataService.get_chrome_bookmarks(user_data_dir)

        def remove_from_folder(folder: dict) -> bool:
            children = folder.get("children", [])
            for i, child in enumerate(children):
                if child.get("type") == "url" and child.get("url") == url:
                    if name is None or child.get("name") == name:
                        children.pop(i)
                        return True
                elif child.get("type") == "folder":
                    if remove_from_folder(child):
                        return True
            return False

        for root_name in ["bookmark_bar", "other", "synced"]:
            if remove_from_folder(bookmarks_data["roots"][root_name]):
                return ProfileDataService.save_chrome_bookmarks(user_data_dir, bookmarks_data)

        return False

    @staticmethod
    def list_chrome_bookmarks(user_data_dir: str) -> list[dict[str, Any]]:
        """
        List all bookmarks from Chrome's bookmarks file.

        Args:
            user_data_dir: Path to profile's user data directory

        Returns:
            Flat list of bookmarks with folder info
        """
        bookmarks_data = ProfileDataService.get_chrome_bookmarks(user_data_dir)
        bookmarks = []

        def collect_from_folder(folder: dict, path: str = ""):
            folder_name = folder.get("name", "")
            current_path = f"{path}/{folder_name}" if path else folder_name

            for child in folder.get("children", []):
                if child.get("type") == "url":
                    bookmarks.append({
                        "id": child.get("id"),
                        "name": child.get("name", ""),
                        "url": child.get("url", ""),
                        "folder": current_path,
                        "date_added": child.get("date_added"),
                    })
                elif child.get("type") == "folder":
                    collect_from_folder(child, current_path)

        for root_name in ["bookmark_bar", "other", "synced"]:
            root = bookmarks_data["roots"].get(root_name, {})
            collect_from_folder(root)

        return bookmarks

    @staticmethod
    def sync_bookmarks_to_chrome(
        user_data_dir: str,
        bookmarks: list[dict[str, Any]],
    ) -> tuple[int, list[str]]:
        """
        Sync bookmarks from database to Chrome's bookmarks file.

        Args:
            user_data_dir: Path to profile's user data directory
            bookmarks: List of bookmark dicts with name, url, folder

        Returns:
            Tuple of (synced count, list of errors)
        """
        errors = []
        synced = 0

        for bm in bookmarks:
            try:
                result = ProfileDataService.add_bookmark_to_chrome(
                    user_data_dir=user_data_dir,
                    name=bm.get("name") or bm.get("title", "Untitled"),
                    url=bm.get("url", ""),
                    folder=bm.get("folder"),
                )
                if result:
                    synced += 1
                else:
                    errors.append(f"Failed to sync bookmark: {bm.get('name', 'unknown')}")
            except Exception as e:
                errors.append(f"Error syncing {bm.get('name', 'unknown')}: {e}")

        return synced, errors

    # =========================================================================
    # SESSIONS - Storage State
    # =========================================================================

    @staticmethod
    def export_session_offline(
        user_data_dir: str,
        export_path: Path,
    ) -> dict[str, Any]:
        """
        Export session data (cookies + localStorage info) from stopped browser.

        Args:
            user_data_dir: Path to profile's user data directory
            export_path: Path to export file

        Returns:
            Session data dict
        """
        cookies = ProfileDataService.read_cookies_offline(user_data_dir)

        # Local storage is in leveldb format, harder to read directly
        # For now, just export cookies
        session_data = {
            "cookies": cookies,
            "origins": [],  # Would need to parse leveldb for localStorage
            "exported_at": datetime.utcnow().isoformat(),
            "user_data_dir": user_data_dir,
        }

        export_path.parent.mkdir(parents=True, exist_ok=True)
        with open(export_path, "w") as f:
            json.dump(session_data, f, indent=2)

        logger.info(
            "session_exported_offline",
            cookies=len(cookies),
            path=str(export_path),
        )

        return session_data

    @staticmethod
    def import_session_offline(
        user_data_dir: str,
        session_path: Path,
    ) -> tuple[int, list[str]]:
        """
        Import session data into stopped browser profile.

        Args:
            user_data_dir: Path to profile's user data directory
            session_path: Path to session file

        Returns:
            Tuple of (imported cookies count, errors)
        """
        try:
            with open(session_path, "r") as f:
                session_data = json.load(f)
        except Exception as e:
            return 0, [f"Failed to read session file: {e}"]

        cookies = session_data.get("cookies", [])

        if cookies:
            return ProfileDataService.write_cookies_offline(user_data_dir, cookies, merge=False)

        return 0, []

    # =========================================================================
    # PROFILE INFO
    # =========================================================================

    @staticmethod
    def get_profile_data_info(user_data_dir: str) -> dict[str, Any]:
        """
        Get information about profile's data directory.

        Args:
            user_data_dir: Path to profile's user data directory

        Returns:
            Dict with info about cookies, bookmarks, history, etc.
        """
        user_data_path = Path(user_data_dir)
        default_path = user_data_path / "Default"

        info = {
            "user_data_dir": user_data_dir,
            "exists": user_data_path.exists(),
            "cookies_count": 0,
            "bookmarks_count": 0,
            "history_exists": False,
            "local_storage_exists": False,
            "size_mb": 0,
        }

        if not user_data_path.exists():
            return info

        # Count cookies
        try:
            cookies = ProfileDataService.read_cookies_offline(user_data_dir)
            info["cookies_count"] = len(cookies)
        except:
            pass

        # Count bookmarks
        try:
            bookmarks = ProfileDataService.list_chrome_bookmarks(user_data_dir)
            info["bookmarks_count"] = len(bookmarks)
        except:
            pass

        # Check history
        info["history_exists"] = (default_path / "History").exists()

        # Check local storage
        info["local_storage_exists"] = (default_path / "Local Storage").exists()

        # Calculate size
        try:
            total_size = sum(f.stat().st_size for f in user_data_path.rglob("*") if f.is_file())
            info["size_mb"] = round(total_size / (1024 * 1024), 2)
        except:
            pass

        return info
