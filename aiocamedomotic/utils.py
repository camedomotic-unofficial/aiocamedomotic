# SPDX-FileCopyrightText: 2026 - GitHub user: fredericks1982
# SPDX-License-Identifier: Apache-2.0

"""Utilities for the CAME Domotic API."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any

import aiohttp

from .const import ANALOG_INVALID_RAW

LOGGER = logging.getLogger(__package__)


async def async_is_came_endpoint(
    host: str,
    websession: aiohttp.ClientSession | None = None,
    timeout: int = 10,
) -> bool:
    """Check whether a host exposes the CAME Domotic API endpoint.

    Performs a credential-free HTTP GET on the CAME API URL to determine
    if the host is a CAME ETI/Domo server. Suitable for network
    autodiscovery alongside :data:`~aiocamedomotic.const.CAME_MAC_PREFIXES`.

    Args:
        host: IP address or hostname of the device to check
            (e.g., ``"192.168.1.100"``, ``"came-server.local"``).
        websession: Optional :class:`aiohttp.ClientSession` to reuse. When
            provided, the caller retains ownership and the session will **not**
            be closed by this function. When omitted, a temporary session is
            created and closed automatically.
        timeout: HTTP request timeout in seconds (default: 10).

    Returns:
        ``True`` if the host responds with HTTP 200 on the CAME API endpoint,
        ``False`` otherwise (network error, timeout, wrong status, etc.).
    """
    endpoint_url = f"http://{host}/domo/"
    LOGGER.debug("Checking CAME endpoint at '%s'", endpoint_url)

    own_session = websession is None
    session = websession or aiohttp.ClientSession()

    try:
        client_timeout = aiohttp.ClientTimeout(total=timeout)
        async with session.get(endpoint_url, timeout=client_timeout) as resp:
            if resp.status == 200:
                LOGGER.debug("CAME endpoint confirmed at '%s'", endpoint_url)
                return True
            LOGGER.debug(
                "Host at '%s' responded with HTTP %s", endpoint_url, resp.status
            )
            return False
    except Exception as exc:  # pylint: disable=broad-except
        LOGGER.debug("CAME endpoint check failed for '%s': %s", endpoint_url, exc)
        return False
    finally:
        if own_session:
            await session.close()


def _raw_analog_value(
    raw: int | float | str | None, divisor: float = 1.0
) -> float | None:
    """Convert a raw CAME analog value to a float reading.

    Args:
        raw: The raw value as reported by the server (a number, or its string
            representation), or ``None`` if the field was missing from the
            payload.
        divisor: Scale factor the raw value is divided by (e.g. ``10`` for
            temperatures, which travel in tenths of a degree).

    Returns:
        The reading as a float, or ``None`` if ``raw`` is ``None`` or equals
        :data:`~aiocamedomotic.const.ANALOG_INVALID_RAW` (the probe is
        unreachable).
    """
    if raw is None:
        return None
    value = float(raw)
    if value == ANALOG_INVALID_RAW:
        return None
    return value / divisor


def _raw_temperature_to_celsius(raw: int | float | str | None) -> float | None:
    """Convert a raw CAME temperature value to degrees Celsius.

    The CAME server encodes temperatures as integers in tenths of a degree
    Celsius (e.g., ``215`` means 21.5 °C, ``50`` means 5.0 °C).

    Args:
        raw: The raw value as reported by the server, or ``None`` if the
            field was missing from the payload.

    Returns:
        The temperature in degrees Celsius, or ``None`` if ``raw`` is
        ``None`` or equals
        :data:`~aiocamedomotic.const.ANALOG_INVALID_RAW` (the probe or
        thermostat is unreachable).
    """
    return _raw_analog_value(raw, divisor=10.0)


class EntityValidator:
    """Mixin class to validate the CAME entities."""

    @staticmethod
    def validate_data(
        data: Any,
        required_keys: Sequence[str],
        typed_keys: dict[str, type] | None = None,
    ) -> None:
        """
        Validates the necessary data fields in the provided dictionary.

        Args:
            data (dict): The data dictionary to validate.
            required_keys (list): A list of keys that must be present in the data.
            typed_keys (dict, optional): Mapping of key to expected type. For each
                entry, the value at that key must be an instance of the expected type.
                Keys in ``typed_keys`` should also appear in ``required_keys`` to
                ensure they are present before type-checking.

        Raises:
            ValueError: If the data is not a dict, any required key is missing,
                or any typed key has a value of the wrong type.
        """
        if not isinstance(data, dict):
            LOGGER.debug(
                "Validation failed: expected dict, got %s", type(data).__name__
            )
            raise ValueError("Provided data must be a dictionary.")

        missing_keys = [key for key in required_keys if key not in data]
        if missing_keys:
            LOGGER.debug("Validation failed: missing keys %s", missing_keys)
            raise ValueError(
                f"Data is missing required keys: {', '.join(missing_keys)}"
            )

        if typed_keys:
            for key, expected_type in typed_keys.items():
                if key in data and not isinstance(data[key], expected_type):
                    LOGGER.debug(
                        "Validation failed: key '%s' expected %s, got %s",
                        key,
                        expected_type.__name__,
                        type(data[key]).__name__,
                    )
                    raise ValueError(
                        f"Key '{key}' expected {expected_type.__name__}, "
                        f"got {type(data[key]).__name__}"
                    )
