# SPDX-FileCopyrightText: 2026 - GitHub user: fredericks1982
# SPDX-License-Identifier: Apache-2.0

"""
Constants for the CAME Domotic API.
"""

from __future__ import annotations

from enum import Enum, IntEnum, StrEnum


class AckErrorCode(IntEnum):
    """ACK error codes returned by the CAME Domotic server.

    Each member carries a human-readable ``message`` and an ``is_auth``
    flag indicating whether the error is authentication-related.

    Because ``AckErrorCode`` is an :class:`~enum.IntEnum`, members compare
    equal to their integer value (e.g. ``AckErrorCode.INVALID_USER == 1``).

    Values:

    - ``INVALID_USER`` (1): Invalid user. **[auth]**
    - ``TOO_MANY_SESSIONS`` (3): Too many sessions during login. **[auth]**
    - ``JSON_SYNTAX_ERROR`` (4): Error occurred in JSON Syntax.
    - ``NO_SESSION_COMMAND_TAG`` (5): No session layer command tag.
    - ``UNRECOGNIZED_SESSION_COMMAND`` (6): Unrecognized session layer command.
    - ``NO_CLIENT_ID`` (7): No client ID in request.
    - ``WRONG_CLIENT_ID`` (8): Wrong client ID in request.
    - ``WRONG_APPLICATION_COMMAND`` (9): Wrong application command.
    - ``NO_REPLY`` (10): No reply to application command, maybe service down.
    - ``WRONG_APPLICATION_DATA`` (11): Wrong application data.
    """

    def __new__(
        cls, value: int, message: str = "", is_auth: bool = False
    ) -> AckErrorCode:
        obj = int.__new__(cls, value)
        obj._value_ = value
        return obj

    def __init__(self, value: int, message: str = "", is_auth: bool = False) -> None:
        self._message = message
        self._is_auth = is_auth

    @property
    def message(self) -> str:
        """Human-readable error message for this ACK code."""
        return self._message

    @property
    def is_auth(self) -> bool:
        """Whether this error code indicates an authentication failure."""
        return self._is_auth

    INVALID_USER = (1, "Invalid user.", True)
    TOO_MANY_SESSIONS = (3, "Too many sessions during login.", True)
    JSON_SYNTAX_ERROR = (4, "Error occurred in JSON Syntax.")
    NO_SESSION_COMMAND_TAG = (5, "No session layer command tag.")
    UNRECOGNIZED_SESSION_COMMAND = (6, "Unrecognized session layer command.")
    NO_CLIENT_ID = (7, "No client ID in request.")
    WRONG_CLIENT_ID = (8, "Wrong client ID in request.")
    WRONG_APPLICATION_COMMAND = (9, "Wrong application command.")
    NO_REPLY = (10, "No reply to application command, maybe service down.")
    WRONG_APPLICATION_DATA = (11, "Wrong application data.")


# Known MAC address OUI prefixes for CAME Domotic devices (BPT S.p.A.)
# These can be used for network autodiscovery of CAME ETI/Domo servers.
CAME_MAC_PREFIXES: tuple[str, ...] = ("00:1C:B2",)

ANALOG_INVALID_RAW: int = 0xEEEE
"""Raw analog value (``0xEEEE``, i.e. ``61166``) that the CAME server reports
while an analog probe or thermostat is unreachable (for example when it is
unpowered during a mains power outage).

The sentinel applies to every analog reading, whatever its unit: temperatures
(sent on the wire in tenths of a degree Celsius), humidity, pressure and so on.
The library never converts it into a reading: every temperature property and
every analog sensor ``value`` returns ``None`` instead.
"""

TEMPERATURE_INVALID_RAW: int = ANALOG_INVALID_RAW
"""Alias of :data:`ANALOG_INVALID_RAW`, kept for backward compatibility."""

# Default timeout in seconds for commands sent to the CAME server.
_DEFAULT_COMMAND_TIMEOUT: int = 30

# Long-poll window requested to the server (status_update_req "timeout" field).
# The firmware uses 10 s when the field is omitted.
_DEFAULT_LONG_POLL_SERVER_TIMEOUT: int = 25
_LONG_POLL_SERVER_TIMEOUT_MIN: int = 1
# Library policy, not a firmware limit: the server keeps the request open for the
# whole window. The cap exists because:
# - the session TTL is renewed only when the request starts, so very long windows
#   risk the session expiring mid-poll;
# - a stalled server is detected only after the window plus the HTTP margin;
# - a poll abandoned by the client stays open server-side until the window ends
#   and can swallow an event meant for the next poll;
# - longer windows gain nothing, since events are delivered as soon as they arrive.
_LONG_POLL_SERVER_TIMEOUT_MAX: int = 120
# HTTP timeout of the long poll = server window + margin. The margin covers the
# 1 s server tick, the web server latency and its occasional 10 s stalls.
_LONG_POLL_HTTP_MARGIN: int = 15
# Minimum margin accepted when the caller passes an explicit HTTP timeout.
_LONG_POLL_MIN_HTTP_MARGIN: int = 5

# Bounds for the server-supplied keep-alive timeout (applied in auth.py).
# Prevents re-login storms on zero/very-low values and runaway sessions on huge values.
_KEEP_ALIVE_MIN_SEC: int = 30
_KEEP_ALIVE_MAX_SEC: int = 3600


class DeviceType(IntEnum):
    """Device type IDs used by the CAME ETI/Domo system.

    Each device in the CAME Domotic system is associated with one of these type
    identifiers. Not all device types are currently supported by this library.

    Negative IDs are library-specific: they identify entity kinds that the
    CAME API does not assign a numeric type to.

    Values:
        - LOADSCTRL_RELAY (-5)
        - LOADSCTRL_METER (-4)
        - ANALOG_INPUT (-3)
        - ENERGY_SENSOR (-2)
        - ANALOG_SENSOR (-1)
        - LIGHT (0)
        - OPENING (1)
        - THERMOSTAT (2)
        - PAGE (3)
        - SCENARIO (4)
        - CAMERA (5)
        - SECURITY_PANEL (6)
        - SECURITY_AREA (7)
        - SECURITY_SCENARIO (8)
        - SECURITY_INPUT (9)
        - SECURITY_OUTPUT (10)
        - GENERIC_RELAY (11)
        - GENERIC_TEXT (12)
        - SOUND_ZONE (13)
        - DIGITAL_INPUT (14)
        - TIMER (15)
    """

    LOADSCTRL_RELAY = -5
    LOADSCTRL_METER = -4
    ANALOG_INPUT = -3
    ENERGY_SENSOR = -2
    ANALOG_SENSOR = -1
    LIGHT = 0
    OPENING = 1
    THERMOSTAT = 2
    PAGE = 3
    SCENARIO = 4
    CAMERA = 5
    SECURITY_PANEL = 6
    SECURITY_AREA = 7
    SECURITY_SCENARIO = 8
    SECURITY_INPUT = 9
    SECURITY_OUTPUT = 10
    GENERIC_RELAY = 11
    GENERIC_TEXT = 12
    SOUND_ZONE = 13
    DIGITAL_INPUT = 14
    TIMER = 15


# region Enums for building the JSON commands to be sent to the Came Domotic server


class _CommandType(Enum):
    'Values for the "sl_cmd" attribute'

    DATA_REQUEST = "sl_data_req"
    REGISTRATION_REQUEST = "sl_registration_req"
    KEEP_ALIVE_REQUEST = "sl_keep_alive_req"
    LOGOUT_REQUEST = "sl_logout_req"
    USERS_LIST_REQUEST = "sl_users_list_req"
    ADD_USER_REQUEST = "sl_add_user_req"
    DELETE_USER_REQUEST = "sl_del_user_req"
    CHANGE_USER_PASSWORD_REQUEST = "sl_user_pwd_change_req"  # nosec B105


class _CommandName(Enum):
    'Values for the "cmd_name" attribute in the "sl_appl_msg" payload key'

    # Lists
    FEATURE_LIST = "feature_list_req"
    FLOOR_LIST = "floor_list_req"
    ROOM_LIST = "room_list_req"
    LIGHT_LIST = "light_list_req"
    OPENINGS_LIST = "openings_list_req"
    SCENARIOS_LIST = "scenarios_list_req"
    RELAYS_LIST = "relays_list_req"
    THERMO_LIST = "thermo_list_req"
    METERS_LIST = "meters_list_req"
    LOADSCTRL_METER_LIST = "loadsctrl_meter_list_req"
    LOADSCTRL_RELAY_LIST = "loadsctrl_relay_list_req"
    DIGITALIN_LIST = "digitalin_list_req"
    ANALOGIN_LIST = "analogin_list_req"
    TIMERS_LIST = "timers_list_req"
    IRRIGATION_LIST = "irrigation_list_req"
    SOUND_ROOM_LIST = "sound_room_list_req"
    TVCC_CAMERAS_LIST = "tvcc_cameras_list_req"
    # Nested lists (topology-aware)
    NESTED_LIGHT_LIST = "nested_light_list_req"
    NESTED_OPENINGS_LIST = "nested_openings_list_req"
    NESTED_THERMO_LIST = "nested_thermo_list_req"
    # Status
    STATUS_UPDATE = "status_update_req"
    # Actions
    LIGHT_SWITCH = "light_switch_req"
    OPENING_MOVE = "opening_move_req"
    SCENARIO_ACTIVATION = "scenario_activation_req"
    SCENARIO_ACTIVATION_BY_NAME = "scenario_activation_by_name_req"
    # Custom scenario recording: note that the start/done commands carry no
    # "_req" suffix. Rename/delete return a generic_reply, so only the
    # start/done commands have a _CommandNameResponse counterpart.
    SCENARIO_REGISTRATION_START = "scenario_registration_start"
    SCENARIO_REGISTRATION_DONE = "scenario_registration_done"
    SCENARIO_RENAME = "scenario_rename_req"
    SCENARIO_DELETE = "scenario_delete_req"
    RELAY_ACTIVATION = "relay_activation_req"
    RELAY_TIMED = "relay_timed_req"
    THERMO_ZONE_CONFIG = "thermo_zone_config_req"
    THERMO_SEASON = "thermo_season_req"
    TIMERS_ENABLE = "timers_enable_req"
    TIMERS_ENABLE_DAY = "timers_enable_day_req"
    TIMERS_SET = "timers_set_req"
    DIGITALIN_ACK = "digitalin_ack_req"
    # Energy: the reset ack carries no cmd_name, so there is no
    # _CommandNameResponse counterpart.
    ENERGY_RESET_STORE = "energy_reset_store_req"
    # Irrigation: the force/set/detail acks carry no reliable resp cmd_name
    # (a generic_reply is returned), so only the list request has a
    # _CommandNameResponse counterpart.
    IRRIGATION_DETAIL = "irrigation_detail_req"
    IRRIGATION_FORCE = "irrigation_force_req"
    IRRIGATION_SET = "irrigation_set_req"
    # Sound zones: the switch/suftif acks carry no reliable resp cmd_name
    # (a generic_reply is returned), so only the list and single-zone
    # refresh requests have _CommandNameResponse counterparts.
    SOUND_ROOM_SRC = "sound_room_src_req"
    SOUND_SWITCH = "sound_switch_req"
    SUFTIF_CMD = "suftif_cmd_req"
    # Loadsctrl set commands: the server ack carries no cmd_name, so there is
    # no _CommandNameResponse counterpart for these two.
    LOADSCTRL_RELAY_SET = "loadsctrl_relay_set_req"
    LOADSCTRL_METER_SET = "loadsctrl_meter_set_req"
    TERMINALS_GROUPS_LIST = "terminals_groups_list_req"
    MAP_DESCR = "map_descr_req"
    DATETIME = "datetime_req"


class _CommandNameResponse(Enum):
    "Values for validating the response type to a CAME Domotic request"

    # Lists
    FEATURE_LIST = "feature_list_resp"
    FLOOR_LIST = "floor_list_resp"
    ROOM_LIST = "room_list_resp"
    LIGHT_LIST = "light_list_resp"
    OPENINGS_LIST = "openings_list_resp"
    SCENARIOS_LIST = "scenarios_list_resp"
    RELAYS_LIST = "relays_list_resp"
    THERMO_LIST = "thermo_list_resp"
    METERS_LIST = "meters_list_resp"
    LOADSCTRL_METER_LIST = "loadsctrl_meter_list_resp"
    LOADSCTRL_RELAY_LIST = "loadsctrl_relay_list_resp"
    DIGITALIN_LIST = "digitalin_list_resp"
    ANALOGIN_LIST = "analogin_list_resp"
    TIMERS_LIST = "timers_list_resp"
    IRRIGATION_LIST = "irrigation_list_resp"
    SOUND_ROOM_LIST = "sound_room_list_resp"
    SOUND_ROOM_SRC = "sound_room_src_resp"
    TVCC_CAMERAS_LIST = "tvcc_cameras_list_resp"
    TERMINALS_GROUPS_LIST = "terminals_groups_list_resp"
    MAP_DESCR = "map_descr_resp"
    DATETIME = "datetime_resp"
    # Status
    STATUS_UPDATE = "status_update_resp"
    # Actions
    DIGITALIN_ACK = "digitalin_ack_resp"
    SCENARIO_REGISTRATION = "scenario_registration_resp"
    SCENARIO_REGISTRATION_DONE = "scenario_registration_done_resp"


class _TopologicScope(Enum):
    "Topologic scopes used in the CAME Domotic requests"

    PLANT = "plant"


class ServerFeature(StrEnum):
    """Server feature identifiers reported by the CAME Domotic server.

    Each member corresponds to a functional block (e.g. lights, openings).
    Because ``ServerFeature`` is a :class:`~enum.StrEnum`, each member **is**
    its string value (e.g. ``ServerFeature.LIGHTS == "lights"`` is ``True``),
    so members can be compared directly against the plain strings in
    :attr:`~aiocamedomotic.models.base.ServerInfo.features`.

    Values:
        - ``LIGHTS`` ("lights") — on/off, dimmable and RGB lights
        - ``OPENINGS`` ("openings") — shutters, awnings, and motorized covers
        - ``RELAYS`` ("relays") — simple on/off relay switches
        - ``THERMOREGULATION`` ("thermoregulation") — climate zones and analog sensors
        - ``SCENARIOS`` ("scenarios") — pre-configured automation sequences
        - ``DIGITALIN`` ("digitalin") — read-only binary sensors (buttons, contacts)
        - ``ANALOGIN`` ("analogin") — read-only standalone analog sensors
        - ``ENERGY`` ("energy") — energy meters
        - ``LOADSCTRL`` ("loadsctrl") — load control / management
        - ``TIMERS`` ("timers") — time-based scheduling entities
    """

    LIGHTS = "lights"
    OPENINGS = "openings"
    RELAYS = "relays"
    THERMOREGULATION = "thermoregulation"
    SCENARIOS = "scenarios"
    DIGITALIN = "digitalin"
    ANALOGIN = "analogin"
    ENERGY = "energy"
    LOADSCTRL = "loadsctrl"
    TIMERS = "timers"


# Mapping from server feature to (nested request cmd_name, expected response cmd_name).
# Used by async_get_topology to determine which nested commands to send.
_FEATURE_TO_NESTED_CMD: dict[ServerFeature, tuple[str, str]] = {
    ServerFeature.LIGHTS: (
        _CommandName.NESTED_LIGHT_LIST.value,
        _CommandNameResponse.LIGHT_LIST.value,
    ),
    ServerFeature.OPENINGS: (
        _CommandName.NESTED_OPENINGS_LIST.value,
        _CommandNameResponse.OPENINGS_LIST.value,
    ),
    ServerFeature.THERMOREGULATION: (
        _CommandName.NESTED_THERMO_LIST.value,
        _CommandNameResponse.THERMO_LIST.value,
    ),
}

# Features whose nested response uses a 3-level hierarchy (Floor → Room → Device).
# Other features (e.g. thermoregulation) use a 2-level hierarchy (Floor → Device).
_NESTED_3LEVEL_FEATURES: frozenset[ServerFeature] = frozenset(
    {ServerFeature.LIGHTS, ServerFeature.OPENINGS}
)


# endregion


class UpdateIndicator(Enum):
    """Known status-update indication cmd_names from the CAME API.

    These identify the type of state change in a ``status_update_resp`` result
    item. Some indicators have two variants: one observed in real API traffic
    and one documented in API_reference.md. Both are mapped for firmware
    compatibility.

    Values:
        - LIGHT ("light_switch_ind")
        - OPENING ("opening_move_ind")
        - RELAY ("relay_status_ind")
        - THERMOSTAT ("thermo_zone_info_ind")
        - DIGITAL_INPUT ("digitalin_status_ind")
        - ANALOG_INPUT ("analogin_status_ind")
        - SCENARIO_STATUS ("scenario_status_ind")
        - SCENARIO_ACTIVATION ("scenario_activation_ind")
        - ENERGY_METER ("meter_instant_power_ind")
        - LOADSCTRL_METER ("loadsctrl_meter_ind")
        - LOADSCTRL_RELAY ("loadsctrl_relay_ind")
        - PLANT ("plant_update_ind")
        - LIGHT_LEGACY ("light_update_ind")
        - OPENING_LEGACY ("opening_update_ind")
        - THERMOSTAT_LEGACY ("thermo_update_ind")
        - RELAY_LEGACY ("relay_update_ind")
        - DIGITAL_INPUT_LEGACY ("digitalin_update_ind")
        - ANALOG_INPUT_LEGACY ("analogin_update_ind")
        - TIMER ("timer_info_ind")
        - SCENARIO_USER_LEGACY ("scenario_user_ind")
        - TIMER_LEGACY ("timer_update_ind")
    """

    # Traffic-observed names
    LIGHT = "light_switch_ind"
    OPENING = "opening_move_ind"
    RELAY = "relay_status_ind"
    THERMOSTAT = "thermo_zone_info_ind"
    DIGITAL_INPUT = "digitalin_status_ind"
    ANALOG_INPUT = "analogin_status_ind"
    SCENARIO_STATUS = "scenario_status_ind"
    SCENARIO_ACTIVATION = "scenario_activation_ind"
    ENERGY_METER = "meter_instant_power_ind"
    LOADSCTRL_METER = "loadsctrl_meter_ind"
    LOADSCTRL_RELAY = "loadsctrl_relay_ind"
    TIMER = "timer_info_ind"
    PLANT = "plant_update_ind"
    # API_reference.md variants (kept for firmware compatibility)
    LIGHT_LEGACY = "light_update_ind"
    OPENING_LEGACY = "opening_update_ind"
    THERMOSTAT_LEGACY = "thermo_update_ind"
    RELAY_LEGACY = "relay_update_ind"
    DIGITAL_INPUT_LEGACY = "digitalin_update_ind"
    ANALOG_INPUT_LEGACY = "analogin_update_ind"
    SCENARIO_USER_LEGACY = "scenario_user_ind"
    TIMER_LEGACY = "timer_update_ind"


# Mapping from status update cmd_name to DeviceType
_UPDATE_CMD_TO_DEVICE_TYPE: dict[str, DeviceType] = {
    # Traffic-observed indicator names
    "light_switch_ind": DeviceType.LIGHT,
    "opening_move_ind": DeviceType.OPENING,
    "thermo_zone_info_ind": DeviceType.THERMOSTAT,
    "digitalin_status_ind": DeviceType.DIGITAL_INPUT,
    "analogin_status_ind": DeviceType.ANALOG_INPUT,
    "scenario_status_ind": DeviceType.SCENARIO,
    "scenario_activation_ind": DeviceType.SCENARIO,
    "meter_instant_power_ind": DeviceType.ENERGY_SENSOR,
    "loadsctrl_meter_ind": DeviceType.LOADSCTRL_METER,
    "loadsctrl_relay_ind": DeviceType.LOADSCTRL_RELAY,
    "relay_status_ind": DeviceType.GENERIC_RELAY,
    # API_reference.md variant names (firmware compatibility)
    "light_update_ind": DeviceType.LIGHT,
    "opening_update_ind": DeviceType.OPENING,
    "thermo_update_ind": DeviceType.THERMOSTAT,
    "relay_update_ind": DeviceType.GENERIC_RELAY,
    "digitalin_update_ind": DeviceType.DIGITAL_INPUT,
    "analogin_update_ind": DeviceType.ANALOG_INPUT,
    "scenario_user_ind": DeviceType.SCENARIO,
    # Timer indicators
    "timer_info_ind": DeviceType.TIMER,
    "timer_update_ind": DeviceType.TIMER,
    # plant_update_ind intentionally omitted: it requires full cache
    # invalidation, not a per-device update
}

# Mapping from DeviceType to the corresponding server feature
_DEVICE_TYPE_TO_FEATURE: dict[DeviceType, ServerFeature] = {
    DeviceType.LIGHT: ServerFeature.LIGHTS,
    DeviceType.OPENING: ServerFeature.OPENINGS,
    DeviceType.GENERIC_RELAY: ServerFeature.RELAYS,
    DeviceType.THERMOSTAT: ServerFeature.THERMOREGULATION,
    DeviceType.SCENARIO: ServerFeature.SCENARIOS,
    DeviceType.DIGITAL_INPUT: ServerFeature.DIGITALIN,
    DeviceType.ENERGY_SENSOR: ServerFeature.ENERGY,
    DeviceType.LOADSCTRL_METER: ServerFeature.LOADSCTRL,
    DeviceType.LOADSCTRL_RELAY: ServerFeature.LOADSCTRL,
    DeviceType.ANALOG_INPUT: ServerFeature.ANALOGIN,
    DeviceType.TIMER: ServerFeature.TIMERS,
}
