# SPDX-FileCopyrightText: 2026 - GitHub user: fredericks1982
# SPDX-License-Identifier: Apache-2.0

"""
CAME Domotic analog input entity models.

This module implements the class for working with standalone analog input
sensors in a CAME Domotic system. Analog inputs represent read-only analog
sensors such as hygrometers, thermometers, and barometers exposed via the
``analogin`` feature. They provide sensor readings but do not support
control commands.

These sensors are independent of the thermoregulation system's
:class:`~aiocamedomotic.models.thermo_zone.AnalogSensor`, which is retrieved
from the ``thermo_list_resp`` endpoint. The same physical sensor may appear
in both endpoints.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..utils import EntityValidator, raw_temperature_to_celsius
from .base import CameEntity


@dataclass
class AnalogIn(CameEntity):
    """Standalone analog input sensor from the ``analogin_list_resp`` endpoint.

    Represents a read-only analog sensor (e.g. hygrometer, thermometer,
    barometer) exposed via the ``analogin`` feature.

    Args:
        raw_data: Dictionary containing the sensor data from the API.

    Raises:
        ValueError: If ``name`` or ``act_id`` keys are missing from
            the input data.

    """

    raw_data: dict[str, Any]

    def __post_init__(self) -> None:
        EntityValidator.validate_data(
            self.raw_data,
            required_keys=["name", "act_id"],
            typed_keys={"act_id": int},
        )

    @property
    def act_id(self) -> int:
        """Unique actuator/sensor identifier."""
        return self.raw_data["act_id"]

    @property
    def name(self) -> str:
        """Display name of the sensor."""
        return self.raw_data["name"]

    @property
    def value(self) -> float | None:
        """Sensor reading in the unit reported by :attr:`unit`, or ``None``.

        Returns ``None`` when the ``value`` field is missing. For
        temperature sensors (unit ``'C'``), also returns ``None`` when the
        server reports :data:`~aiocamedomotic.const.TEMPERATURE_INVALID_RAW`
        (probe unreachable).
        """
        raw = self.raw_data.get("value")
        if self.unit == "C":
            return raw_temperature_to_celsius(raw)
        if raw is None:
            return None
        return float(raw)

    @property
    def unit(self) -> str:
        """Unit of measurement (e.g. ``'C'``, ``'%'``, ``'hPa'``)."""
        return self.raw_data.get("unit", "")
