"""Tests for concurrency limits in PlaywrightManager."""

import pytest

from src.core.playwright_manager import (
    ConcurrencyLimitError,
    PlaywrightManager,
)


class TestConcurrencyLimits:
    """Tests for concurrency limit enforcement."""

    def test_soft_limit_value(self):
        """Verify soft limit is set to 10."""
        manager = PlaywrightManager()
        assert manager.SOFT_LIMIT == 10

    def test_hard_limit_value(self):
        """Verify hard limit is set to 15."""
        manager = PlaywrightManager()
        assert manager.HARD_LIMIT == 15

    def test_hard_limit_greater_than_soft(self):
        """Ensure hard limit is greater than soft limit."""
        manager = PlaywrightManager()
        assert manager.HARD_LIMIT > manager.SOFT_LIMIT

    @pytest.mark.asyncio
    async def test_concurrency_status_initial(self):
        """Test initial concurrency status with no running profiles."""
        manager = PlaywrightManager()
        status = await manager.get_concurrency_status()

        assert status["running_count"] == 0
        assert status["soft_limit"] == 10
        assert status["hard_limit"] == 15
        assert status["status"] == "normal"
        assert status["available_slots"] == 15

    @pytest.mark.asyncio
    async def test_concurrency_status_fields(self):
        """Verify all expected fields are present in concurrency status."""
        manager = PlaywrightManager()
        status = await manager.get_concurrency_status()

        expected_fields = [
            "running_count",
            "soft_limit",
            "hard_limit",
            "available_slots",
            "status",
        ]
        for field in expected_fields:
            assert field in status, f"Missing field: {field}"


class TestConcurrencyLimitError:
    """Tests for ConcurrencyLimitError exception."""

    def test_concurrency_limit_error_attributes(self):
        """Test ConcurrencyLimitError stores correct attributes."""
        error = ConcurrencyLimitError(
            running_count=15,
            limit=15,
            limit_type="hard",
        )

        assert error.running_count == 15
        assert error.limit == 15
        assert error.limit_type == "hard"

    def test_concurrency_limit_error_message_hard(self):
        """Test ConcurrencyLimitError message for hard limit."""
        error = ConcurrencyLimitError(
            running_count=15,
            limit=15,
            limit_type="hard",
        )

        assert "Hard limit reached" in str(error)
        assert "15/15" in str(error)

    def test_concurrency_limit_error_message_soft(self):
        """Test ConcurrencyLimitError message for soft limit."""
        error = ConcurrencyLimitError(
            running_count=10,
            limit=10,
            limit_type="soft",
        )

        assert "Soft limit reached" in str(error)
        assert "10/10" in str(error)

    def test_concurrency_limit_error_inherits_playwright_error(self):
        """Verify ConcurrencyLimitError inherits from PlaywrightError."""
        from src.core.playwright_manager import PlaywrightError

        error = ConcurrencyLimitError(10, 15, "hard")
        assert isinstance(error, PlaywrightError)
