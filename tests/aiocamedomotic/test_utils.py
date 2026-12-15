# SPDX-FileCopyrightText: 2026 - GitHub user: fredericks1982
# SPDX-License-Identifier: Apache-2.0

# pylint: disable=missing-module-docstring
# pylint: disable=missing-function-docstring
# pylint: disable=redefined-outer-name

from unittest.mock import AsyncMock, Mock, patch

import aiohttp
import pytest

from aiocamedomotic.const import TEMPERATURE_INVALID_RAW
from aiocamedomotic.utils import async_is_came_endpoint, raw_temperature_to_celsius


class TestAsyncIsCameEndpoint:
    """Tests for the async_is_came_endpoint helper."""

    async def test_returns_true_on_http_200(self):
        async with aiohttp.ClientSession() as session:
            with patch.object(session, "get") as mock_get:
                mock_response = Mock()
                mock_response.status = 200
                mock_get.return_value.__aenter__.return_value = mock_response

                result = await async_is_came_endpoint(
                    "192.168.1.100", websession=session
                )

                assert result is True
                mock_get.assert_called_once_with(
                    "http://192.168.1.100/domo/",
                    timeout=aiohttp.ClientTimeout(total=10),
                )

    async def test_returns_false_on_http_404(self):
        async with aiohttp.ClientSession() as session:
            with patch.object(session, "get") as mock_get:
                mock_response = Mock()
                mock_response.status = 404
                mock_get.return_value.__aenter__.return_value = mock_response

                result = await async_is_came_endpoint(
                    "192.168.1.100", websession=session
                )

                assert result is False

    async def test_returns_false_on_http_500(self):
        async with aiohttp.ClientSession() as session:
            with patch.object(session, "get") as mock_get:
                mock_response = Mock()
                mock_response.status = 500
                mock_get.return_value.__aenter__.return_value = mock_response

                result = await async_is_came_endpoint(
                    "192.168.1.100", websession=session
                )

                assert result is False

    async def test_returns_false_on_timeout(self):
        async with aiohttp.ClientSession() as session:
            with patch.object(session, "get", side_effect=TimeoutError()):
                result = await async_is_came_endpoint(
                    "192.168.1.100", websession=session
                )

                assert result is False

    async def test_returns_false_on_client_error(self):
        async with aiohttp.ClientSession() as session:
            with patch.object(session, "get", side_effect=aiohttp.ClientError()):
                result = await async_is_came_endpoint(
                    "192.168.1.100", websession=session
                )

                assert result is False

    async def test_returns_false_on_os_error(self):
        async with aiohttp.ClientSession() as session:
            with patch.object(
                session, "get", side_effect=OSError("Network unreachable")
            ):
                result = await async_is_came_endpoint(
                    "192.168.1.100", websession=session
                )

                assert result is False

    async def test_creates_and_closes_own_session(self):
        mock_response = Mock()
        mock_response.status = 200

        mock_session = AsyncMock(spec=aiohttp.ClientSession)
        mock_session.get.return_value.__aenter__.return_value = mock_response

        with patch("aiocamedomotic.utils.aiohttp.ClientSession") as mock_cls:
            mock_cls.return_value = mock_session

            result = await async_is_came_endpoint("192.168.1.100")

            assert result is True
            mock_cls.assert_called_once()
            mock_session.close.assert_awaited_once()

    async def test_does_not_close_provided_session(self):
        mock_response = Mock()
        mock_response.status = 200

        mock_session = AsyncMock(spec=aiohttp.ClientSession)
        mock_session.get.return_value.__aenter__.return_value = mock_response

        result = await async_is_came_endpoint("192.168.1.100", websession=mock_session)

        assert result is True
        mock_session.close.assert_not_awaited()

    async def test_custom_timeout(self):
        async with aiohttp.ClientSession() as session:
            with patch.object(session, "get") as mock_get:
                mock_response = Mock()
                mock_response.status = 200
                mock_get.return_value.__aenter__.return_value = mock_response

                await async_is_came_endpoint(
                    "192.168.1.100", websession=session, timeout=5
                )

                mock_get.assert_called_once_with(
                    "http://192.168.1.100/domo/",
                    timeout=aiohttp.ClientTimeout(total=5),
                )

    async def test_url_construction(self):
        async with aiohttp.ClientSession() as session:
            with patch.object(session, "get") as mock_get:
                mock_response = Mock()
                mock_response.status = 200
                mock_get.return_value.__aenter__.return_value = mock_response

                await async_is_came_endpoint("came-server.local", websession=session)

                mock_get.assert_called_once_with(
                    "http://came-server.local/domo/",
                    timeout=aiohttp.ClientTimeout(total=10),
                )

    async def test_closes_own_session_on_error(self):
        mock_session = AsyncMock(spec=aiohttp.ClientSession)
        mock_session.get.side_effect = aiohttp.ClientError()

        with patch("aiocamedomotic.utils.aiohttp.ClientSession") as mock_cls:
            mock_cls.return_value = mock_session

            result = await async_is_came_endpoint("192.168.1.100")

            assert result is False
            mock_session.close.assert_awaited_once()

    async def test_importable_from_package(self):
        from aiocamedomotic import (  # pylint: disable=import-outside-toplevel
            async_is_came_endpoint as imported_func,
        )

        assert callable(imported_func)


class TestRawTemperatureToCelsius:
    """Tests for the raw_temperature_to_celsius helper."""

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [(215, 21.5), (-50, -5.0), (0, 0.0), (61165, 6116.5)],
        ids=["positive", "negative", "zero", "sentinel_minus_one"],
    )
    def test_converts_valid_values(self, raw, expected):
        assert raw_temperature_to_celsius(raw) == expected

    def test_returns_none_for_missing_value(self):
        assert raw_temperature_to_celsius(None) is None

    def test_returns_none_for_sentinel(self):
        assert raw_temperature_to_celsius(TEMPERATURE_INVALID_RAW) is None

    def test_returns_none_for_sentinel_literal(self):
        assert raw_temperature_to_celsius(0xEEEE) is None
