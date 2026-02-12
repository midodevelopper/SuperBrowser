"""
Fingerprint Test Repository

Handles CRUD operations for fingerprint_tests table.
Stores and retrieves fingerprint test results for profiles.
"""

import json
from typing import Any
from uuid import uuid4
from datetime import datetime, timezone

import structlog

from src.db.repository import get_db, execute_query
from src.db.models import FingerprintTest

logger = structlog.get_logger(__name__)


def generate_uuid() -> str:
    """Generate a new UUID string."""
    return str(uuid4())


def current_timestamp() -> int:
    """Get current unix timestamp in seconds."""
    return int(datetime.now(timezone.utc).timestamp())


class FingerprintTestRepository:
    """Repository for fingerprint test operations."""

    @staticmethod
    async def create(
        profile_id: str,
        test_url: str,
        total_tests: int = 0,
        passed: int = 0,
        failed: int = 0,
        pass_rate: float = 0.0,
        script_loaded: bool = False,
        navigator_overridden: bool = False,
        webgl_poisoned: bool = False,
        canvas_protected: bool = False,
        audio_protected: bool = False,
        media_protected: bool = False,
        results: list[dict[str, Any]] | None = None,
        error: str | None = None,
    ) -> FingerprintTest:
        """
        Create a new fingerprint test record.

        Args:
            profile_id: ID of the tested profile
            test_url: URL used for testing
            total_tests: Total number of tests run
            passed: Number of passed tests
            failed: Number of failed tests
            pass_rate: Pass rate as percentage (0-100)
            script_loaded: Whether anti-detect script was loaded
            navigator_overridden: Whether navigator was overridden
            webgl_poisoned: Whether WebGL was poisoned
            canvas_protected: Whether canvas was protected
            audio_protected: Whether audio was protected
            media_protected: Whether media devices were protected
            results: List of individual test results
            error: Error message if test failed

        Returns:
            FingerprintTest: Created test record
        """
        test_id = generate_uuid()
        tested_at = current_timestamp()
        results_json = json.dumps(results) if results else None

        async with get_db() as conn:
            await conn.execute(
                """
                INSERT INTO fingerprint_tests (
                    id, profile_id, test_url, tested_at,
                    total_tests, passed, failed, pass_rate,
                    script_loaded, navigator_overridden, webgl_poisoned,
                    canvas_protected, audio_protected, media_protected,
                    results_json, error
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    test_id, profile_id, test_url, tested_at,
                    total_tests, passed, failed, pass_rate,
                    1 if script_loaded else 0,
                    1 if navigator_overridden else 0,
                    1 if webgl_poisoned else 0,
                    1 if canvas_protected else 0,
                    1 if audio_protected else 0,
                    1 if media_protected else 0,
                    results_json, error,
                ),
            )
            await conn.commit()

        logger.info(
            "fingerprint_test_created",
            test_id=test_id,
            profile_id=profile_id,
            passed=passed,
            failed=failed,
            pass_rate=f"{pass_rate:.1f}%",
        )

        return FingerprintTest(
            id=test_id,
            profile_id=profile_id,
            test_url=test_url,
            tested_at=tested_at,
            total_tests=total_tests,
            passed=passed,
            failed=failed,
            pass_rate=pass_rate,
            script_loaded=script_loaded,
            navigator_overridden=navigator_overridden,
            webgl_poisoned=webgl_poisoned,
            canvas_protected=canvas_protected,
            audio_protected=audio_protected,
            media_protected=media_protected,
            results_json=results,
            error=error,
        )

    @staticmethod
    async def get_by_profile(
        profile_id: str,
        limit: int = 10,
        offset: int = 0,
    ) -> tuple[list[FingerprintTest], int]:
        """
        Get fingerprint tests for a profile.

        Args:
            profile_id: Profile ID to query
            limit: Maximum number of tests to return
            offset: Number of tests to skip

        Returns:
            tuple: (list of tests, total count)
        """
        # Get total count
        count_query = "SELECT COUNT(*) as count FROM fingerprint_tests WHERE profile_id = ?"
        count_result = await execute_query(count_query, (profile_id,))
        total = count_result[0]["count"] if count_result else 0

        # Get tests
        query = """
            SELECT id, profile_id, test_url, tested_at,
                   total_tests, passed, failed, pass_rate,
                   script_loaded, navigator_overridden, webgl_poisoned,
                   canvas_protected, audio_protected, media_protected,
                   results_json, error
            FROM fingerprint_tests
            WHERE profile_id = ?
            ORDER BY tested_at DESC
            LIMIT ? OFFSET ?
        """
        rows = await execute_query(query, (profile_id, limit, offset))

        tests = []
        for row in rows:
            results = None
            if row["results_json"]:
                try:
                    results = json.loads(row["results_json"])
                except json.JSONDecodeError:
                    results = []

            tests.append(FingerprintTest(
                id=row["id"],
                profile_id=row["profile_id"],
                test_url=row["test_url"],
                tested_at=row["tested_at"],
                total_tests=row["total_tests"],
                passed=row["passed"],
                failed=row["failed"],
                pass_rate=row["pass_rate"],
                script_loaded=bool(row["script_loaded"]),
                navigator_overridden=bool(row["navigator_overridden"]),
                webgl_poisoned=bool(row["webgl_poisoned"]),
                canvas_protected=bool(row["canvas_protected"]),
                audio_protected=bool(row["audio_protected"]),
                media_protected=bool(row["media_protected"]),
                results_json=results,
                error=row["error"],
            ))

        return tests, total

    @staticmethod
    async def get_by_id(test_id: str) -> FingerprintTest | None:
        """
        Get a single fingerprint test by ID.

        Args:
            test_id: Test ID

        Returns:
            FingerprintTest or None if not found
        """
        query = """
            SELECT id, profile_id, test_url, tested_at,
                   total_tests, passed, failed, pass_rate,
                   script_loaded, navigator_overridden, webgl_poisoned,
                   canvas_protected, audio_protected, media_protected,
                   results_json, error
            FROM fingerprint_tests
            WHERE id = ?
        """
        rows = await execute_query(query, (test_id,))

        if not rows:
            return None

        row = rows[0]
        results = None
        if row["results_json"]:
            try:
                results = json.loads(row["results_json"])
            except json.JSONDecodeError:
                results = []

        return FingerprintTest(
            id=row["id"],
            profile_id=row["profile_id"],
            test_url=row["test_url"],
            tested_at=row["tested_at"],
            total_tests=row["total_tests"],
            passed=row["passed"],
            failed=row["failed"],
            pass_rate=row["pass_rate"],
            script_loaded=bool(row["script_loaded"]),
            navigator_overridden=bool(row["navigator_overridden"]),
            webgl_poisoned=bool(row["webgl_poisoned"]),
            canvas_protected=bool(row["canvas_protected"]),
            audio_protected=bool(row["audio_protected"]),
            media_protected=bool(row["media_protected"]),
            results_json=results,
            error=row["error"],
        )

    @staticmethod
    async def get_latest_by_profile(profile_id: str) -> FingerprintTest | None:
        """
        Get the most recent fingerprint test for a profile.

        Args:
            profile_id: Profile ID

        Returns:
            FingerprintTest or None if no tests exist
        """
        query = """
            SELECT id, profile_id, test_url, tested_at,
                   total_tests, passed, failed, pass_rate,
                   script_loaded, navigator_overridden, webgl_poisoned,
                   canvas_protected, audio_protected, media_protected,
                   results_json, error
            FROM fingerprint_tests
            WHERE profile_id = ?
            ORDER BY tested_at DESC
            LIMIT 1
        """
        rows = await execute_query(query, (profile_id,))

        if not rows:
            return None

        row = rows[0]
        results = None
        if row["results_json"]:
            try:
                results = json.loads(row["results_json"])
            except json.JSONDecodeError:
                results = []

        return FingerprintTest(
            id=row["id"],
            profile_id=row["profile_id"],
            test_url=row["test_url"],
            tested_at=row["tested_at"],
            total_tests=row["total_tests"],
            passed=row["passed"],
            failed=row["failed"],
            pass_rate=row["pass_rate"],
            script_loaded=bool(row["script_loaded"]),
            navigator_overridden=bool(row["navigator_overridden"]),
            webgl_poisoned=bool(row["webgl_poisoned"]),
            canvas_protected=bool(row["canvas_protected"]),
            audio_protected=bool(row["audio_protected"]),
            media_protected=bool(row["media_protected"]),
            results_json=results,
            error=row["error"],
        )

    @staticmethod
    async def delete_by_profile(profile_id: str) -> int:
        """
        Delete all fingerprint tests for a profile.

        Args:
            profile_id: Profile ID

        Returns:
            int: Number of deleted tests
        """
        async with get_db() as conn:
            cursor = await conn.execute(
                "DELETE FROM fingerprint_tests WHERE profile_id = ?",
                (profile_id,),
            )
            await conn.commit()
            deleted = cursor.rowcount

        if deleted > 0:
            logger.info(
                "fingerprint_tests_deleted",
                profile_id=profile_id,
                deleted_count=deleted,
            )

        return deleted

    @staticmethod
    async def delete_old_tests(retention_days: int = 90) -> int:
        """
        Delete fingerprint tests older than retention period.

        Args:
            retention_days: Number of days to retain tests

        Returns:
            int: Number of deleted tests
        """
        cutoff_ts = current_timestamp() - (retention_days * 24 * 60 * 60)

        async with get_db() as conn:
            cursor = await conn.execute(
                "DELETE FROM fingerprint_tests WHERE tested_at < ?",
                (cutoff_ts,),
            )
            await conn.commit()
            deleted = cursor.rowcount

        if deleted > 0:
            logger.info(
                "fingerprint_tests_cleaned_up",
                deleted_count=deleted,
                retention_days=retention_days,
            )

        return deleted

    @staticmethod
    async def get_stats_by_profile(profile_id: str) -> dict[str, Any]:
        """
        Get aggregated statistics for a profile's fingerprint tests.

        Args:
            profile_id: Profile ID

        Returns:
            dict: Statistics including total tests, average pass rate, etc.
        """
        query = """
            SELECT
                COUNT(*) as total_tests,
                AVG(pass_rate) as avg_pass_rate,
                MAX(pass_rate) as best_pass_rate,
                MIN(pass_rate) as worst_pass_rate,
                SUM(CASE WHEN pass_rate = 100 THEN 1 ELSE 0 END) as perfect_tests,
                MAX(tested_at) as last_test_ts
            FROM fingerprint_tests
            WHERE profile_id = ?
        """
        rows = await execute_query(query, (profile_id,))

        if not rows or rows[0]["total_tests"] == 0:
            return {
                "total_tests": 0,
                "avg_pass_rate": None,
                "best_pass_rate": None,
                "worst_pass_rate": None,
                "perfect_tests": 0,
                "last_test_ts": None,
            }

        row = rows[0]
        return {
            "total_tests": row["total_tests"],
            "avg_pass_rate": round(row["avg_pass_rate"], 1) if row["avg_pass_rate"] else None,
            "best_pass_rate": row["best_pass_rate"],
            "worst_pass_rate": row["worst_pass_rate"],
            "perfect_tests": row["perfect_tests"],
            "last_test_ts": row["last_test_ts"],
        }

    @staticmethod
    def compare_tests(
        test1: FingerprintTest,
        test2: FingerprintTest,
    ) -> dict[str, Any]:
        """
        Compare two fingerprint tests and return the differences.

        Args:
            test1: First (older) test
            test2: Second (newer) test

        Returns:
            dict: Comparison results with improvements, regressions, and unchanged
        """
        comparison = {
            "test1_id": test1.id,
            "test2_id": test2.id,
            "test1_ts": test1.tested_at,
            "test2_ts": test2.tested_at,
            "summary": {
                "pass_rate_change": test2.pass_rate - test1.pass_rate,
                "passed_change": test2.passed - test1.passed,
                "failed_change": test2.failed - test1.failed,
                "improved": test2.pass_rate > test1.pass_rate,
                "regressed": test2.pass_rate < test1.pass_rate,
            },
            "protection_changes": {},
            "result_changes": {
                "improved": [],
                "regressed": [],
                "unchanged": [],
                "new_tests": [],
                "removed_tests": [],
            },
        }

        # Compare protection flags
        protections = [
            ("script_loaded", test1.script_loaded, test2.script_loaded),
            ("navigator_overridden", test1.navigator_overridden, test2.navigator_overridden),
            ("webgl_poisoned", test1.webgl_poisoned, test2.webgl_poisoned),
            ("canvas_protected", test1.canvas_protected, test2.canvas_protected),
            ("audio_protected", test1.audio_protected, test2.audio_protected),
            ("media_protected", test1.media_protected, test2.media_protected),
        ]

        for name, old_val, new_val in protections:
            if old_val != new_val:
                comparison["protection_changes"][name] = {
                    "old": old_val,
                    "new": new_val,
                    "status": "enabled" if new_val and not old_val else "disabled",
                }

        # Compare individual results
        results1 = test1.results_json or []
        results2 = test2.results_json or []

        # Build lookup by setting name
        results1_by_setting = {r.get("setting"): r for r in results1}
        results2_by_setting = {r.get("setting"): r for r in results2}

        all_settings = set(results1_by_setting.keys()) | set(results2_by_setting.keys())

        for setting in all_settings:
            r1 = results1_by_setting.get(setting)
            r2 = results2_by_setting.get(setting)

            if r1 is None and r2 is not None:
                comparison["result_changes"]["new_tests"].append({
                    "setting": setting,
                    "category": r2.get("category"),
                    "match": r2.get("match"),
                })
            elif r1 is not None and r2 is None:
                comparison["result_changes"]["removed_tests"].append({
                    "setting": setting,
                    "category": r1.get("category"),
                })
            elif r1 is not None and r2 is not None:
                old_match = r1.get("match", False)
                new_match = r2.get("match", False)

                if old_match == new_match:
                    comparison["result_changes"]["unchanged"].append({
                        "setting": setting,
                        "category": r1.get("category"),
                        "match": new_match,
                    })
                elif not old_match and new_match:
                    comparison["result_changes"]["improved"].append({
                        "setting": setting,
                        "category": r1.get("category"),
                        "old_value": r1.get("actual"),
                        "new_value": r2.get("actual"),
                    })
                else:
                    comparison["result_changes"]["regressed"].append({
                        "setting": setting,
                        "category": r1.get("category"),
                        "old_value": r1.get("actual"),
                        "new_value": r2.get("actual"),
                    })

        # Calculate counts
        comparison["summary"]["improvements_count"] = len(comparison["result_changes"]["improved"])
        comparison["summary"]["regressions_count"] = len(comparison["result_changes"]["regressed"])
        comparison["summary"]["unchanged_count"] = len(comparison["result_changes"]["unchanged"])

        return comparison

    @staticmethod
    async def get_comparison(
        test1_id: str,
        test2_id: str,
    ) -> dict[str, Any] | None:
        """
        Get comparison between two tests by their IDs.

        Args:
            test1_id: First test ID
            test2_id: Second test ID

        Returns:
            dict: Comparison results or None if tests not found
        """
        test1 = await FingerprintTestRepository.get_by_id(test1_id)
        test2 = await FingerprintTestRepository.get_by_id(test2_id)

        if not test1 or not test2:
            return None

        return FingerprintTestRepository.compare_tests(test1, test2)

    @staticmethod
    async def get_latest_comparison(profile_id: str) -> dict[str, Any] | None:
        """
        Compare the two most recent tests for a profile.

        Args:
            profile_id: Profile ID

        Returns:
            dict: Comparison results or None if fewer than 2 tests exist
        """
        tests, total = await FingerprintTestRepository.get_by_profile(
            profile_id=profile_id,
            limit=2,
            offset=0,
        )

        if len(tests) < 2:
            return None

        # tests[0] is newer, tests[1] is older
        return FingerprintTestRepository.compare_tests(tests[1], tests[0])
