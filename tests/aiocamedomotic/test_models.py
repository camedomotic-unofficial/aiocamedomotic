# SPDX-FileCopyrightText: 2026 - GitHub user: fredericks1982
# SPDX-License-Identifier: Apache-2.0

# pylint: disable=missing-module-docstring
# pylint: disable=missing-function-docstring
# pylint: disable=redefined-outer-name
# pylint: disable=protected-access


import logging
from unittest.mock import AsyncMock, patch

import pytest

from aiocamedomotic import Auth
from aiocamedomotic.const import (
    _DEVICE_TYPE_TO_FEATURE,
    _UPDATE_CMD_TO_DEVICE_TYPE,
    ANALOG_INVALID_RAW,
    DeviceType,
    ServerFeature,
    UpdateIndicator,
)
from aiocamedomotic.errors import CameDomoticAuthError, CameDomoticServerError
from aiocamedomotic.models import (
    AnalogIn,
    AnalogInUpdate,
    AnalogSensor,
    AnalogSensorType,
    Camera,
    DeviceUpdate,
    DigitalInput,
    DigitalInputStatus,
    DigitalInputType,
    DigitalInputUpdate,
    EnergyMeterType,
    EnergyMeterUpdate,
    Floor,
    Light,
    LightStatus,
    LightType,
    LightUpdate,
    LoadsCtrlMeterUpdate,
    LoadsCtrlRelayStatus,
    LoadsCtrlRelayUpdate,
    Opening,
    OpeningStatus,
    OpeningType,
    OpeningUpdate,
    PlantUpdate,
    Relay,
    RelayStatus,
    RelayUpdate,
    Room,
    Scenario,
    ScenarioStatus,
    ScenarioUpdate,
    ServerInfo,
    TerminalGroup,
    ThermoProfile,
    ThermoZone,
    ThermoZoneFanSpeed,
    ThermoZoneMode,
    ThermoZoneSeason,
    ThermoZoneStatus,
    ThermoZoneUpdate,
    TimerUpdate,
    UpdateList,
    User,
    get_update_device_type,
    parse_update,
)
from tests.aiocamedomotic.mocked_responses import (
    LOADSCTRL_METER_IND_STATUS_UPDATE_RESP,
    LOADSCTRL_RELAY_IND_STATUS_UPDATE_RESP,
    METER_INSTANT_POWER_IND_STATUS_UPDATE_RESP,
    STATUS_UPDATE_RESP,
)


class TestDeviceType:
    def test_enum_values(self):
        assert DeviceType.LOADSCTRL_RELAY == -5
        assert DeviceType.LOADSCTRL_METER == -4
        assert DeviceType.ANALOG_INPUT == -3
        assert DeviceType.ENERGY_SENSOR == -2
        assert DeviceType.ANALOG_SENSOR == -1
        assert DeviceType.LIGHT == 0
        assert DeviceType.OPENING == 1
        assert DeviceType.THERMOSTAT == 2
        assert DeviceType.PAGE == 3
        assert DeviceType.SCENARIO == 4
        assert DeviceType.CAMERA == 5
        assert DeviceType.SECURITY_PANEL == 6
        assert DeviceType.SECURITY_AREA == 7
        assert DeviceType.SECURITY_SCENARIO == 8
        assert DeviceType.SECURITY_INPUT == 9
        assert DeviceType.SECURITY_OUTPUT == 10
        assert DeviceType.GENERIC_RELAY == 11
        assert DeviceType.GENERIC_TEXT == 12
        assert DeviceType.SOUND_ZONE == 13
        assert DeviceType.DIGITAL_INPUT == 14
        assert DeviceType.TIMER == 15

    def test_lookup_by_value(self):
        assert DeviceType(0) == DeviceType.LIGHT
        assert DeviceType(-2) == DeviceType.ENERGY_SENSOR
        assert DeviceType(14) == DeviceType.DIGITAL_INPUT

    def test_unknown_value_raises(self):
        with pytest.raises(ValueError):
            DeviceType(99)

    def test_update_cmd_to_device_type_mapping(self):
        # Traffic-observed indicator names
        assert _UPDATE_CMD_TO_DEVICE_TYPE["light_switch_ind"] == DeviceType.LIGHT
        assert _UPDATE_CMD_TO_DEVICE_TYPE["opening_move_ind"] == DeviceType.OPENING
        assert (
            _UPDATE_CMD_TO_DEVICE_TYPE["thermo_zone_info_ind"] == DeviceType.THERMOSTAT
        )
        assert (
            _UPDATE_CMD_TO_DEVICE_TYPE["digitalin_status_ind"]
            == DeviceType.DIGITAL_INPUT
        )
        assert _UPDATE_CMD_TO_DEVICE_TYPE["scenario_status_ind"] == DeviceType.SCENARIO
        assert (
            _UPDATE_CMD_TO_DEVICE_TYPE["scenario_activation_ind"] == DeviceType.SCENARIO
        )
        assert (
            _UPDATE_CMD_TO_DEVICE_TYPE["relay_status_ind"] == DeviceType.GENERIC_RELAY
        )
        assert (
            _UPDATE_CMD_TO_DEVICE_TYPE["meter_instant_power_ind"]
            == DeviceType.ENERGY_SENSOR
        )
        assert (
            _UPDATE_CMD_TO_DEVICE_TYPE["loadsctrl_meter_ind"]
            == DeviceType.LOADSCTRL_METER
        )
        assert (
            _UPDATE_CMD_TO_DEVICE_TYPE["loadsctrl_relay_ind"]
            == DeviceType.LOADSCTRL_RELAY
        )
        # API_reference.md variant names (firmware compatibility)
        assert _UPDATE_CMD_TO_DEVICE_TYPE["light_update_ind"] == DeviceType.LIGHT
        assert _UPDATE_CMD_TO_DEVICE_TYPE["opening_update_ind"] == DeviceType.OPENING
        assert (
            _UPDATE_CMD_TO_DEVICE_TYPE["relay_update_ind"] == DeviceType.GENERIC_RELAY
        )
        assert _UPDATE_CMD_TO_DEVICE_TYPE["thermo_update_ind"] == DeviceType.THERMOSTAT
        assert (
            _UPDATE_CMD_TO_DEVICE_TYPE["digitalin_update_ind"]
            == DeviceType.DIGITAL_INPUT
        )
        assert _UPDATE_CMD_TO_DEVICE_TYPE["scenario_user_ind"] == DeviceType.SCENARIO

    def test_device_type_to_feature_mapping(self):
        assert _DEVICE_TYPE_TO_FEATURE[DeviceType.LIGHT] == ServerFeature.LIGHTS
        assert _DEVICE_TYPE_TO_FEATURE[DeviceType.OPENING] == ServerFeature.OPENINGS
        assert _DEVICE_TYPE_TO_FEATURE[DeviceType.GENERIC_RELAY] == ServerFeature.RELAYS
        assert (
            _DEVICE_TYPE_TO_FEATURE[DeviceType.THERMOSTAT]
            == ServerFeature.THERMOREGULATION
        )
        assert _DEVICE_TYPE_TO_FEATURE[DeviceType.SCENARIO] == ServerFeature.SCENARIOS
        assert (
            _DEVICE_TYPE_TO_FEATURE[DeviceType.DIGITAL_INPUT] == ServerFeature.DIGITALIN
        )
        assert _DEVICE_TYPE_TO_FEATURE[DeviceType.ENERGY_SENSOR] == ServerFeature.ENERGY
        assert (
            _DEVICE_TYPE_TO_FEATURE[DeviceType.LOADSCTRL_METER]
            == ServerFeature.LOADSCTRL
        )
        assert (
            _DEVICE_TYPE_TO_FEATURE[DeviceType.LOADSCTRL_RELAY]
            == ServerFeature.LOADSCTRL
        )


class TestServerInfo:
    def test_initialization(self):
        features = ["Feature1", "Feature2"]
        server_info = ServerInfo(
            keycode="keycode1",
            serial="serial1",
            swver="swver1",
            type="type1",
            board="board1",
            features=features,
        )

        assert server_info.keycode == "keycode1"
        assert server_info.swver == "swver1"
        assert server_info.type == "type1"
        assert server_info.board == "board1"
        assert server_info.serial == "serial1"
        assert server_info.features == features

    def test_initialization_nullable(self):
        features = ["Feature1", "Feature2"]
        server_info = ServerInfo(
            keycode="keycode1",
            serial="serial1",
            features=features,
        )

        assert server_info.keycode == "keycode1"
        assert server_info.serial == "serial1"
        assert server_info.features == features
        assert server_info.type is None
        assert server_info.board is None
        assert server_info.swver is None

    def test_initialization_invalid(self):
        with pytest.raises(TypeError):
            server_info = (  # pylint: disable=unused-variable # noqa: F841
                ServerInfo()  # pylint: disable=no-value-for-parameter
            )

    def test_missing_keycode(self):
        with pytest.raises(
            ValueError, match="Missing required ServerInfo properties: keycode"
        ):
            ServerInfo(keycode=None, serial="12345", features=["lights", "openings"])

    def test_missing_serial(self):
        with pytest.raises(
            ValueError, match="Missing required ServerInfo properties: serial"
        ):
            ServerInfo(
                keycode="001122AABBCC",
                serial=None,
                features=["lights", "openings"],
            )

    def test_missing_features(self):
        with pytest.raises(
            ValueError, match="Missing required ServerInfo properties: features"
        ):
            ServerInfo(keycode="001122AABBCC", serial="12345", features=None)

    def test_missing_multiple_fields(self):
        with pytest.raises(
            ValueError,
            match="Missing required ServerInfo properties: keycode, serial",
        ):
            ServerInfo(keycode=None, serial=None, features=["lights", "openings"])

    def test_all_optional_fields_none(self):
        server_info = ServerInfo(
            keycode="001122AABBCC",
            serial="12345",
            features=["lights", "openings"],
            swver=None,
            type=None,
            board=None,
        )

        assert server_info.keycode == "001122AABBCC"
        assert server_info.serial == "12345"
        assert server_info.features == ["lights", "openings"]
        assert server_info.swver is None
        assert server_info.type is None
        assert server_info.board is None


class TestUser:
    def test_initialization(self, auth_instance):
        raw_data = {"name": "Test User"}
        user = User(raw_data, auth_instance)

        assert user.auth == auth_instance
        assert user.raw_data == raw_data
        assert user.name == "Test User"

    def test_invalid_input(self, auth_instance):
        # Test null raw_data
        raw_data = None
        with pytest.raises(ValueError):
            User(raw_data, auth_instance)

        # Test missing "name" key in raw_data
        raw_data = {"unknown_key": "Invalid value"}
        with pytest.raises(ValueError):
            User(raw_data, auth_instance)

    @pytest.mark.asyncio
    async def test_async_set_as_current_user_success(self):
        mock_auth = AsyncMock(spec=Auth)
        backup_credentials = ("old_user", "old_pass", "client_id", 123, 30, 1)
        mock_auth.backup_auth_credentials.return_value = backup_credentials

        user_data = {"name": "new_user", "id": 123}
        user = User(user_data, mock_auth)

        await user.async_set_as_current_user("new_password")

        mock_auth.backup_auth_credentials.assert_called_once()
        mock_auth.async_logout.assert_called_once()
        mock_auth.update_auth_credentials.assert_called_once_with(
            "new_user", "new_password"
        )
        mock_auth.async_login.assert_called_once()

    @pytest.mark.asyncio
    async def test_attempt_login_as_current_user(self):
        mock_auth = AsyncMock(spec=Auth)

        user_data = {"name": "test_user", "id": 123}
        user = User(user_data, mock_auth)

        await user._attempt_login_as_current_user("test_password")

        mock_auth.async_logout.assert_called_once()
        mock_auth.update_auth_credentials.assert_called_once_with(
            "test_user", "test_password"
        )
        mock_auth.async_login.assert_called_once()

    @pytest.mark.asyncio
    async def test_async_set_as_current_user_failure_restores_credentials(self):
        mock_auth = AsyncMock(spec=Auth)
        backup_credentials = ("old_user", "old_pass", "client_id", 123, 30, 1)
        mock_auth.backup_auth_credentials.return_value = backup_credentials

        user_data = {"name": "new_user", "id": 123}
        user = User(user_data, mock_auth)

        mock_auth.async_logout.side_effect = CameDomoticAuthError("Login failed")

        with pytest.raises(CameDomoticAuthError, match="Login failed"):
            await user.async_set_as_current_user("new_password")

        mock_auth.backup_auth_credentials.assert_called_once()
        mock_auth.restore_auth_credentials.assert_called_once_with(backup_credentials)

    @pytest.mark.asyncio
    async def test_attempt_login_as_current_user_login_failure(self):
        mock_auth = AsyncMock(spec=Auth)
        mock_auth.async_login.side_effect = CameDomoticAuthError("Login failed")

        user_data = {"name": "test_user", "id": 123}
        user = User(user_data, mock_auth)

        with pytest.raises(CameDomoticAuthError, match="Login failed"):
            await user._attempt_login_as_current_user("test_password")

        mock_auth.async_logout.assert_called_once()
        mock_auth.update_auth_credentials.assert_called_once_with(
            "test_user", "test_password"
        )

    @pytest.mark.asyncio
    async def test_async_delete_sends_correct_command(self):
        mock_auth = AsyncMock(spec=Auth)
        mock_auth.current_username = "other_user"
        user = User({"name": "user_to_delete"}, mock_auth)

        await user.async_delete()

        mock_auth.async_send_command.assert_called_once_with(
            {},
            command_type="sl_del_user_req",
            additional_payload={"sl_login": "user_to_delete"},
        )

    @pytest.mark.asyncio
    async def test_async_delete_raises_for_current_user(self):
        mock_auth = AsyncMock(spec=Auth)
        mock_auth.current_username = "current_user"
        user = User({"name": "current_user"}, mock_auth)

        with pytest.raises(ValueError, match="currently authenticated"):
            await user.async_delete()

        mock_auth.async_send_command.assert_not_called()

    @pytest.mark.asyncio
    async def test_async_change_password_sends_correct_command(self):
        mock_auth = AsyncMock(spec=Auth)
        mock_auth.current_username = "other_user"
        mock_auth.async_send_command.return_value = {
            "sl_cmd": "sl_user_pwd_change_ack",
            "sl_user_pwd_change_ack_reason": 0,
            "sl_ack_reason": 0,
            "sl_data_ack_reason": 0,
        }
        user = User({"name": "existing_user"}, mock_auth)

        await user.async_change_password("current_password", "new_password")

        mock_auth.async_send_command.assert_called_once_with(
            {},
            command_type="sl_user_pwd_change_req",
            additional_payload={
                "sl_login": "existing_user",
                "sl_pwd": "current_password",
                "sl_new_pwd": "new_password",
            },
        )

    @pytest.mark.asyncio
    async def test_async_change_password_raises_on_ack_failure(self):
        mock_auth = AsyncMock(spec=Auth)
        mock_auth.current_username = "other_user"
        mock_auth.async_send_command.return_value = {
            "sl_cmd": "sl_user_pwd_change_ack",
            "sl_user_pwd_change_ack_reason": 1,
            "sl_ack_reason": 0,
            "sl_data_ack_reason": 0,
        }
        user = User({"name": "existing_user"}, mock_auth)

        with pytest.raises(
            CameDomoticServerError, match="sl_user_pwd_change_ack_reason=1"
        ):
            await user.async_change_password("current_password", "new_password")

    @pytest.mark.asyncio
    async def test_async_change_password_updates_stored_password_for_current_user(self):
        mock_auth = AsyncMock(spec=Auth)
        mock_auth.current_username = "existing_user"
        mock_auth.async_send_command.return_value = {
            "sl_cmd": "sl_user_pwd_change_ack",
            "sl_user_pwd_change_ack_reason": 0,
            "sl_ack_reason": 0,
            "sl_data_ack_reason": 0,
        }
        user = User({"name": "existing_user"}, mock_auth)

        await user.async_change_password("current_password", "new_password")

        mock_auth._update_stored_password.assert_called_once_with("new_password")

    @pytest.mark.asyncio
    async def test_async_change_password_does_not_update_stored_password_for_other_user(
        self,
    ):
        mock_auth = AsyncMock(spec=Auth)
        mock_auth.current_username = "other_user"
        mock_auth.async_send_command.return_value = {
            "sl_cmd": "sl_user_pwd_change_ack",
            "sl_user_pwd_change_ack_reason": 0,
            "sl_ack_reason": 0,
            "sl_data_ack_reason": 0,
        }
        user = User({"name": "existing_user"}, mock_auth)

        await user.async_change_password("current_password", "new_password")

        mock_auth._update_stored_password.assert_not_called()


class TestTerminalGroup:
    def test_initialization(self):
        raw_data = {"group_name": "ETI/Domo", "group_id": 1}
        group = TerminalGroup(raw_data)

        assert group.name == "ETI/Domo"
        assert group.id == 1
        assert group.raw_data == raw_data

    def test_invalid_input_missing_group_name(self):
        with pytest.raises(ValueError):
            TerminalGroup({"group_id": 1})

    def test_invalid_input_missing_group_id(self):
        with pytest.raises(ValueError):
            TerminalGroup({"group_name": "ETI/Domo"})

    def test_invalid_input_none(self):
        with pytest.raises(ValueError):
            TerminalGroup(None)


class TestUpdateList:
    def test_init_with_data(self):
        updates = UpdateList(STATUS_UPDATE_RESP.get("result"))
        assert updates.data == STATUS_UPDATE_RESP.get("result")

    def test_init_without_data(self):
        updates = UpdateList()
        assert updates.data == []

    def test_init_with_empty_data(self):
        updates = UpdateList({})
        assert updates.data == []

    def test_init_with_non_dict_data(self):
        updates = UpdateList(12345)
        assert updates.data == []

    def test_get_update_device_type_known(self):
        # Traffic-observed names
        assert (
            get_update_device_type({"cmd_name": "light_switch_ind"}) == DeviceType.LIGHT
        )
        assert (
            get_update_device_type({"cmd_name": "opening_move_ind"})
            == DeviceType.OPENING
        )
        assert (
            get_update_device_type({"cmd_name": "thermo_zone_info_ind"})
            == DeviceType.THERMOSTAT
        )
        assert (
            get_update_device_type({"cmd_name": "digitalin_status_ind"})
            == DeviceType.DIGITAL_INPUT
        )
        assert (
            get_update_device_type({"cmd_name": "scenario_status_ind"})
            == DeviceType.SCENARIO
        )
        # Legacy names
        assert (
            get_update_device_type({"cmd_name": "light_update_ind"}) == DeviceType.LIGHT
        )
        assert (
            get_update_device_type({"cmd_name": "opening_update_ind"})
            == DeviceType.OPENING
        )

    def test_get_update_device_type_unknown(self):
        assert get_update_device_type({"cmd_name": "plant_update_ind"}) is None

    def test_get_update_device_type_missing_cmd_name(self):
        assert get_update_device_type({}) is None


class TestDeviceUpdate:
    def test_parse_light_update(self):
        raw = {
            "cmd_name": "light_switch_ind",
            "act_id": 32,
            "name": "Lampada studio",
            "floor_ind": 37,
            "room_ind": 42,
            "status": 0,
            "type": "DIMMER",
            "perc": 94,
        }
        update = parse_update(raw)
        assert isinstance(update, LightUpdate)
        assert update.act_id == 32
        assert update.name == "Lampada studio"
        assert update.floor_ind == 37
        assert update.room_ind == 42
        assert update.status == LightStatus.OFF
        assert update.light_type == LightType.DIMMER
        assert update.perc == 94
        assert update.rgb is None
        assert update.device_type == DeviceType.LIGHT
        assert update.device_id == 32
        assert update.update_indicator == UpdateIndicator.LIGHT

    def test_parse_light_update_rgb(self):
        raw = {
            "cmd_name": "light_switch_ind",
            "act_id": 10,
            "name": "Led RGB",
            "floor_ind": 1,
            "room_ind": 2,
            "status": 1,
            "type": "RGB",
            "perc": 50,
            "rgb": [255, 128, 0],
        }
        update = parse_update(raw)
        assert isinstance(update, LightUpdate)
        assert update.light_type == LightType.RGB
        assert update.rgb == [255, 128, 0]

    def test_parse_light_update_unknown_type(self):
        raw = {
            "cmd_name": "light_switch_ind",
            "act_id": 10,
            "name": "Led",
            "status": 1,
            "type": "SOMETHING_NEW",
        }
        update = parse_update(raw)
        assert isinstance(update, LightUpdate)
        assert update.light_type == LightType.UNKNOWN

    def test_parse_opening_update(self):
        raw = {
            "cmd_name": "opening_move_ind",
            "open_act_id": 62,
            "close_act_id": 63,
            "name": "Tapparella Bagno Camera matrimo",
            "floor_ind": 37,
            "room_ind": 54,
            "status": 2,
        }
        update = parse_update(raw)
        assert isinstance(update, OpeningUpdate)
        assert update.open_act_id == 62
        assert update.close_act_id == 63
        assert update.name == "Tapparella Bagno Camera matrimo"
        assert update.status == OpeningStatus.CLOSING
        assert update.device_type == DeviceType.OPENING
        assert update.device_id == 62
        assert update.update_indicator == UpdateIndicator.OPENING

    def test_parse_opening_update_unknown_status(self):
        raw = {
            "cmd_name": "opening_move_ind",
            "open_act_id": 1,
            "close_act_id": 2,
            "name": "Test",
            "status": 99,
        }
        update = parse_update(raw)
        assert isinstance(update, OpeningUpdate)
        assert update.status == OpeningStatus.UNKNOWN

    def test_parse_relay_update(self):
        raw = {
            "cmd_name": "relay_status_ind",
            "act_id": 31,
            "name": "Garden Pump",
            "floor_ind": 2,
            "room_ind": 3,
            "status": 1,
        }
        update = parse_update(raw)
        assert isinstance(update, RelayUpdate)
        assert update.act_id == 31
        assert update.name == "Garden Pump"
        assert update.floor_ind == 2
        assert update.room_ind == 3
        assert update.status == RelayStatus.ON
        assert update.device_type == DeviceType.GENERIC_RELAY
        assert update.device_id == 31
        assert update.update_indicator == UpdateIndicator.RELAY

    def test_parse_relay_update_legacy(self):
        raw = {
            "cmd_name": "relay_update_ind",
            "act_id": 32,
            "name": "Gate Motor",
            "status": 0,
        }
        update = parse_update(raw)
        assert isinstance(update, RelayUpdate)
        assert update.act_id == 32
        assert update.status == RelayStatus.OFF
        assert update.update_indicator == UpdateIndicator.RELAY_LEGACY

    def test_parse_relay_update_unknown_status(self):
        raw = {
            "cmd_name": "relay_status_ind",
            "act_id": 1,
            "name": "Test",
            "status": 99,
        }
        update = parse_update(raw)
        assert isinstance(update, RelayUpdate)
        assert update.status == RelayStatus.UNKNOWN

    def test_parse_thermo_zone_update(self):
        raw = {
            "cmd_name": "thermo_zone_info_ind",
            "act_id": 76,
            "name": "Bagno",
            "floor_ind": 37,
            "room_ind": 45,
            "temp_dec": 212,
            "status": 0,
            "mode": 2,
            "set_point": 349,
            "season": "winter",
            "antifreeze": 30,
            "t1": 190,
            "t2": 200,
            "t3": 210,
            "thermo_algo": {"type": "D", "diff_t_dec": 2, "pi_set_in_use": 1},
            "reason": 1,
        }
        update = parse_update(raw)
        assert isinstance(update, ThermoZoneUpdate)
        assert update.act_id == 76
        assert update.name == "Bagno"
        assert update.temperature == 21.2
        assert update.status == ThermoZoneStatus.OFF
        assert update.mode == ThermoZoneMode.AUTO
        assert update.set_point == 34.9
        assert update.season == ThermoZoneSeason.WINTER
        assert update.device_type == DeviceType.THERMOSTAT
        assert update.device_id == 76
        assert update.update_indicator == UpdateIndicator.THERMOSTAT
        assert update.t1 == 19.0
        assert update.t2 == 20.0
        assert update.t3 == 21.0

    def test_parse_thermo_zone_update_fan_speed(self):
        raw = {
            "cmd_name": "thermo_zone_info_ind",
            "act_id": 10,
            "name": "Office",
            "fan_speed": 3,
            "dehumidifier": {"enabled": 1, "setpoint": 60},
        }
        update = parse_update(raw)
        assert isinstance(update, ThermoZoneUpdate)
        assert update.fan_speed == ThermoZoneFanSpeed.FAST
        assert update.dehumidifier_enabled is True
        assert update.dehumidifier_setpoint == 60.0

    def test_parse_thermo_zone_update_missing_optional_fields(self):
        raw = {
            "cmd_name": "thermo_zone_info_ind",
            "act_id": 10,
            "name": "Minimal",
        }
        update = parse_update(raw)
        assert isinstance(update, ThermoZoneUpdate)
        assert update.fan_speed == ThermoZoneFanSpeed.UNKNOWN
        assert update.dehumidifier_enabled is False
        assert update.dehumidifier_setpoint is None
        assert update.t1 is None
        assert update.t2 is None
        assert update.t3 is None

    def test_parse_thermo_zone_update_dehumidifier_setpoint_sentinel(self):
        raw = {
            "cmd_name": "thermo_zone_info_ind",
            "act_id": 10,
            "name": "Office",
            "dehumidifier": {"enabled": 1, "setpoint": ANALOG_INVALID_RAW},
        }
        update = parse_update(raw)
        assert update.dehumidifier_setpoint is None

    def test_parse_scenario_update(self):
        raw = {
            "cmd_name": "scenario_status_ind",
            "id": 8,
            "name": "Tapparelle notte chiudi",
            "scenario_status": 1,
        }
        update = parse_update(raw)
        assert isinstance(update, ScenarioUpdate)
        assert update.id == 8
        assert update.name == "Tapparelle notte chiudi"
        assert update.scenario_status == ScenarioStatus.TRIGGERED
        assert update.device_type == DeviceType.SCENARIO
        assert update.device_id == 8
        assert update.update_indicator == UpdateIndicator.SCENARIO_STATUS

    def test_parse_scenario_update_missing_status(self):
        raw = {
            "cmd_name": "scenario_status_ind",
            "id": 1,
            "name": "Test",
        }
        update = parse_update(raw)
        assert isinstance(update, ScenarioUpdate)
        assert update.scenario_status == ScenarioStatus.UNKNOWN

    def test_parse_digitalin_update(self):
        raw = {
            "name": "Pulsante faretti sala pranzo anticamera",
            "act_id": 84,
            "type": 1,
            "addr": 96,
            "ack": 0,
            "status": 0,
            "radio_node_id": "00000000",
            "rf_radio_link_quality": 0,
            "utc_time": 1772894788,
            "cmd_name": "digitalin_status_ind",
        }
        update = parse_update(raw)
        assert isinstance(update, DigitalInputUpdate)
        assert update.act_id == 84
        assert update.name == "Pulsante faretti sala pranzo anticamera"
        assert update.status == 0
        assert update.addr == 96
        assert update.utc_time == 1772894788
        assert update.device_type == DeviceType.DIGITAL_INPUT
        assert update.device_id == 84
        assert update.update_indicator == UpdateIndicator.DIGITAL_INPUT

    def test_parse_plant_update(self):
        raw = {"cmd_name": "plant_update_ind"}
        update = parse_update(raw)
        assert isinstance(update, PlantUpdate)
        assert update.is_plant_update is True
        assert update.device_type is None
        assert update.update_indicator == UpdateIndicator.PLANT

    def test_parse_unknown_update(self):
        raw = {"cmd_name": "some_future_ind", "data": 42}
        update = parse_update(raw)
        assert isinstance(update, DeviceUpdate)
        assert not isinstance(update, LightUpdate)
        assert update.cmd_name == "some_future_ind"
        assert update.device_type is None
        assert update.update_indicator is None
        assert update.raw_data == raw

    def test_device_update_device_id_act_id(self):
        raw = {"cmd_name": "x", "act_id": 10}
        assert DeviceUpdate(raw_data=raw).device_id == 10

    def test_device_update_device_id_open_act_id(self):
        raw = {"cmd_name": "x", "open_act_id": 20}
        assert DeviceUpdate(raw_data=raw).device_id == 20

    def test_device_update_device_id_id(self):
        raw = {"cmd_name": "x", "id": 30}
        assert DeviceUpdate(raw_data=raw).device_id == 30

    def test_device_update_device_id_none(self):
        raw = {"cmd_name": "x"}
        assert DeviceUpdate(raw_data=raw).device_id is None

    def test_parse_legacy_cmd_names(self):
        assert isinstance(
            parse_update({"cmd_name": "light_update_ind", "act_id": 1, "status": 0}),
            LightUpdate,
        )
        assert isinstance(
            parse_update(
                {
                    "cmd_name": "opening_update_ind",
                    "open_act_id": 1,
                    "close_act_id": 2,
                    "status": 0,
                }
            ),
            OpeningUpdate,
        )
        assert isinstance(
            parse_update(
                {"cmd_name": "thermo_update_ind", "act_id": 1, "temp_dec": 200}
            ),
            ThermoZoneUpdate,
        )
        assert isinstance(
            parse_update({"cmd_name": "relay_update_ind", "act_id": 1, "status": 0}),
            RelayUpdate,
        )
        assert isinstance(
            parse_update(
                {"cmd_name": "digitalin_update_ind", "act_id": 1, "status": 0}
            ),
            DigitalInputUpdate,
        )
        assert isinstance(
            parse_update(
                {"cmd_name": "scenario_user_ind", "id": 1, "scenario_status": 0}
            ),
            ScenarioUpdate,
        )


class TestUpdateListEnhanced:
    def _make_mixed_updates(self):
        return [
            {
                "cmd_name": "thermo_zone_info_ind",
                "act_id": 76,
                "name": "Bagno",
                "floor_ind": 37,
                "room_ind": 45,
                "temp_dec": 212,
                "status": 0,
                "mode": 2,
                "set_point": 349,
                "season": "winter",
            },
            {
                "cmd_name": "light_switch_ind",
                "act_id": 32,
                "name": "Lampada studio",
                "floor_ind": 37,
                "room_ind": 42,
                "status": 0,
                "type": "DIMMER",
                "perc": 94,
            },
            {
                "cmd_name": "scenario_status_ind",
                "id": 5,
                "name": "Tapparelle apri",
                "scenario_status": 1,
            },
            {
                "cmd_name": "digitalin_status_ind",
                "act_id": 84,
                "name": "Pulsante",
                "type": 1,
                "addr": 96,
                "ack": 0,
                "status": 0,
                "radio_node_id": "00000000",
                "rf_radio_link_quality": 0,
                "utc_time": 1772894788,
            },
            {
                "cmd_name": "opening_move_ind",
                "open_act_id": 62,
                "close_act_id": 63,
                "name": "Tapparella",
                "floor_ind": 37,
                "room_ind": 54,
                "status": 2,
            },
        ]

    def test_get_by_device_type(self):
        updates = UpdateList(self._make_mixed_updates())
        thermo = updates.get_by_device_type(DeviceType.THERMOSTAT)
        assert len(thermo) == 1
        assert thermo[0]["act_id"] == 76

    def test_get_by_device_type_empty(self):
        updates = UpdateList(self._make_mixed_updates())
        relays = updates.get_by_device_type(DeviceType.GENERIC_RELAY)
        assert relays == []

    def test_get_typed_updates(self):
        updates = UpdateList(self._make_mixed_updates())
        typed = updates.get_typed_updates()
        assert len(typed) == 5
        assert isinstance(typed[0], ThermoZoneUpdate)
        assert isinstance(typed[1], LightUpdate)
        assert isinstance(typed[2], ScenarioUpdate)
        assert isinstance(typed[3], DigitalInputUpdate)
        assert isinstance(typed[4], OpeningUpdate)

    def test_get_typed_by_device_type(self):
        updates = UpdateList(self._make_mixed_updates())
        lights = updates.get_typed_by_device_type(DeviceType.LIGHT)
        assert len(lights) == 1
        assert isinstance(lights[0], LightUpdate)
        assert lights[0].act_id == 32

    def test_has_plant_update_false(self):
        updates = UpdateList(self._make_mixed_updates())
        assert updates.has_plant_update is False

    def test_has_plant_update_true(self):
        data = self._make_mixed_updates()
        data.append({"cmd_name": "plant_update_ind"})
        updates = UpdateList(data)
        assert updates.has_plant_update is True

    def test_backward_compat_iteration(self):
        raw_data = self._make_mixed_updates()
        updates = UpdateList(raw_data)
        for item in updates:
            assert isinstance(item, dict)
        assert list(updates) == raw_data

    def test_empty_update_list_methods(self):
        updates = UpdateList([])
        assert updates.get_by_device_type(DeviceType.LIGHT) == []
        assert updates.get_typed_updates() == []
        assert updates.get_typed_by_device_type(DeviceType.LIGHT) == []
        assert updates.has_plant_update is False


class TestUpdateClassesRealWorld:
    """Tests using anonymized payloads derived from real API traffic patterns."""

    @pytest.mark.parametrize(
        "raw, exp_status, exp_type, exp_perc, exp_floor, exp_room",
        [
            pytest.param(
                {
                    "cmd_name": "light_switch_ind",
                    "act_id": 201,
                    "name": "My ceiling spots",
                    "floor_ind": 5,
                    "room_ind": 11,
                    "status": 0,
                    "type": "STEP_STEP",
                },
                LightStatus.OFF,
                LightType.STEP_STEP,
                100,
                5,
                11,
                id="step_step_off_no_perc",
            ),
            pytest.param(
                {
                    "cmd_name": "light_switch_ind",
                    "act_id": 202,
                    "name": "My dimmable lamp",
                    "floor_ind": 3,
                    "room_ind": 7,
                    "status": 1,
                    "type": "DIMMER",
                    "perc": 14,
                },
                LightStatus.ON,
                LightType.DIMMER,
                14,
                3,
                7,
                id="dimmer_on_low_brightness",
            ),
            pytest.param(
                {
                    "cmd_name": "light_switch_ind",
                    "act_id": 203,
                    "name": "My desk lamp",
                    "floor_ind": 8,
                    "room_ind": 12,
                    "status": 1,
                    "type": "DIMMER",
                    "perc": 94,
                },
                LightStatus.ON,
                LightType.DIMMER,
                94,
                8,
                12,
                id="dimmer_on_high_brightness",
            ),
            pytest.param(
                {
                    "cmd_name": "light_switch_ind",
                    "act_id": 204,
                    "name": "My living room light",
                    "floor_ind": 3,
                    "room_ind": 7,
                    "status": 0,
                    "type": "DIMMER",
                    "perc": 54,
                },
                LightStatus.OFF,
                LightType.DIMMER,
                54,
                3,
                7,
                id="dimmer_off_retains_perc",
            ),
        ],
    )
    def test_light_update_real_world(
        self, raw, exp_status, exp_type, exp_perc, exp_floor, exp_room
    ):
        update = parse_update(raw)
        assert isinstance(update, LightUpdate)
        assert update.act_id == raw["act_id"]
        assert update.name == raw["name"]
        assert update.floor_ind == exp_floor
        assert update.room_ind == exp_room
        assert update.status == exp_status
        assert update.light_type == exp_type
        assert update.perc == exp_perc
        assert update.rgb is None
        assert update.device_type == DeviceType.LIGHT
        assert update.device_id == raw["act_id"]
        assert update.cmd_name == "light_switch_ind"
        assert update.update_indicator == UpdateIndicator.LIGHT

    @pytest.mark.parametrize(
        "raw, exp_status",
        [
            pytest.param(
                {
                    "cmd_name": "opening_move_ind",
                    "open_act_id": 301,
                    "close_act_id": 302,
                    "name": "My office shutter",
                    "floor_ind": 8,
                    "room_ind": 12,
                    "status": 2,
                },
                OpeningStatus.CLOSING,
                id="closing",
            ),
            pytest.param(
                {
                    "cmd_name": "opening_move_ind",
                    "open_act_id": 303,
                    "close_act_id": 304,
                    "name": "My kitchen window shutter",
                    "floor_ind": 5,
                    "room_ind": 9,
                    "status": 0,
                },
                OpeningStatus.STOPPED,
                id="stopped",
            ),
            pytest.param(
                {
                    "cmd_name": "opening_move_ind",
                    "open_act_id": 303,
                    "close_act_id": 304,
                    "name": "My kitchen window shutter",
                    "floor_ind": 5,
                    "room_ind": 9,
                    "status": 1,
                },
                OpeningStatus.OPENING,
                id="opening_same_device",
            ),
            pytest.param(
                {
                    "cmd_name": "opening_move_ind",
                    "open_act_id": 305,
                    "close_act_id": 306,
                    "name": "My living room shutter",
                    "floor_ind": 5,
                    "room_ind": 7,
                    "status": 1,
                },
                OpeningStatus.OPENING,
                id="opening_different_device",
            ),
        ],
    )
    def test_opening_update_real_world(self, raw, exp_status):
        update = parse_update(raw)
        assert isinstance(update, OpeningUpdate)
        assert update.open_act_id == raw["open_act_id"]
        assert update.close_act_id == raw["close_act_id"]
        assert update.name == raw["name"]
        assert update.floor_ind == raw["floor_ind"]
        assert update.room_ind == raw["room_ind"]
        assert update.status == exp_status
        assert update.device_type == DeviceType.OPENING
        assert update.device_id == raw["open_act_id"]
        assert update.cmd_name == "opening_move_ind"
        assert update.update_indicator == UpdateIndicator.OPENING

    @pytest.mark.parametrize(
        "raw, exp_temp, exp_set_point",
        [
            pytest.param(
                {
                    "cmd_name": "thermo_zone_info_ind",
                    "act_id": 401,
                    "name": "My zone A",
                    "floor_ind": 8,
                    "room_ind": 14,
                    "temp_dec": 212,
                    "status": 0,
                    "mode": 2,
                    "set_point": 349,
                    "season": "winter",
                    "antifreeze": 30,
                    "t1": 190,
                    "t2": 200,
                    "t3": 210,
                    "thermo_algo": {"type": "D", "diff_t_dec": 2, "pi_set_in_use": 1},
                    "reason": 1,
                },
                21.2,
                34.9,
                id="zone_a",
            ),
            pytest.param(
                {
                    "cmd_name": "thermo_zone_info_ind",
                    "act_id": 402,
                    "name": "My zone B",
                    "floor_ind": 5,
                    "room_ind": 11,
                    "temp_dec": 219,
                    "status": 0,
                    "mode": 2,
                    "set_point": 310,
                    "season": "winter",
                    "antifreeze": 30,
                    "t1": 185,
                    "t2": 195,
                    "t3": 205,
                    "thermo_algo": {"type": "D", "diff_t_dec": 2, "pi_set_in_use": 1},
                    "reason": 1,
                },
                21.9,
                31.0,
                id="zone_b",
            ),
            pytest.param(
                {
                    "cmd_name": "thermo_zone_info_ind",
                    "act_id": 403,
                    "name": "My zone C",
                    "floor_ind": 8,
                    "room_ind": 16,
                    "temp_dec": 210,
                    "status": 0,
                    "mode": 2,
                    "set_point": 341,
                    "season": "winter",
                    "antifreeze": 30,
                    "t1": 185,
                    "t2": 198,
                    "t3": 210,
                    "thermo_algo": {"type": "D", "diff_t_dec": 2, "pi_set_in_use": 1},
                    "reason": 1,
                },
                21.0,
                34.1,
                id="zone_c",
            ),
            pytest.param(
                {
                    "cmd_name": "thermo_zone_info_ind",
                    "act_id": 404,
                    "name": "My zone D",
                    "floor_ind": 8,
                    "room_ind": 12,
                    "temp_dec": 219,
                    "status": 0,
                    "mode": 2,
                    "set_point": 206,
                    "season": "winter",
                    "antifreeze": 30,
                    "t1": 175,
                    "t2": 200,
                    "t3": 210,
                    "thermo_algo": {"type": "D", "diff_t_dec": 2, "pi_set_in_use": 1},
                    "reason": 1,
                },
                21.9,
                20.6,
                id="zone_d",
            ),
        ],
    )
    def test_thermo_zone_update_real_world(self, raw, exp_temp, exp_set_point):
        update = parse_update(raw)
        assert isinstance(update, ThermoZoneUpdate)
        assert update.act_id == raw["act_id"]
        assert update.name == raw["name"]
        assert update.floor_ind == raw["floor_ind"]
        assert update.room_ind == raw["room_ind"]
        assert update.temperature == pytest.approx(exp_temp)
        assert update.set_point == pytest.approx(exp_set_point)
        assert update.status == ThermoZoneStatus.OFF
        assert update.mode == ThermoZoneMode.AUTO
        assert update.season == ThermoZoneSeason.WINTER
        assert update.device_type == DeviceType.THERMOSTAT
        assert update.device_id == raw["act_id"]
        assert update.cmd_name == "thermo_zone_info_ind"
        assert update.update_indicator == UpdateIndicator.THERMOSTAT

    @pytest.mark.parametrize(
        "raw, exp_scenario_status, exp_indicator",
        [
            pytest.param(
                {
                    "cmd_name": "scenario_status_ind",
                    "id": 501,
                    "name": "My scenario 1",
                    "scenario_status": 1,
                },
                ScenarioStatus.TRIGGERED,
                UpdateIndicator.SCENARIO_STATUS,
                id="status_ind_triggered",
            ),
            pytest.param(
                {
                    "cmd_name": "scenario_status_ind",
                    "id": 501,
                    "name": "My scenario 1",
                    "scenario_status": 2,
                },
                ScenarioStatus.ACTIVE,
                UpdateIndicator.SCENARIO_STATUS,
                id="status_ind_active",
            ),
            pytest.param(
                {
                    "cmd_name": "scenario_status_ind",
                    "id": 502,
                    "name": "My scenario 2",
                    "scenario_status": 0,
                },
                ScenarioStatus.OFF,
                UpdateIndicator.SCENARIO_STATUS,
                id="status_ind_off",
            ),
            pytest.param(
                {
                    "cmd_name": "scenario_activation_ind",
                    "id": 501,
                    "name": "My scenario 1",
                    "status": 0,
                },
                ScenarioStatus.UNKNOWN,
                UpdateIndicator.SCENARIO_ACTIVATION,
                id="activation_ind_no_scenario_status_key",
            ),
        ],
    )
    def test_scenario_update_real_world(self, raw, exp_scenario_status, exp_indicator):
        update = parse_update(raw)
        assert isinstance(update, ScenarioUpdate)
        assert update.id == raw["id"]
        assert update.name == raw["name"]
        assert update.scenario_status == exp_scenario_status
        assert update.device_type == DeviceType.SCENARIO
        assert update.device_id == raw["id"]
        assert update.update_indicator == exp_indicator

    @pytest.mark.parametrize(
        "raw",
        [
            pytest.param(
                {
                    "name": "My button A",
                    "act_id": 601,
                    "type": 1,
                    "addr": 30,
                    "ack": 0,
                    "status": 0,
                    "radio_node_id": "00000000",
                    "rf_radio_link_quality": 0,
                    "utc_time": 1700000001,
                    "cmd_name": "digitalin_status_ind",
                },
                id="button_pressed",
            ),
            pytest.param(
                {
                    "name": "My button A",
                    "act_id": 601,
                    "type": 1,
                    "addr": 30,
                    "ack": 0,
                    "status": 1,
                    "radio_node_id": "00000000",
                    "rf_radio_link_quality": 0,
                    "utc_time": 1700000002,
                    "cmd_name": "digitalin_status_ind",
                },
                id="button_released",
            ),
            pytest.param(
                {
                    "name": "My button B",
                    "act_id": 602,
                    "type": 1,
                    "addr": 45,
                    "ack": 0,
                    "status": 0,
                    "radio_node_id": "00000000",
                    "rf_radio_link_quality": 0,
                    "utc_time": 1700000010,
                    "cmd_name": "digitalin_status_ind",
                },
                id="different_button_pressed",
            ),
        ],
    )
    def test_digital_input_update_real_world(self, raw):
        update = parse_update(raw)
        assert isinstance(update, DigitalInputUpdate)
        assert update.act_id == raw["act_id"]
        assert update.name == raw["name"]
        assert update.status == raw["status"]
        assert update.addr == raw["addr"]
        assert update.utc_time == raw["utc_time"]
        assert update.device_type == DeviceType.DIGITAL_INPUT
        assert update.device_id == raw["act_id"]
        assert update.cmd_name == "digitalin_status_ind"
        assert update.update_indicator == UpdateIndicator.DIGITAL_INPUT


class TestLight:
    def test_initialization(self, light_data_on_off, auth_instance):
        light = Light(light_data_on_off, auth_instance)
        assert light.raw_data == light_data_on_off
        assert light.auth == auth_instance

        # Test post_init validation
        with pytest.raises(ValueError):
            Opening({"name": "Test"}, auth_instance)  # Missing act_id

    def test_properties(self, light_data_dimmable, auth_instance):
        light = Light(light_data_dimmable, auth_instance)
        assert light.act_id == light_data_dimmable["act_id"]
        assert light.floor_ind == light_data_dimmable["floor_ind"]
        assert light.name == light_data_dimmable["name"]
        assert light.room_ind == light_data_dimmable["room_ind"]
        assert light.status == LightStatus(light_data_dimmable["status"])
        assert light.type == LightType(light_data_dimmable["type"])
        assert light.perc == light_data_dimmable["perc"]

    def test_missing_floor_and_room_ind(self, auth_instance):
        light_data = {
            "act_id": 1,
            "name": "Orphan Light",
            "status": 0,
            "type": "STEP_STEP",
        }
        light = Light(light_data, auth_instance)
        assert light.floor_ind is None
        assert light.room_ind is None

    def test_unknown_type(self, auth_instance):
        unknown_light_data = {
            "act_id": 1,
            "floor_ind": 2,
            "name": "Unknown Light Type",
            "room_ind": 3,
            "status": 1,
            "type": "UNKNOWN_TYPE_FROM_API",
        }

        light = Light(unknown_light_data, auth_instance)

        assert light.raw_data == unknown_light_data
        assert light.name == "Unknown Light Type"
        assert light.type == LightType.UNKNOWN
        assert light.status == LightStatus.ON
        assert light.act_id == 1
        assert light.perc == 100  # Default value for non-dimmable lights

    @pytest.mark.asyncio
    @patch.object(
        Auth,
        "async_get_valid_client_id",
        new_callable=AsyncMock,
        return_value="my_session_id",
    )
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_status(
        self,
        mock_send_command,
        mock_get_client_id,  # pylint: disable=unused-argument
        light_data_dimmable,
        light_data_on_off,
        auth_instance,
    ):
        light = Light(light_data_on_off, auth_instance)
        light_dimm = Light(light_data_dimmable, auth_instance)

        # Test non-dimmable light
        await light.async_set_status(LightStatus.ON)
        mock_send_command.assert_called_once()
        assert light.status == LightStatus.ON
        assert light.perc == 100

        # Test dimmable light
        await light_dimm.async_set_status(LightStatus.OFF, 50)
        assert mock_send_command.call_count == 2
        assert light_dimm.status == LightStatus.OFF
        assert light_dimm.perc == 50

    @pytest.mark.asyncio
    @patch.object(Auth, "async_get_valid_client_id", return_value=1)
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_status_invalid_brightness(
        self,
        mock_send_command,
        mock_get_client_id,  # pylint: disable=unused-argument
        light_data_dimmable,
        light_data_on_off,
        auth_instance,
    ):
        light = Light(light_data_on_off, auth_instance)
        light_dimm = Light(light_data_dimmable, auth_instance)

        # Test non-dimmable light
        await light.async_set_status(LightStatus.ON, 50)
        mock_send_command.assert_called_once()
        assert light.perc == 100  # brightness is ignored for non-dimmable lights

        # Test dimmable light
        await light_dimm.async_set_status(LightStatus.OFF, 150)
        assert mock_send_command.call_count == 2
        assert light_dimm.perc == 100  # brightness is capped at 100

        await light_dimm.async_set_status(LightStatus.OFF, -50)
        assert mock_send_command.call_count == 3
        assert light_dimm.perc == 0  # brightness is capped at 0

    def test_edge_case_missing_optional_field(self, auth_instance):
        light_data = {
            "act_id": 1,
            "name": "Test Light",
            "status": 1,
            # Missing optional fields like floor_ind, room_ind, perc, etc.
        }

        light = Light(light_data, auth_instance)

        assert light.name == "Test Light"
        assert light.act_id == 1
        assert light.status == LightStatus.ON

    def test_status_auto(self, auth_instance):
        light_data = {
            "act_id": 1,
            "name": "Auto Light",
            "status": 4,
            "type": "STEP_STEP",
        }

        light = Light(light_data, auth_instance)

        assert light.status == LightStatus.AUTO

    def test_rgb_type(self, light_data_rgb, auth_instance):
        light = Light(light_data_rgb, auth_instance)

        assert light.type == LightType.RGB
        assert light.perc == 75
        assert light.rgb == [255, 128, 0]

    def test_rgb_property_non_rgb_light(self, light_data_on_off, auth_instance):
        light = Light(light_data_on_off, auth_instance)

        assert light.rgb is None

    @pytest.mark.asyncio
    @patch.object(
        Auth,
        "async_get_valid_client_id",
        new_callable=AsyncMock,
        return_value="my_session_id",
    )
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_status_rgb(
        self,
        mock_send_command,
        mock_get_client_id,
        light_data_rgb,
        auth_instance,
    ):
        light = Light(light_data_rgb, auth_instance)

        await light.async_set_status(LightStatus.ON, brightness=80, rgb=[0, 255, 0])

        mock_send_command.assert_called_once()
        payload = mock_send_command.call_args[0][0]
        assert payload["wanted_status"] == LightStatus.ON.value
        assert payload["perc"] == 80
        assert payload["rgb"] == [0, 255, 0]
        assert light.rgb == [0, 255, 0]
        assert light.perc == 80

    @pytest.mark.asyncio
    @patch.object(
        Auth,
        "async_get_valid_client_id",
        new_callable=AsyncMock,
        return_value="my_session_id",
    )
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_status_rgb_ignored_for_non_rgb(
        self,
        mock_send_command,
        mock_get_client_id,
        light_data_dimmable,
        auth_instance,
    ):
        light = Light(light_data_dimmable, auth_instance)

        await light.async_set_status(LightStatus.ON, brightness=50, rgb=[0, 255, 0])

        payload = mock_send_command.call_args[0][0]
        assert "rgb" not in payload
        assert payload["perc"] == 50
        assert light.rgb is None

    @pytest.mark.asyncio
    @patch.object(
        Auth,
        "async_get_valid_client_id",
        new_callable=AsyncMock,
        return_value="my_session_id",
    )
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_status_rgb_brightness_supported(
        self,
        mock_send_command,
        mock_get_client_id,
        light_data_rgb,
        auth_instance,
    ):
        light = Light(light_data_rgb, auth_instance)

        await light.async_set_status(LightStatus.ON, brightness=60)

        payload = mock_send_command.call_args[0][0]
        assert payload["perc"] == 60
        assert "rgb" not in payload

    @pytest.mark.asyncio
    @patch.object(
        Auth,
        "async_get_valid_client_id",
        new_callable=AsyncMock,
        return_value="my_session_id",
    )
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_status_rgb_clamps_values(
        self,
        mock_send_command,
        mock_get_client_id,
        light_data_rgb,
        auth_instance,
    ):
        light = Light(light_data_rgb, auth_instance)

        await light.async_set_status(LightStatus.ON, rgb=[300, -10, 128])

        payload = mock_send_command.call_args[0][0]
        assert payload["rgb"] == [255, 0, 128]
        assert light.rgb == [255, 0, 128]

    @pytest.mark.asyncio
    @patch.object(
        Auth,
        "async_get_valid_client_id",
        new_callable=AsyncMock,
        return_value="my_session_id",
    )
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_status_auto(
        self,
        mock_send_command,
        mock_get_client_id,
        light_data_on_off,
        auth_instance,
    ):
        light = Light(light_data_on_off, auth_instance)

        await light.async_set_status(LightStatus.AUTO)

        payload = mock_send_command.call_args[0][0]
        assert payload["wanted_status"] == 4
        assert light.status == LightStatus.AUTO

    def test_status_unknown_value(self, auth_instance):
        light_data = {
            "act_id": 1,
            "name": "Test Light",
            "status": 999,  # Unknown status value
            "type": "STEP_STEP",
        }

        light = Light(light_data, auth_instance)

        assert light.status == LightStatus.UNKNOWN

    def test_invalid_act_id_type(self, auth_instance):
        light_data = {
            "act_id": "not_an_int",
            "name": "Test Light",
            "status": 1,
            "type": "STEP_STEP",
        }

        with pytest.raises(ValueError, match="Key 'act_id' expected int, got str"):
            Light(light_data, auth_instance)

    def test_auth_type_validation(self):
        light_data = {
            "act_id": 1,
            "name": "Test Light",
            "status": 1,
            "type": "STEP_STEP",
        }

        # Test with non-Auth object (string)
        with pytest.raises(
            ValueError, match="'auth' must be an instance of Auth, got str"
        ):
            Light(light_data, "not_an_auth_instance")

        # Test with non-Auth object (dict)
        with pytest.raises(
            ValueError, match="'auth' must be an instance of Auth, got dict"
        ):
            Light(light_data, {"fake": "auth"})

    @pytest.mark.asyncio
    @patch.object(Auth, "async_get_valid_client_id", return_value="test_client")
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_unknown_type_warning_in_async_set_status(
        self, mock_send_command, mock_get_client_id, auth_instance, caplog
    ):
        import logging

        light_data = {
            "act_id": 1,
            "name": "Unknown Type Light",
            "status": 1,
            "type": "UNKNOWN_TYPE_FROM_API",
        }

        light = Light(light_data, auth_instance)

        assert light.type == LightType.UNKNOWN

        with caplog.at_level(logging.WARNING):
            await light.async_set_status(LightStatus.ON)

        assert (
            "Attempting to set status for light "
            "'Unknown Type Light' (ID: 1) with UNKNOWN type" in caplog.text
        )
        assert "Command might fail or have unintended effects" in caplog.text

        mock_send_command.assert_called_once()


class TestOpening:
    def test_status_enum(self):
        assert OpeningStatus.STOPPED.value == 0
        assert OpeningStatus.OPENING.value == 1
        assert OpeningStatus.CLOSING.value == 2
        assert OpeningStatus.SLAT_OPEN.value == 3
        assert OpeningStatus.SLAT_CLOSE.value == 4

    def test_type_enum(self):
        assert OpeningType.SHUTTER.value == 0
        assert OpeningType.AWNING.value == 1
        assert OpeningType.VENETIAN_BLIND.value == 2
        assert OpeningType.GATE.value == 3
        assert OpeningType.UNKNOWN.value == -1

    def test_unknown_type(self, auth_instance):
        unknown_opening_data = {
            "open_act_id": 10,
            "close_act_id": 11,
            "floor_ind": 1,
            "name": "Unknown Opening Type",
            "room_ind": 2,
            "status": 0,
            "type": 999,
            "partial": [],
        }

        opening = Opening(unknown_opening_data, auth_instance)

        assert opening.raw_data == unknown_opening_data
        assert opening.name == "Unknown Opening Type"
        assert opening.type == OpeningType.UNKNOWN
        assert opening.open_act_id == 10
        assert opening.close_act_id == 11

    def test_unknown_status(self, auth_instance):
        unknown_status_data = {
            "open_act_id": 10,
            "close_act_id": 11,
            "floor_ind": 1,
            "name": "Unknown Status Opening",
            "room_ind": 2,
            "status": 999,
            "type": 0,
            "partial": [],
        }

        opening = Opening(unknown_status_data, auth_instance)

        assert opening.raw_data == unknown_status_data
        assert opening.name == "Unknown Status Opening"
        assert opening.status == OpeningStatus.UNKNOWN
        assert opening.type == OpeningType.SHUTTER
        assert opening.open_act_id == 10
        assert opening.close_act_id == 11

    def test_initialization(self, opening_data_shutter_stopped, auth_instance):
        opening = Opening(opening_data_shutter_stopped, auth_instance)
        assert opening.raw_data == opening_data_shutter_stopped
        assert opening.auth == auth_instance

        # Test post_init validation
        with pytest.raises(ValueError):
            Opening({"open_act_id": 1}, auth_instance)  # Missing close_act_id
        with pytest.raises(ValueError):
            Opening({"close_act_id": 2}, auth_instance)  # Missing open_act_id

    def test_properties(self, opening_data_awning_opening, auth_instance):
        opening = Opening(opening_data_awning_opening, auth_instance)
        assert opening.open_act_id == opening_data_awning_opening["open_act_id"]
        assert opening.close_act_id == opening_data_awning_opening["close_act_id"]
        assert opening.name == opening_data_awning_opening["name"]
        assert opening.status == OpeningStatus.OPENING
        assert opening.type == OpeningType.AWNING
        assert opening.floor_ind == opening_data_awning_opening["floor_ind"]
        assert opening.room_ind == opening_data_awning_opening["room_ind"]
        assert len(opening.partial_positions) == 0

    @pytest.mark.asyncio
    @patch.object(
        Auth,
        "async_get_valid_client_id",
        new_callable=AsyncMock,
        return_value="mock_client_id",
    )
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_status(
        self,
        mock_send_command,
        mock_get_client_id,  # pylint: disable=unused-argument
        opening_data_shutter_stopped,
        auth_instance,
    ):
        opening = Opening(opening_data_shutter_stopped, auth_instance)

        # Test setting status to OPENING
        await opening.async_set_status(OpeningStatus.OPENING)

        expected_payload_opening = {
            "act_id": opening.open_act_id,
            "cmd_name": "opening_move_req",
            "wanted_status": OpeningStatus.OPENING.value,
        }
        mock_send_command.assert_called_with(expected_payload_opening)
        assert opening.status == OpeningStatus.OPENING

        # Test setting status to CLOSING
        await opening.async_set_status(OpeningStatus.CLOSING)

        expected_payload_closing = {
            "act_id": opening.close_act_id,
            "cmd_name": "opening_move_req",
            "wanted_status": OpeningStatus.CLOSING.value,
        }
        mock_send_command.assert_called_with(expected_payload_closing)
        assert opening.status == OpeningStatus.CLOSING
        assert mock_send_command.call_count == 2

        # Test setting status to STOPPED
        await opening.async_set_status(OpeningStatus.STOPPED)

        expected_payload_stopped = {
            "act_id": opening.open_act_id,
            "cmd_name": "opening_move_req",
            "wanted_status": OpeningStatus.STOPPED.value,
        }
        mock_send_command.assert_called_with(expected_payload_stopped)
        assert opening.status == OpeningStatus.STOPPED
        assert mock_send_command.call_count == 3

    @pytest.mark.asyncio
    @patch.object(
        Auth,
        "async_get_valid_client_id",
        new_callable=AsyncMock,
        return_value="mock_client_id",
    )
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_status_slat_open(
        self,
        mock_send_command,
        mock_get_client_id,
        opening_data_shutter_stopped,
        auth_instance,
    ):
        opening = Opening(opening_data_shutter_stopped, auth_instance)

        await opening.async_set_status(OpeningStatus.SLAT_OPEN)

        expected_payload = {
            "act_id": opening.open_act_id,
            "cmd_name": "opening_move_req",
            "wanted_status": OpeningStatus.SLAT_OPEN.value,
        }
        mock_send_command.assert_called_with(expected_payload)
        assert opening.status == OpeningStatus.SLAT_OPEN

    @pytest.mark.asyncio
    @patch.object(
        Auth,
        "async_get_valid_client_id",
        new_callable=AsyncMock,
        return_value="mock_client_id",
    )
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_status_slat_close(
        self,
        mock_send_command,
        mock_get_client_id,
        opening_data_shutter_stopped,
        auth_instance,
    ):
        opening = Opening(opening_data_shutter_stopped, auth_instance)

        await opening.async_set_status(OpeningStatus.SLAT_CLOSE)

        expected_payload = {
            "act_id": opening.close_act_id,
            "cmd_name": "opening_move_req",
            "wanted_status": OpeningStatus.SLAT_CLOSE.value,
        }
        mock_send_command.assert_called_with(expected_payload)
        assert opening.status == OpeningStatus.SLAT_CLOSE

    def test_status_slat_open_from_raw_data(self, auth_instance):
        data = {
            "open_act_id": 10,
            "close_act_id": 11,
            "name": "Slat Opening",
            "status": 3,
            "type": 0,
            "partial": [],
        }

        opening = Opening(data, auth_instance)

        assert opening.status == OpeningStatus.SLAT_OPEN

    def test_status_slat_close_from_raw_data(self, auth_instance):
        data = {
            "open_act_id": 10,
            "close_act_id": 11,
            "name": "Slat Opening",
            "status": 4,
            "type": 0,
            "partial": [],
        }

        opening = Opening(data, auth_instance)

        assert opening.status == OpeningStatus.SLAT_CLOSE

    def test_auth_type_validation(self):
        opening_data = {
            "open_act_id": 10,
            "close_act_id": 11,
            "name": "Test Opening",
            "status": 0,
            "type": 0,
        }

        # Test with non-Auth object (string)
        with pytest.raises(
            ValueError, match="'auth' must be an instance of Auth, got str"
        ):
            Opening(opening_data, "not_an_auth_instance")

        # Test with non-Auth object (dict)
        with pytest.raises(
            ValueError, match="'auth' must be an instance of Auth, got dict"
        ):
            Opening(opening_data, {"fake": "auth"})


class TestRelay:
    def test_initialization(self, relay_data_on, auth_instance):
        relay = Relay(relay_data_on, auth_instance)
        assert relay.raw_data == relay_data_on
        assert relay.auth == auth_instance

        # Test post_init validation - missing act_id
        with pytest.raises(ValueError, match="Data is missing required keys: act_id"):
            Relay({"name": "Test"}, auth_instance)

        # Test post_init validation - missing name
        with pytest.raises(ValueError, match="Data is missing required keys: name"):
            Relay({"act_id": 1}, auth_instance)

    def test_properties(self, relay_data_on, auth_instance):
        relay = Relay(relay_data_on, auth_instance)
        assert relay.act_id == relay_data_on["act_id"]
        assert relay.floor_ind == relay_data_on["floor_ind"]
        assert relay.name == relay_data_on["name"]
        assert relay.room_ind == relay_data_on["room_ind"]
        assert relay.status == RelayStatus(relay_data_on["status"])

    def test_properties_off(self, relay_data_off, auth_instance):
        relay = Relay(relay_data_off, auth_instance)
        assert relay.act_id == 32
        assert relay.status == RelayStatus.OFF

    def test_unknown_status(self, auth_instance):
        unknown_relay_data = {
            "act_id": 1,
            "name": "Unknown Relay",
            "status": 99,
            "floor_ind": 2,
            "room_ind": 3,
        }

        relay = Relay(unknown_relay_data, auth_instance)

        assert relay.raw_data == unknown_relay_data
        assert relay.name == "Unknown Relay"
        assert relay.status == RelayStatus.UNKNOWN
        assert relay.act_id == 1

    @pytest.mark.asyncio
    @patch.object(
        Auth,
        "async_get_valid_client_id",
        new_callable=AsyncMock,
        return_value="my_session_id",
    )
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_status(
        self,
        mock_send_command,
        mock_get_client_id,  # pylint: disable=unused-argument
        relay_data_off,
        auth_instance,
    ):
        relay = Relay(relay_data_off, auth_instance)

        # Turn ON
        await relay.async_set_status(RelayStatus.ON)
        mock_send_command.assert_called_once()
        payload = mock_send_command.call_args[0][0]
        assert payload["act_id"] == relay_data_off["act_id"]
        assert payload["cmd_name"] == "relay_activation_req"
        assert payload["wanted_status"] == RelayStatus.ON.value
        assert relay.status == RelayStatus.ON

        # Turn OFF
        await relay.async_set_status(RelayStatus.OFF)
        assert mock_send_command.call_count == 2
        payload = mock_send_command.call_args[0][0]
        assert payload["wanted_status"] == RelayStatus.OFF.value
        assert relay.status == RelayStatus.OFF

    @pytest.mark.asyncio
    async def test_async_set_status_unknown_raises(self, relay_data_on, auth_instance):
        relay = Relay(relay_data_on, auth_instance)

        with pytest.raises(ValueError, match="Cannot set relay status to UNKNOWN"):
            await relay.async_set_status(RelayStatus.UNKNOWN)

    def test_edge_case_missing_optional_field(self, auth_instance):
        relay_data = {
            "act_id": 1,
            "name": "Test Relay",
            "status": 1,
            # Missing optional fields like floor_ind, room_ind
        }

        relay = Relay(relay_data, auth_instance)

        assert relay.name == "Test Relay"
        assert relay.act_id == 1
        assert relay.status == RelayStatus.ON

    def test_auth_type_validation(self):
        relay_data = {
            "act_id": 1,
            "name": "Test Relay",
            "status": 0,
        }

        # Test with non-Auth object (string)
        with pytest.raises(
            ValueError, match="'auth' must be an instance of Auth, got str"
        ):
            Relay(relay_data, "not_an_auth_instance")

        # Test with non-Auth object (dict)
        with pytest.raises(
            ValueError, match="'auth' must be an instance of Auth, got dict"
        ):
            Relay(relay_data, {"fake": "auth"})


class TestRelayTimed:
    @pytest.mark.asyncio
    @patch.object(
        Auth,
        "async_get_valid_client_id",
        new_callable=AsyncMock,
        return_value="my_session_id",
    )
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_status_timed(
        self,
        mock_send_command,
        mock_get_client_id,  # pylint: disable=unused-argument
        relay_data_off,
        auth_instance,
    ):
        relay = Relay(relay_data_off, auth_instance)

        await relay.async_set_status_timed(30)

        mock_send_command.assert_called_once()
        payload = mock_send_command.call_args[0][0]
        assert payload["act_id"] == relay_data_off["act_id"]
        assert payload["cmd_name"] == "relay_timed_req"
        assert payload["interval"] == 30

    @pytest.mark.asyncio
    @pytest.mark.parametrize("interval", [0, -1, -30])
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_status_timed_invalid_interval_raises(
        self,
        mock_send_command,
        interval,
        relay_data_on,
        auth_instance,
    ):
        relay = Relay(relay_data_on, auth_instance)

        with pytest.raises(ValueError, match="interval must be greater than 0"):
            await relay.async_set_status_timed(interval)

        mock_send_command.assert_not_called()

    @pytest.mark.asyncio
    @patch.object(
        Auth,
        "async_get_valid_client_id",
        new_callable=AsyncMock,
        return_value="my_session_id",
    )
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_status_timed_server_error_propagates(
        self,
        mock_send_command,
        mock_get_client_id,  # pylint: disable=unused-argument
        relay_data_off,
        auth_instance,
    ):
        mock_send_command.side_effect = CameDomoticServerError("boom")
        relay = Relay(relay_data_off, auth_instance)

        with pytest.raises(CameDomoticServerError, match="boom"):
            await relay.async_set_status_timed(30)


class TestFloor:
    def test_initialization(self):
        floor_data = {"floor_ind": 1, "name": "Ground Floor"}

        floor = Floor(floor_data)

        assert floor.raw_data == floor_data
        assert floor.id == 1
        assert floor.name == "Ground Floor"

    def test_initialization_missing_id(self):
        floor_data = {"name": "Ground Floor"}

        with pytest.raises(
            ValueError, match="Data is missing required keys: floor_ind"
        ):
            Floor(floor_data)

    def test_initialization_missing_name(self):
        floor_data = {"floor_ind": 1}

        with pytest.raises(ValueError, match="Data is missing required keys: name"):
            Floor(floor_data)

    def test_initialization_missing_multiple_keys(self):
        floor_data = {}

        with pytest.raises(
            ValueError, match="Data is missing required keys: floor_ind, name"
        ):
            Floor(floor_data)

    def test_initialization_non_dict_data(self):
        with pytest.raises(ValueError, match="Provided data must be a dictionary"):
            Floor("not a dict")

    def test_properties_with_string_id(self):
        floor_data = {"floor_ind": "2", "name": "First Floor"}

        floor = Floor(floor_data)

        assert floor.id == "2"  # Returns as-is from raw_data
        assert floor.name == "First Floor"


class TestRoom:
    def test_initialization(self):
        room_data = {"room_ind": 5, "name": "Living Room", "floor_ind": 1}

        room = Room(room_data)

        assert room.raw_data == room_data
        assert room.id == 5
        assert room.name == "Living Room"
        assert room.floor_id == 1

    def test_initialization_missing_id(self):
        room_data = {"name": "Living Room", "floor_ind": 1}

        with pytest.raises(ValueError, match="Data is missing required keys: room_ind"):
            Room(room_data)

    def test_initialization_missing_name(self):
        room_data = {"room_ind": 5, "floor_ind": 1}

        with pytest.raises(ValueError, match="Data is missing required keys: name"):
            Room(room_data)

    def test_initialization_missing_floor_id(self):
        room_data = {"room_ind": 5, "name": "Living Room"}

        with pytest.raises(
            ValueError, match="Data is missing required keys: floor_ind"
        ):
            Room(room_data)

    def test_initialization_missing_multiple_keys(self):
        room_data = {"name": "Living Room"}

        with pytest.raises(
            ValueError,
            match="Data is missing required keys: room_ind, floor_ind",
        ):
            Room(room_data)

    def test_initialization_missing_all_keys(self):
        room_data = {}

        with pytest.raises(
            ValueError,
            match="Data is missing required keys: room_ind, name, floor_ind",
        ):
            Room(room_data)

    def test_initialization_non_dict_data(self):
        with pytest.raises(ValueError, match="Provided data must be a dictionary"):
            Room("not a dict")

    def test_properties_with_string_ids(self):
        room_data = {"room_ind": "10", "name": "Kitchen", "floor_ind": "2"}

        room = Room(room_data)

        assert room.id == "10"  # Returns as-is from raw_data
        assert room.name == "Kitchen"
        assert room.floor_id == "2"  # Returns as-is from raw_data


class TestScenario:
    def test_initialization(self, scenario_data_off, auth_instance):
        scenario = Scenario(scenario_data_off, auth_instance)
        assert scenario.raw_data == scenario_data_off
        assert scenario.auth == auth_instance

        # Test post_init validation - missing id
        with pytest.raises(ValueError):
            Scenario({"name": "Test"}, auth_instance)
        # Test post_init validation - missing name
        with pytest.raises(ValueError):
            Scenario({"id": 1}, auth_instance)

    def test_properties(self, scenario_data_on, auth_instance):
        scenario = Scenario(scenario_data_on, auth_instance)
        assert scenario.id == scenario_data_on["id"]
        assert scenario.name == scenario_data_on["name"]
        assert scenario.icon_id == scenario_data_on["icon_id"]
        assert scenario.scenario_status == ScenarioStatus(
            scenario_data_on["scenario_status"]
        )
        assert scenario.status == scenario_data_on["status"]
        assert scenario.user_defined == scenario_data_on["user-defined"]

    @pytest.mark.asyncio
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_activate(
        self,
        mock_send_command,
        scenario_data_off,
        auth_instance,
    ):
        scenario = Scenario(scenario_data_off, auth_instance)

        await scenario.async_activate()

        expected_payload = {
            "cmd_name": "scenario_activation_req",
            "id": scenario.id,
        }
        mock_send_command.assert_called_once_with(expected_payload)

    @pytest.mark.asyncio
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_rename(
        self,
        mock_send_command,
        scenario_data_on,
        auth_instance,
    ):
        scenario = Scenario(scenario_data_on, auth_instance)

        await scenario.async_rename("New name")

        expected_payload = {
            "cmd_name": "scenario_rename_req",
            "id": scenario.id,
            "name": "New name",
        }
        mock_send_command.assert_called_once_with(expected_payload)
        assert scenario.name == "New name"

    @pytest.mark.asyncio
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_rename_empty_name(
        self,
        mock_send_command,
        scenario_data_on,
        auth_instance,
    ):
        scenario = Scenario(scenario_data_on, auth_instance)

        with pytest.raises(ValueError, match="name must be a non-empty string"):
            await scenario.async_rename("   ")
        mock_send_command.assert_not_called()
        assert scenario.name == scenario_data_on["name"]

    @pytest.mark.asyncio
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_rename_non_string_name(
        self,
        mock_send_command,
        scenario_data_on,
        auth_instance,
    ):
        scenario = Scenario(scenario_data_on, auth_instance)

        with pytest.raises(ValueError, match="name must be a non-empty string"):
            await scenario.async_rename(42)
        mock_send_command.assert_not_called()

    @pytest.mark.asyncio
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_rename_system_scenario_warns(
        self,
        mock_send_command,
        scenario_data_off,
        auth_instance,
        caplog,
    ):
        # scenario_data_off is a system-defined scenario (user-defined == 0)
        scenario = Scenario(scenario_data_off, auth_instance)

        with caplog.at_level(logging.WARNING):
            await scenario.async_rename("New name")

        # The command is sent anyway, but a warning is logged
        assert "not user-defined" in caplog.text
        mock_send_command.assert_called_once()

    @pytest.mark.asyncio
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_rename_server_error_propagates(
        self,
        mock_send_command,
        scenario_data_on,
        auth_instance,
    ):
        mock_send_command.side_effect = CameDomoticServerError("server down")
        scenario = Scenario(scenario_data_on, auth_instance)

        with pytest.raises(CameDomoticServerError):
            await scenario.async_rename("New name")
        # The local name is not updated on failure
        assert scenario.name == scenario_data_on["name"]

    @pytest.mark.asyncio
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_delete(
        self,
        mock_send_command,
        scenario_data_on,
        auth_instance,
    ):
        scenario = Scenario(scenario_data_on, auth_instance)

        await scenario.async_delete()

        expected_payload = {
            "cmd_name": "scenario_delete_req",
            "id": scenario.id,
        }
        mock_send_command.assert_called_once_with(expected_payload)

    @pytest.mark.asyncio
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_delete_system_scenario_warns(
        self,
        mock_send_command,
        scenario_data_off,
        auth_instance,
        caplog,
    ):
        # scenario_data_off is a system-defined scenario (user-defined == 0)
        scenario = Scenario(scenario_data_off, auth_instance)

        with caplog.at_level(logging.WARNING):
            await scenario.async_delete()

        # The command is sent anyway, but a warning is logged
        assert "not user-defined" in caplog.text
        mock_send_command.assert_called_once()

    @pytest.mark.asyncio
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_delete_auth_error_propagates(
        self,
        mock_send_command,
        scenario_data_on,
        auth_instance,
    ):
        mock_send_command.side_effect = CameDomoticAuthError("bad auth")
        scenario = Scenario(scenario_data_on, auth_instance)

        with pytest.raises(CameDomoticAuthError):
            await scenario.async_delete()

    def test_active_status(self, auth_instance):
        active_status_data = {
            "id": 5,
            "name": "Tapparelle apri",
            "scenario_status": 2,
            "status": 0,
            "user-defined": 0,
        }

        scenario = Scenario(active_status_data, auth_instance)

        assert scenario.scenario_status == ScenarioStatus.ACTIVE

    def test_triggered_status(self, auth_instance):
        triggered_status_data = {
            "id": 3,
            "name": "Luci notte spente",
            "scenario_status": 1,
            "status": 0,
            "user-defined": 0,
        }

        scenario = Scenario(triggered_status_data, auth_instance)

        assert scenario.scenario_status == ScenarioStatus.TRIGGERED

    def test_unknown_status(self, auth_instance):
        unknown_status_data = {
            "id": 5,
            "name": "Unknown Status Scenario",
            "scenario_status": 999,
            "status": 0,
            "user-defined": 0,
        }

        scenario = Scenario(unknown_status_data, auth_instance)

        assert scenario.raw_data == unknown_status_data
        assert scenario.name == "Unknown Status Scenario"
        assert scenario.scenario_status == ScenarioStatus.UNKNOWN

    def test_auth_type_validation(self):
        scenario_data = {
            "id": 1,
            "name": "Test Scenario",
            "scenario_status": 0,
            "status": 0,
            "user-defined": 0,
        }

        # Test with non-Auth object (string)
        with pytest.raises(
            ValueError, match="'auth' must be an instance of Auth, got str"
        ):
            Scenario(scenario_data, "not_an_auth_instance")

        # Test with non-Auth object (dict)
        with pytest.raises(
            ValueError, match="'auth' must be an instance of Auth, got dict"
        ):
            Scenario(scenario_data, {"fake": "auth"})

    def test_edge_case_missing_optional_field(self, auth_instance):
        scenario_data = {
            "id": 1,
            "name": "Minimal Scenario",
        }

        scenario = Scenario(scenario_data, auth_instance)

        assert scenario.name == "Minimal Scenario"
        assert scenario.id == 1
        assert scenario.icon_id == 0
        assert scenario.scenario_status == ScenarioStatus.UNKNOWN
        assert scenario.status == 0
        assert scenario.user_defined == 0


class TestThermoZone:
    def test_initialization(self, thermo_zone_data_winter_auto, auth_instance):
        zone = ThermoZone(thermo_zone_data_winter_auto, auth_instance)
        assert zone.raw_data == thermo_zone_data_winter_auto
        assert zone.auth == auth_instance

    def test_properties_winter_auto(self, thermo_zone_data_winter_auto, auth_instance):
        zone = ThermoZone(thermo_zone_data_winter_auto, auth_instance)
        assert zone.act_id == 1
        assert zone.name == "Living Room"
        assert zone.floor_ind == 37
        assert zone.room_ind == 57
        assert zone.status == ThermoZoneStatus.OFF
        assert zone.temperature == 20.0
        assert zone.mode == ThermoZoneMode.AUTO
        assert zone.set_point == 34.8
        assert zone.season == ThermoZoneSeason.WINTER
        assert zone.leaf is True

    def test_properties_summer_manual(
        self, thermo_zone_data_summer_manual, auth_instance
    ):
        zone = ThermoZone(thermo_zone_data_summer_manual, auth_instance)
        assert zone.act_id == 52
        assert zone.name == "Bedroom"
        assert zone.status == ThermoZoneStatus.ON
        assert zone.temperature == 26.5
        assert zone.mode == ThermoZoneMode.MANUAL
        assert zone.set_point == 25.0
        assert zone.season == ThermoZoneSeason.SUMMER
        assert zone.antifreeze == 6.0

    def test_missing_floor_and_room_ind(self, auth_instance):
        zone_data = {
            "act_id": 1,
            "name": "Test Zone",
        }
        zone = ThermoZone(zone_data, auth_instance)
        assert zone.floor_ind is None
        assert zone.room_ind is None

    def test_temperature_from_temp_dec(self, auth_instance):
        zone_data = {
            "act_id": 10,
            "name": "Indication Zone",
            "temp_dec": 185,
        }
        zone = ThermoZone(zone_data, auth_instance)
        assert zone.temperature == 18.5

    def test_unknown_mode(self, auth_instance):
        zone_data = {
            "act_id": 1,
            "name": "Test Zone",
            "mode": 99,
        }
        zone = ThermoZone(zone_data, auth_instance)
        assert zone.mode == ThermoZoneMode.UNKNOWN

    def test_unknown_status(self, auth_instance):
        zone_data = {
            "act_id": 1,
            "name": "Test Zone",
            "status": 99,
        }
        zone = ThermoZone(zone_data, auth_instance)
        assert zone.status == ThermoZoneStatus.OFF

    def test_unknown_season(self, auth_instance):
        zone_data = {
            "act_id": 1,
            "name": "Test Zone",
            "season": "foo",
        }
        zone = ThermoZone(zone_data, auth_instance)
        assert zone.season == ThermoZoneSeason.UNKNOWN

    def test_missing_act_id(self, auth_instance):
        zone_data = {"name": "Test Zone"}
        with pytest.raises(ValueError, match="Data is missing required keys: act_id"):
            ThermoZone(zone_data, auth_instance)

    def test_missing_name(self, auth_instance):
        zone_data = {"act_id": 1}
        with pytest.raises(ValueError, match="Data is missing required keys: name"):
            ThermoZone(zone_data, auth_instance)

    def test_auth_type_validation(self):
        zone_data = {"act_id": 1, "name": "Test Zone"}
        with pytest.raises(
            ValueError, match="'auth' must be an instance of Auth, got dict"
        ):
            ThermoZone(zone_data, {"fake": "auth"})

    def test_optional_fields_missing(self, auth_instance):
        zone_data = {"act_id": 1, "name": "Minimal Zone"}
        zone = ThermoZone(zone_data, auth_instance)
        assert zone.act_id == 1
        assert zone.name == "Minimal Zone"
        assert zone.temperature is None
        assert zone.set_point is None
        assert zone.mode == ThermoZoneMode.UNKNOWN
        assert zone.season == ThermoZoneSeason.UNKNOWN
        assert zone.antifreeze is None
        assert zone.leaf is True

    def test_antifreeze_none(self, thermo_zone_data_winter_auto, auth_instance):
        zone = ThermoZone(thermo_zone_data_winter_auto, auth_instance)
        assert zone.antifreeze is None

    def test_status_on(self, thermo_zone_data_summer_manual, auth_instance):
        zone = ThermoZone(thermo_zone_data_summer_manual, auth_instance)
        assert zone.status == ThermoZoneStatus.ON

    def test_plant_off_season(self, auth_instance):
        zone_data = {
            "act_id": 1,
            "name": "Test Zone",
            "season": "plant_off",
        }
        zone = ThermoZone(zone_data, auth_instance)
        assert zone.season == ThermoZoneSeason.PLANT_OFF

    def test_fan_speed(self, thermo_zone_data_with_fan_dehumidifier, auth_instance):
        zone = ThermoZone(thermo_zone_data_with_fan_dehumidifier, auth_instance)
        assert zone.fan_speed == ThermoZoneFanSpeed.MEDIUM

    def test_fan_speed_missing(self, auth_instance):
        zone_data = {"act_id": 1, "name": "Minimal Zone"}
        zone = ThermoZone(zone_data, auth_instance)
        assert zone.fan_speed == ThermoZoneFanSpeed.UNKNOWN

    def test_fan_speed_unknown_value(self, auth_instance):
        zone_data = {"act_id": 1, "name": "Test Zone", "fan_speed": 99}
        zone = ThermoZone(zone_data, auth_instance)
        assert zone.fan_speed == ThermoZoneFanSpeed.UNKNOWN

    def test_dehumidifier_enabled(
        self, thermo_zone_data_with_fan_dehumidifier, auth_instance
    ):
        zone = ThermoZone(thermo_zone_data_with_fan_dehumidifier, auth_instance)
        assert zone.dehumidifier_enabled is True

    def test_dehumidifier_enabled_missing(self, auth_instance):
        zone_data = {"act_id": 1, "name": "Minimal Zone"}
        zone = ThermoZone(zone_data, auth_instance)
        assert zone.dehumidifier_enabled is False

    def test_dehumidifier_setpoint(
        self, thermo_zone_data_with_fan_dehumidifier, auth_instance
    ):
        zone = ThermoZone(thermo_zone_data_with_fan_dehumidifier, auth_instance)
        assert zone.dehumidifier_setpoint == 55.0

    def test_dehumidifier_setpoint_missing(self, auth_instance):
        zone_data = {"act_id": 1, "name": "Minimal Zone"}
        zone = ThermoZone(zone_data, auth_instance)
        assert zone.dehumidifier_setpoint is None

    def test_dehumidifier_setpoint_sentinel(self, auth_instance):
        zone_data = {
            "act_id": 1,
            "name": "Zone",
            "dehumidifier": {"enabled": 1, "setpoint": ANALOG_INVALID_RAW},
        }
        zone = ThermoZone(zone_data, auth_instance)
        assert zone.dehumidifier_setpoint is None

    def test_t1_t2_t3(self, thermo_zone_data_with_fan_dehumidifier, auth_instance):
        zone = ThermoZone(thermo_zone_data_with_fan_dehumidifier, auth_instance)
        assert zone.t1 == 19.0
        assert zone.t2 == 20.0
        assert zone.t3 == 21.0

    def test_t1_t2_t3_missing(self, auth_instance):
        zone_data = {"act_id": 1, "name": "Minimal Zone"}
        zone = ThermoZone(zone_data, auth_instance)
        assert zone.t1 is None
        assert zone.t2 is None
        assert zone.t3 is None

    @pytest.mark.asyncio
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_config(
        self,
        mock_send_command,
        thermo_zone_data_winter_auto,
        auth_instance,
    ):
        zone = ThermoZone(thermo_zone_data_winter_auto, auth_instance)
        await zone.async_set_config(mode=ThermoZoneMode.MANUAL, set_point=22.5)
        mock_send_command.assert_called_once()
        call_payload = mock_send_command.call_args[0][0]
        assert call_payload["cmd_name"] == "thermo_zone_config_req"
        assert call_payload["act_id"] == 1
        assert call_payload["mode"] == 1
        assert call_payload["set_point"] == 225
        assert call_payload["extended_infos"] == 0
        assert zone.raw_data["mode"] == 1
        assert zone.raw_data["set_point"] == 225

    @pytest.mark.asyncio
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_config_with_fan_speed(
        self,
        mock_send_command,
        thermo_zone_data_winter_auto,
        auth_instance,
    ):
        zone = ThermoZone(thermo_zone_data_winter_auto, auth_instance)
        await zone.async_set_config(
            mode=ThermoZoneMode.AUTO,
            set_point=21.0,
            fan_speed=ThermoZoneFanSpeed.FAST,
        )
        call_payload = mock_send_command.call_args[0][0]
        assert call_payload["extended_infos"] == 1
        assert "season" not in call_payload
        assert call_payload["fan_speed"] == 3
        assert zone.raw_data["fan_speed"] == 3

    @pytest.mark.asyncio
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_config_without_extended(
        self,
        mock_send_command,
        thermo_zone_data_winter_auto,
        auth_instance,
    ):
        zone = ThermoZone(thermo_zone_data_winter_auto, auth_instance)
        await zone.async_set_config(mode=ThermoZoneMode.OFF, set_point=20.0)
        call_payload = mock_send_command.call_args[0][0]
        assert call_payload["extended_infos"] == 0
        assert "season" not in call_payload
        assert "fan_speed" not in call_payload

    async def test_async_set_config_unknown_mode_raises(
        self,
        thermo_zone_data_winter_auto,
        auth_instance,
    ):
        zone = ThermoZone(thermo_zone_data_winter_auto, auth_instance)
        with pytest.raises(ValueError, match="Cannot set mode to UNKNOWN"):
            await zone.async_set_config(mode=ThermoZoneMode.UNKNOWN, set_point=20.0)

    async def test_async_set_config_unknown_fan_speed_raises(
        self, thermo_zone_data_winter_auto, auth_instance
    ):
        zone = ThermoZone(thermo_zone_data_winter_auto, auth_instance)
        with pytest.raises(ValueError, match="Cannot set fan_speed to UNKNOWN"):
            await zone.async_set_config(
                mode=ThermoZoneMode.AUTO,
                set_point=20.0,
                fan_speed=ThermoZoneFanSpeed.UNKNOWN,
            )

    @pytest.mark.asyncio
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_temperature(
        self,
        mock_send_command,
        thermo_zone_data_winter_auto,
        auth_instance,
    ):
        zone = ThermoZone(thermo_zone_data_winter_auto, auth_instance)
        await zone.async_set_temperature(22.0)
        call_payload = mock_send_command.call_args[0][0]
        assert call_payload["set_point"] == 220
        assert call_payload["mode"] == 2  # preserves current AUTO mode

    @pytest.mark.asyncio
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_mode(
        self,
        mock_send_command,
        thermo_zone_data_winter_auto,
        auth_instance,
    ):
        zone = ThermoZone(thermo_zone_data_winter_auto, auth_instance)
        await zone.async_set_mode(ThermoZoneMode.MANUAL)
        call_payload = mock_send_command.call_args[0][0]
        assert call_payload["mode"] == 1
        assert call_payload["set_point"] == 348  # preserves current setpoint

    @pytest.mark.asyncio
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_fan_speed_method(
        self,
        mock_send_command,
        thermo_zone_data_winter_auto,
        auth_instance,
    ):
        zone = ThermoZone(thermo_zone_data_winter_auto, auth_instance)
        await zone.async_set_fan_speed(ThermoZoneFanSpeed.SLOW)
        call_payload = mock_send_command.call_args[0][0]
        assert call_payload["fan_speed"] == 1
        assert call_payload["extended_infos"] == 1
        assert call_payload["mode"] == 2  # preserves current AUTO mode
        assert call_payload["set_point"] == 348  # preserves current setpoint


# Raw field -> ThermoZone property decoding it (temperatures in tenths of a °C).
THERMO_ZONE_TEMPERATURE_FIELDS = [
    ("temp", "temperature"),
    ("temp_dec", "temperature"),
    ("set_point", "set_point"),
    ("antifreeze", "antifreeze"),
    ("t1", "t1"),
    ("t2", "t2"),
    ("t3", "t3"),
]

# Raw field -> ThermoZoneUpdate property decoding it.
THERMO_ZONE_UPDATE_TEMPERATURE_FIELDS = [
    ("temp_dec", "temperature"),
    ("set_point", "set_point"),
    ("t1", "t1"),
    ("t2", "t2"),
    ("t3", "t3"),
]


class TestThermoZoneInvalidTemperature:
    """Temperatures that are missing or reported as unreachable (0xEEEE)."""

    @pytest.mark.parametrize(("field", "prop"), THERMO_ZONE_TEMPERATURE_FIELDS)
    def test_sentinel_returns_none(self, field, prop, auth_instance):
        zone = ThermoZone(
            {"act_id": 1, "name": "Zone", field: ANALOG_INVALID_RAW},
            auth_instance,
        )
        assert getattr(zone, prop) is None

    @pytest.mark.parametrize(
        "prop", dict.fromkeys(prop for _, prop in THERMO_ZONE_TEMPERATURE_FIELDS)
    )
    def test_missing_field_returns_none(self, prop, auth_instance):
        zone = ThermoZone({"act_id": 1, "name": "Zone"}, auth_instance)
        assert getattr(zone, prop) is None

    @pytest.mark.parametrize(("field", "prop"), THERMO_ZONE_TEMPERATURE_FIELDS)
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [(215, 21.5), (0, 0.0)],
        ids=["positive", "zero"],
    )
    def test_valid_value_is_converted(self, field, prop, raw, expected, auth_instance):
        zone = ThermoZone({"act_id": 1, "name": "Zone", field: raw}, auth_instance)
        assert getattr(zone, prop) == expected

    def test_temp_sentinel_takes_precedence_over_temp_dec(self, auth_instance):
        zone = ThermoZone(
            {
                "act_id": 1,
                "name": "Zone",
                "temp": ANALOG_INVALID_RAW,
                "temp_dec": 215,
            },
            auth_instance,
        )
        assert zone.temperature is None

    def test_real_world_unreachable_zone(self, auth_instance):
        """Zone as reported during a mains power outage (came-domotic#173)."""
        zone = ThermoZone(
            {
                "act_id": 1,
                "name": "Bedroom",
                "temp": 61166,
                "set_point": 61166,
                "mode": 2,
                "season": "winter",
            },
            auth_instance,
        )
        assert zone.temperature is None
        assert zone.set_point is None


class TestThermoZoneSettersWithoutSetPoint:
    """Setters that forward the current set point when it is unavailable."""

    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_mode_sentinel_set_point_raises(
        self, mock_send_command, auth_instance
    ):
        zone = ThermoZone(
            {"act_id": 1, "name": "Zone", "mode": 2, "set_point": 0xEEEE},
            auth_instance,
        )
        with pytest.raises(ValueError, match="no valid current set point"):
            await zone.async_set_mode(ThermoZoneMode.MANUAL)
        mock_send_command.assert_not_called()

    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_mode_missing_set_point_raises(
        self, mock_send_command, auth_instance
    ):
        zone = ThermoZone({"act_id": 1, "name": "Zone", "mode": 2}, auth_instance)
        with pytest.raises(ValueError, match="no valid current set point"):
            await zone.async_set_mode(ThermoZoneMode.MANUAL)
        mock_send_command.assert_not_called()

    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_fan_speed_sentinel_set_point_raises(
        self, mock_send_command, auth_instance
    ):
        zone = ThermoZone(
            {"act_id": 1, "name": "Zone", "mode": 1, "set_point": 0xEEEE},
            auth_instance,
        )
        with pytest.raises(ValueError, match="no valid current set point"):
            await zone.async_set_fan_speed(ThermoZoneFanSpeed.SLOW)
        mock_send_command.assert_not_called()

    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_fan_speed_missing_set_point_raises(
        self, mock_send_command, auth_instance
    ):
        zone = ThermoZone({"act_id": 1, "name": "Zone", "mode": 1}, auth_instance)
        with pytest.raises(ValueError, match="no valid current set point"):
            await zone.async_set_fan_speed(ThermoZoneFanSpeed.SLOW)
        mock_send_command.assert_not_called()

    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_temperature_with_sentinel_set_point(
        self, mock_send_command, auth_instance
    ):
        zone = ThermoZone(
            {"act_id": 1, "name": "Zone", "mode": 1, "set_point": 0xEEEE},
            auth_instance,
        )
        await zone.async_set_temperature(21.5)
        call_payload = mock_send_command.call_args[0][0]
        assert call_payload["set_point"] == 215
        assert zone.set_point == 21.5

    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_set_config_with_sentinel_set_point(
        self, mock_send_command, auth_instance
    ):
        zone = ThermoZone(
            {"act_id": 1, "name": "Zone", "mode": 2, "set_point": 0xEEEE},
            auth_instance,
        )
        await zone.async_set_config(mode=ThermoZoneMode.MANUAL, set_point=20.0)
        call_payload = mock_send_command.call_args[0][0]
        assert call_payload["mode"] == 1
        assert call_payload["set_point"] == 200
        assert zone.set_point == 20.0


class TestThermoZoneProfile:
    def test_profile_data_raw(
        self, thermo_zone_data_winter_auto, thermo_profile_wire_data, auth_instance
    ):
        zone_data = {
            **thermo_zone_data_winter_auto,
            "profile_data": thermo_profile_wire_data,
        }
        zone = ThermoZone(zone_data, auth_instance)
        assert zone.profile_data == thermo_profile_wire_data

    def test_profile_data_returns_copy(
        self, thermo_zone_data_winter_auto, thermo_profile_wire_data, auth_instance
    ):
        zone_data = {
            **thermo_zone_data_winter_auto,
            "profile_data": thermo_profile_wire_data,
        }
        zone = ThermoZone(zone_data, auth_instance)
        rows = zone.profile_data
        rows[0] = "tampered"
        assert zone.raw_data["profile_data"][0] == thermo_profile_wire_data[0]

    def test_profile_data_missing(self, thermo_zone_data_winter_auto, auth_instance):
        zone = ThermoZone(thermo_zone_data_winter_auto, auth_instance)
        assert zone.profile_data == []

    def test_profile_typed_view(
        self, thermo_zone_data_winter_auto, thermo_profile_wire_data, auth_instance
    ):
        zone_data = {
            **thermo_zone_data_winter_auto,
            "profile_data": thermo_profile_wire_data,
        }
        zone = ThermoZone(zone_data, auth_instance)
        assert isinstance(zone.profile, ThermoProfile)
        assert zone.profile.to_wire() == thermo_profile_wire_data

    def test_profile_missing_raw_data(
        self, thermo_zone_data_winter_auto, auth_instance
    ):
        zone = ThermoZone(thermo_zone_data_winter_auto, auth_instance)
        with pytest.raises(ValueError, match="exactly 8 strings"):
            _ = zone.profile

    def test_profile_malformed_raw_data(
        self, thermo_zone_data_winter_auto, auth_instance
    ):
        zone_data = {**thermo_zone_data_winter_auto, "profile_data": ["9" * 96] * 8}
        zone = ThermoZone(zone_data, auth_instance)
        with pytest.raises(ValueError, match="only digits"):
            _ = zone.profile


class TestThermoZoneFanSpeed:
    def test_enum_values(self):
        assert ThermoZoneFanSpeed.OFF.value == 0
        assert ThermoZoneFanSpeed.SLOW.value == 1
        assert ThermoZoneFanSpeed.MEDIUM.value == 2
        assert ThermoZoneFanSpeed.FAST.value == 3
        assert ThermoZoneFanSpeed.AUTO.value == 4
        assert ThermoZoneFanSpeed.UNKNOWN.value == -1


class TestAnalogSensorType:
    def test_values(self):
        assert AnalogSensorType.TEMPERATURE.value == "temperature"
        assert AnalogSensorType.HUMIDITY.value == "humidity"
        assert AnalogSensorType.PRESSURE.value == "pressure"
        assert AnalogSensorType.UNKNOWN.value == "unknown"

    def test_from_value(self):
        assert AnalogSensorType("temperature") == AnalogSensorType.TEMPERATURE
        assert AnalogSensorType("humidity") == AnalogSensorType.HUMIDITY
        assert AnalogSensorType("pressure") == AnalogSensorType.PRESSURE
        assert AnalogSensorType("unknown") == AnalogSensorType.UNKNOWN

    def test_members(self):
        members = set(AnalogSensorType)
        assert members == {
            AnalogSensorType.TEMPERATURE,
            AnalogSensorType.HUMIDITY,
            AnalogSensorType.PRESSURE,
            AnalogSensorType.UNKNOWN,
        }

    def test_invalid_value(self):
        with pytest.raises(ValueError):
            AnalogSensorType("invalid")


class TestAnalogSensor:
    def test_initialization(self, analog_sensor_data_temperature):
        sensor = AnalogSensor(
            analog_sensor_data_temperature, AnalogSensorType.TEMPERATURE
        )
        assert sensor.raw_data == analog_sensor_data_temperature
        assert sensor.sensor_type == AnalogSensorType.TEMPERATURE

    def test_properties(self, analog_sensor_data_temperature):
        sensor = AnalogSensor(
            analog_sensor_data_temperature, AnalogSensorType.TEMPERATURE
        )
        assert sensor.act_id == 100
        assert sensor.name == "Outdoor Temperature"
        assert sensor.value == 21.5
        assert sensor.unit == "C"
        assert sensor.sensor_type == AnalogSensorType.TEMPERATURE

    def test_humidity_properties(self, analog_sensor_data_humidity):
        sensor = AnalogSensor(analog_sensor_data_humidity, AnalogSensorType.HUMIDITY)
        assert sensor.act_id == 101
        assert sensor.name == "Indoor Humidity"
        assert sensor.value == 55.0
        assert sensor.unit == "%"
        assert sensor.sensor_type == AnalogSensorType.HUMIDITY

    def test_missing_name(self):
        sensor_data = {"act_id": 100, "value": 215}
        with pytest.raises(ValueError, match="Data is missing required keys: name"):
            AnalogSensor(sensor_data, AnalogSensorType.TEMPERATURE)

    def test_missing_act_id(self):
        sensor_data = {"name": "Test Sensor", "value": 215}
        with pytest.raises(ValueError, match="Data is missing required keys: act_id"):
            AnalogSensor(sensor_data, AnalogSensorType.TEMPERATURE)

    def test_optional_fields_missing(self):
        sensor_data = {"name": "Minimal Sensor", "act_id": 200}
        sensor = AnalogSensor(sensor_data)
        assert sensor.name == "Minimal Sensor"
        assert sensor.act_id == 200
        assert sensor.value is None
        assert sensor.unit == ""
        assert sensor.sensor_type == AnalogSensorType.UNKNOWN

    def test_value_scaling_uses_sensor_type(self):
        """Temperature scaling is driven by sensor_type, not unit string."""
        data = {"name": "Test", "act_id": 1, "value": 215, "unit": "C"}
        sensor = AnalogSensor(data, AnalogSensorType.HUMIDITY)
        assert sensor.value == 215.0

    def test_pressure_sensor_type(self):
        sensor_data = {
            "name": "Barometric Pressure",
            "act_id": 102,
            "value": 1013,
            "unit": "hPa",
        }
        sensor = AnalogSensor(sensor_data, AnalogSensorType.PRESSURE)
        assert sensor.sensor_type == AnalogSensorType.PRESSURE
        assert sensor.value == 1013.0


class TestAnalogSensorInvalidValue:
    """Analog sensor readings that are missing or reported as unreachable."""

    def test_temperature_sentinel_returns_none(self):
        sensor = AnalogSensor(
            {"name": "T", "act_id": 1, "value": ANALOG_INVALID_RAW, "unit": "C"},
            AnalogSensorType.TEMPERATURE,
        )
        assert sensor.value is None

    @pytest.mark.parametrize("sensor_type", list(AnalogSensorType))
    def test_missing_value_returns_none(self, sensor_type):
        sensor = AnalogSensor({"name": "S", "act_id": 1}, sensor_type)
        assert sensor.value is None

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [(215, 21.5), (0, 0.0)],
        ids=["positive", "zero"],
    )
    def test_temperature_valid_value_is_converted(self, raw, expected):
        sensor = AnalogSensor(
            {"name": "T", "act_id": 1, "value": raw, "unit": "C"},
            AnalogSensorType.TEMPERATURE,
        )
        assert sensor.value == expected

    def test_celsius_unit_sentinel_returns_none_for_unknown_type(self):
        sensor = AnalogSensor(
            {"name": "T", "act_id": 1, "value": ANALOG_INVALID_RAW, "unit": "C"}
        )
        assert sensor.value is None

    @pytest.mark.parametrize(
        ("sensor_type", "unit"),
        [
            (AnalogSensorType.HUMIDITY, "%"),
            (AnalogSensorType.PRESSURE, "hPa"),
            (AnalogSensorType.UNKNOWN, ""),
        ],
        ids=["humidity", "pressure", "unknown"],
    )
    def test_non_temperature_sentinel_returns_none(self, sensor_type, unit):
        sensor = AnalogSensor(
            {"name": "S", "act_id": 1, "value": ANALOG_INVALID_RAW, "unit": unit},
            sensor_type,
        )
        assert sensor.value is None

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [(1013, 1013.0), (0, 0.0)],
        ids=["positive", "zero"],
    )
    def test_non_temperature_valid_value_is_not_scaled(self, raw, expected):
        sensor = AnalogSensor(
            {"name": "P", "act_id": 1, "value": raw, "unit": "hPa"},
            AnalogSensorType.PRESSURE,
        )
        assert sensor.value == expected


class TestAnalogIn:
    def test_init_temperature(self, analog_in_data_temperature):
        sensor = AnalogIn(analog_in_data_temperature)
        assert sensor.act_id == 90
        assert sensor.name == "Termometro esterno"
        assert sensor.value == 21.5
        assert sensor.unit == "C"

    def test_init_humidity(self, analog_in_data_humidity):
        sensor = AnalogIn(analog_in_data_humidity)
        assert sensor.act_id == 89
        assert sensor.name == "Igrometro"
        assert sensor.value == 47.0
        assert sensor.unit == "%"

    def test_init_pressure(self, analog_in_data_pressure):
        sensor = AnalogIn(analog_in_data_pressure)
        assert sensor.act_id == 91
        assert sensor.name == "Barometro"
        assert sensor.value == 1013.0
        assert sensor.unit == "hPa"

    def test_missing_name_raises(self):
        data = {"act_id": 90, "value": 215, "unit": "C"}
        with pytest.raises(ValueError, match="Data is missing required keys: name"):
            AnalogIn(data)

    def test_missing_act_id_raises(self):
        data = {"name": "Test Sensor", "value": 215, "unit": "C"}
        with pytest.raises(ValueError, match="Data is missing required keys: act_id"):
            AnalogIn(data)

    def test_optional_fields_defaults(self):
        data = {"name": "Minimal Sensor", "act_id": 200}
        sensor = AnalogIn(data)
        assert sensor.name == "Minimal Sensor"
        assert sensor.act_id == 200
        assert sensor.value is None
        assert sensor.unit == ""

    def test_temperature_scaling(self):
        data = {"name": "Temp", "act_id": 1, "value": 215, "unit": "C"}
        sensor = AnalogIn(data)
        assert sensor.value == 21.5

    def test_non_temperature_no_scaling(self):
        data = {"name": "Humidity", "act_id": 2, "value": 47, "unit": "%"}
        sensor = AnalogIn(data)
        assert sensor.value == 47.0


class TestAnalogInInvalidValue:
    """Analog input readings that are missing or reported as unreachable."""

    def test_temperature_sentinel_returns_none(self):
        sensor = AnalogIn(
            {"name": "T", "act_id": 1, "value": ANALOG_INVALID_RAW, "unit": "C"}
        )
        assert sensor.value is None

    @pytest.mark.parametrize("unit", ["C", "%", "hPa", ""])
    def test_missing_value_returns_none(self, unit):
        sensor = AnalogIn({"name": "S", "act_id": 1, "unit": unit})
        assert sensor.value is None

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [(215, 21.5), (0, 0.0)],
        ids=["positive", "zero"],
    )
    def test_temperature_valid_value_is_converted(self, raw, expected):
        sensor = AnalogIn({"name": "T", "act_id": 1, "value": raw, "unit": "C"})
        assert sensor.value == expected

    @pytest.mark.parametrize("unit", ["%", "hPa", ""])
    def test_non_temperature_sentinel_returns_none(self, unit):
        sensor = AnalogIn(
            {"name": "S", "act_id": 1, "value": ANALOG_INVALID_RAW, "unit": unit}
        )
        assert sensor.value is None

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [(55, 55.0), (0, 0.0)],
        ids=["positive", "zero"],
    )
    def test_non_temperature_valid_value_is_not_scaled(self, raw, expected):
        sensor = AnalogIn({"name": "H", "act_id": 1, "value": raw, "unit": "%"})
        assert sensor.value == expected


class TestThermoZoneUpdate:
    def test_unknown_status(self):
        raw = {"cmd_name": "thermo_zone_info_ind", "act_id": 1, "status": 99}
        update = parse_update(raw)
        assert update.status == ThermoZoneStatus.OFF

    def test_unknown_mode(self):
        raw = {"cmd_name": "thermo_zone_info_ind", "act_id": 1, "mode": 99}
        update = parse_update(raw)
        assert update.mode == ThermoZoneMode.UNKNOWN

    def test_unknown_season(self):
        raw = {"cmd_name": "thermo_zone_info_ind", "act_id": 1, "season": "foo"}
        update = parse_update(raw)
        assert update.season == ThermoZoneSeason.UNKNOWN

    def test_unknown_fan_speed(self):
        raw = {"cmd_name": "thermo_zone_info_ind", "act_id": 1, "fan_speed": 99}
        update = parse_update(raw)
        assert update.fan_speed == ThermoZoneFanSpeed.UNKNOWN


class TestThermoZoneUpdateInvalidTemperature:
    """Thermo updates whose temperatures are missing or unreachable (0xEEEE)."""

    @pytest.mark.parametrize(("field", "prop"), THERMO_ZONE_UPDATE_TEMPERATURE_FIELDS)
    def test_sentinel_returns_none(self, field, prop):
        update = parse_update(
            {"cmd_name": "thermo_zone_info_ind", "act_id": 1, field: 0xEEEE}
        )
        assert isinstance(update, ThermoZoneUpdate)
        assert getattr(update, prop) is None

    @pytest.mark.parametrize(
        "prop", [prop for _, prop in THERMO_ZONE_UPDATE_TEMPERATURE_FIELDS]
    )
    def test_missing_field_returns_none(self, prop):
        update = parse_update({"cmd_name": "thermo_zone_info_ind", "act_id": 1})
        assert isinstance(update, ThermoZoneUpdate)
        assert getattr(update, prop) is None

    @pytest.mark.parametrize(("field", "prop"), THERMO_ZONE_UPDATE_TEMPERATURE_FIELDS)
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [(215, 21.5), (0, 0.0)],
        ids=["positive", "zero"],
    )
    def test_valid_value_is_converted(self, field, prop, raw, expected):
        update = parse_update(
            {"cmd_name": "thermo_zone_info_ind", "act_id": 1, field: raw}
        )
        assert getattr(update, prop) == expected

    def test_real_world_unreachable_zone_update(self):
        """Update as pushed during a mains power outage (came-domotic#173)."""
        update = parse_update(
            {
                "cmd_name": "thermo_zone_info_ind",
                "act_id": 1,
                "temp_dec": 61166,
                "set_point": 61166,
                "mode": 2,
                "season": "winter",
            }
        )
        assert update.temperature is None
        assert update.set_point is None


class TestAnalogInUpdate:
    def test_parse_analogin_status_ind(self):
        raw = {
            "cmd_name": "analogin_status_ind",
            "act_id": 90,
            "name": "Termometro esterno",
            "value": 215,
            "unit": "C",
        }
        update = parse_update(raw)
        assert isinstance(update, AnalogInUpdate)
        assert update.act_id == 90
        assert update.value == 21.5
        assert update.unit == "C"

    def test_parse_analogin_update_ind(self):
        raw = {
            "cmd_name": "analogin_update_ind",
            "act_id": 89,
            "name": "Igrometro",
            "value": 55,
            "unit": "%",
        }
        update = parse_update(raw)
        assert isinstance(update, AnalogInUpdate)
        assert update.act_id == 89
        assert update.value == 55.0
        assert update.unit == "%"

    def test_device_id(self):
        raw = {
            "cmd_name": "analogin_status_ind",
            "act_id": 90,
            "value": 215,
            "unit": "C",
        }
        update = parse_update(raw)
        assert update.device_id == 90

    def test_value_temperature_scaling(self):
        raw = {
            "cmd_name": "analogin_status_ind",
            "act_id": 1,
            "value": 215,
            "unit": "C",
        }
        update = parse_update(raw)
        assert update.value == 21.5

    def test_value_no_scaling(self):
        raw = {"cmd_name": "analogin_status_ind", "act_id": 1, "value": 47, "unit": "%"}
        update = parse_update(raw)
        assert update.value == 47.0


class TestAnalogInUpdateInvalidValue:
    """Analog input updates whose reading is missing or unreachable."""

    def test_temperature_sentinel_returns_none(self):
        update = parse_update(
            {
                "cmd_name": "analogin_status_ind",
                "act_id": 1,
                "value": ANALOG_INVALID_RAW,
                "unit": "C",
            }
        )
        assert update.value is None

    @pytest.mark.parametrize("unit", ["C", "%"])
    def test_missing_value_returns_none(self, unit):
        update = parse_update(
            {"cmd_name": "analogin_status_ind", "act_id": 1, "unit": unit}
        )
        assert update.value is None

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [(215, 21.5), (0, 0.0)],
        ids=["positive", "zero"],
    )
    def test_temperature_valid_value_is_converted(self, raw, expected):
        update = parse_update(
            {"cmd_name": "analogin_status_ind", "act_id": 1, "value": raw, "unit": "C"}
        )
        assert update.value == expected

    @pytest.mark.parametrize("unit", ["%", "hPa", ""])
    def test_non_temperature_sentinel_returns_none(self, unit):
        update = parse_update(
            {
                "cmd_name": "analogin_status_ind",
                "act_id": 1,
                "value": ANALOG_INVALID_RAW,
                "unit": unit,
            }
        )
        assert update.value is None

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [(55, 55.0), (0, 0.0)],
        ids=["positive", "zero"],
    )
    def test_non_temperature_valid_value_is_not_scaled(self, raw, expected):
        update = parse_update(
            {"cmd_name": "analogin_status_ind", "act_id": 1, "value": raw, "unit": "%"}
        )
        assert update.value == expected


class TestDigitalInput:
    def test_init_with_status(self, auth_instance, digital_input_data_with_status):
        di = DigitalInput(digital_input_data_with_status, auth_instance)
        assert di.act_id == 1
        assert di.name == "digitalin_BuTbB"
        assert di.status == DigitalInputStatus.IDLE
        assert di.type == DigitalInputType.STATUS
        assert di.addr == 201
        assert di.utc_time == 1708366780

    def test_init_without_status(
        self, auth_instance, digital_input_data_without_status
    ):
        di = DigitalInput(digital_input_data_without_status, auth_instance)
        assert di.act_id == 0
        assert di.name == "digitalin_PvGCT"
        assert di.status == DigitalInputStatus.UNKNOWN
        assert di.addr == 200
        assert di.utc_time == 0

    def test_status_active(self, auth_instance, digital_input_data_with_status):
        digital_input_data_with_status["status"] = 0
        di = DigitalInput(digital_input_data_with_status, auth_instance)
        assert di.status == DigitalInputStatus.ACTIVE

    def test_unknown_status_value(self, auth_instance, digital_input_data_with_status):
        digital_input_data_with_status["status"] = 99
        di = DigitalInput(digital_input_data_with_status, auth_instance)
        assert di.status == DigitalInputStatus.UNKNOWN

    def test_unknown_type_value(self, auth_instance, digital_input_data_with_status):
        digital_input_data_with_status["type"] = 99
        di = DigitalInput(digital_input_data_with_status, auth_instance)
        assert di.type == DigitalInputType.UNKNOWN

    def test_missing_name_raises(self, auth_instance):
        data = {"act_id": 0, "type": 1}
        with pytest.raises(ValueError, match="Data is missing required keys: name"):
            DigitalInput(data, auth_instance)

    def test_missing_act_id_raises(self, auth_instance):
        data = {"name": "test", "type": 1}
        with pytest.raises(ValueError, match="Data is missing required keys: act_id"):
            DigitalInput(data, auth_instance)

    def test_invalid_auth_raises(self, digital_input_data_with_status):
        with pytest.raises(ValueError, match="'auth' must be an instance of Auth"):
            DigitalInput(digital_input_data_with_status, "not_an_auth")

    def test_optional_fields_defaults(self, auth_instance):
        data = {"act_id": 5, "name": "Minimal Input"}
        di = DigitalInput(data, auth_instance)
        assert di.addr == 0
        assert di.utc_time == 0
        assert di.status == DigitalInputStatus.UNKNOWN
        assert di.type == DigitalInputType.UNKNOWN


class TestDigitalInputAck:
    @pytest.mark.asyncio
    @patch.object(
        Auth,
        "async_get_valid_client_id",
        new_callable=AsyncMock,
        return_value="my_session_id",
    )
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_ack(
        self,
        mock_send_command,
        mock_get_client_id,  # pylint: disable=unused-argument
        digital_input_data_with_status,
        auth_instance,
    ):
        di = DigitalInput(digital_input_data_with_status, auth_instance)

        await di.async_ack()

        mock_send_command.assert_called_once()
        payload = mock_send_command.call_args[0][0]
        assert payload == {"cmd_name": "digitalin_ack_req", "addr": di.addr}
        # The command is keyed on addr, not act_id.
        assert payload["addr"] == 201
        assert (
            mock_send_command.call_args.kwargs["response_command"]
            == "digitalin_ack_resp"
        )

    @pytest.mark.asyncio
    @patch.object(
        Auth,
        "async_get_valid_client_id",
        new_callable=AsyncMock,
        return_value="my_session_id",
    )
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_ack_default_addr(
        self,
        mock_send_command,
        mock_get_client_id,  # pylint: disable=unused-argument
        auth_instance,
    ):
        # An input without an explicit addr falls back to 0.
        di = DigitalInput({"act_id": 5, "name": "Minimal Input"}, auth_instance)

        await di.async_ack()

        payload = mock_send_command.call_args[0][0]
        assert payload["addr"] == 0

    @pytest.mark.asyncio
    @patch.object(
        Auth,
        "async_get_valid_client_id",
        new_callable=AsyncMock,
        return_value="my_session_id",
    )
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_ack_server_error_propagates(
        self,
        mock_send_command,
        mock_get_client_id,  # pylint: disable=unused-argument
        digital_input_data_with_status,
        auth_instance,
    ):
        mock_send_command.side_effect = CameDomoticServerError("boom")
        di = DigitalInput(digital_input_data_with_status, auth_instance)

        with pytest.raises(CameDomoticServerError, match="boom"):
            await di.async_ack()

    @pytest.mark.asyncio
    @patch.object(Auth, "async_get_valid_client_id", new_callable=AsyncMock)
    @patch.object(Auth, "async_send_command", new_callable=AsyncMock)
    async def test_async_ack_auth_error_propagates(
        self,
        mock_send_command,
        mock_get_client_id,
        digital_input_data_with_status,
        auth_instance,
    ):
        mock_get_client_id.side_effect = CameDomoticAuthError("auth failed")
        di = DigitalInput(digital_input_data_with_status, auth_instance)

        with pytest.raises(CameDomoticAuthError, match="auth failed"):
            await di.async_ack()

        mock_send_command.assert_not_called()


class TestCamera:
    def test_init_valid_data(self, auth_instance, camera_data_flash):
        camera = Camera(camera_data_flash, auth_instance)
        assert camera.id == 1
        assert camera.name == "Front Door Camera"
        assert camera.uri == "http://192.168.1.100:8080/stream.swf"
        assert camera.uri_still == "http://192.168.1.100:8080/snapshot.jpg"
        assert camera.stream_type == "swf"

    def test_init_standard_stream(self, auth_instance, camera_data_standard):
        camera = Camera(camera_data_standard, auth_instance)
        assert camera.id == 2
        assert camera.name == "Garden Camera"
        assert camera.uri == "http://192.168.1.101:8080/video"
        assert camera.uri_still == "http://192.168.1.101:8080/snapshot.jpg"
        assert camera.stream_type == "mjpeg"

    def test_missing_name_raises(self, auth_instance):
        data = {"id": 1}
        with pytest.raises(ValueError, match="Data is missing required keys: name"):
            Camera(data, auth_instance)

    def test_missing_id_raises(self, auth_instance):
        data = {"name": "Test Camera"}
        with pytest.raises(ValueError, match="Data is missing required keys: id"):
            Camera(data, auth_instance)

    def test_invalid_id_type_raises(self, auth_instance):
        data = {"id": "not_an_int", "name": "Test Camera"}
        with pytest.raises(ValueError, match="id"):
            Camera(data, auth_instance)

    def test_invalid_auth_raises(self, camera_data_flash):
        with pytest.raises(ValueError, match="'auth' must be an instance of Auth"):
            Camera(camera_data_flash, "not_an_auth")

    def test_optional_fields_defaults(self, auth_instance):
        data = {"id": 5, "name": "Minimal Camera"}
        camera = Camera(data, auth_instance)
        assert camera.uri == ""
        assert camera.uri_still == ""
        assert camera.stream_type == ""

    def test_is_flash_true(self, auth_instance, camera_data_flash):
        camera = Camera(camera_data_flash, auth_instance)
        assert camera.is_flash is True

    def test_is_flash_false(self, auth_instance, camera_data_standard):
        camera = Camera(camera_data_standard, auth_instance)
        assert camera.is_flash is False

    def test_is_flash_empty_string(self, auth_instance):
        data = {"id": 3, "name": "No Stream Type Camera"}
        camera = Camera(data, auth_instance)
        assert camera.is_flash is False


class TestTimerUpdate:
    def test_parse_timer_info_ind_disabled(self):
        """Real traffic: timer disabled via timers_enable_req."""
        raw = {
            "name": "Test timer",
            "id": 163,
            "enabled": 0,
            "days": 15,
            "bars": 1,
            "timetable": [{"start": {"hour": 10, "min": 0, "sec": 0}, "index": 0}],
            "cmd_name": "timer_info_ind",
        }
        update = parse_update(raw)
        assert isinstance(update, TimerUpdate)
        assert update.id == 163
        assert update.enabled is False
        assert update.days == 15
        assert update.bars == 1
        assert len(update.timetable) == 1
        assert update.timetable[0]["index"] == 0
        assert update.device_id == 163
        assert update.name == "Test timer"

    def test_parse_timer_info_ind_enabled(self):
        """Real traffic: timer re-enabled via timers_enable_req."""
        raw = {
            "name": "Test timer",
            "id": 163,
            "enabled": 1,
            "days": 15,
            "bars": 1,
            "timetable": [{"start": {"hour": 10, "min": 0, "sec": 0}, "index": 0}],
            "cmd_name": "timer_info_ind",
        }
        update = parse_update(raw)
        assert isinstance(update, TimerUpdate)
        assert update.enabled is True

    def test_parse_timer_info_ind_day_toggled(self):
        """Real traffic: Sunday enabled via timers_enable_day_req."""
        raw = {
            "name": "Test timer",
            "id": 163,
            "enabled": 1,
            "days": 79,
            "bars": 1,
            "timetable": [{"start": {"hour": 10, "min": 0, "sec": 0}, "index": 0}],
            "cmd_name": "timer_info_ind",
        }
        update = parse_update(raw)
        assert isinstance(update, TimerUpdate)
        assert update.days == 79
        # 79 = 15 + 64, so Sunday (bit 6) was added
        assert update.days & (1 << 6)

    def test_parse_timer_info_ind_slot_added(self):
        """Real traffic: slot 3 added via timers_set_req."""
        raw = {
            "name": "Test timer",
            "id": 163,
            "enabled": 1,
            "days": 15,
            "bars": 1,
            "timetable": [
                {"start": {"hour": 10, "min": 0, "sec": 0}, "index": 0},
                {"start": {"hour": 14, "min": 30, "sec": 0}, "index": 3},
            ],
            "cmd_name": "timer_info_ind",
        }
        update = parse_update(raw)
        assert isinstance(update, TimerUpdate)
        assert len(update.timetable) == 2
        assert update.timetable[0]["index"] == 0
        assert update.timetable[1]["index"] == 3
        assert update.timetable[1]["start"]["hour"] == 14
        assert update.timetable[1]["start"]["min"] == 30

    def test_parse_timer_info_ind_slot_removed(self):
        """Real traffic: slot 3 cleared via timers_set_req."""
        raw = {
            "name": "Test timer",
            "id": 163,
            "enabled": 1,
            "days": 15,
            "bars": 1,
            "timetable": [{"start": {"hour": 10, "min": 0, "sec": 0}, "index": 0}],
            "cmd_name": "timer_info_ind",
        }
        update = parse_update(raw)
        assert isinstance(update, TimerUpdate)
        assert len(update.timetable) == 1

    def test_parse_timer_update_ind(self):
        """Legacy indicator variant (firmware compatibility)."""
        raw = {
            "cmd_name": "timer_update_ind",
            "name": "Timer 2",
            "id": 164,
            "enabled": 0,
            "days": 74,
        }
        update = parse_update(raw)
        assert isinstance(update, TimerUpdate)
        assert update.id == 164
        assert update.enabled is False
        assert update.days == 74
        assert update.timetable == []
        assert update.bars == 0

    def test_device_type(self):
        raw = {"cmd_name": "timer_info_ind", "id": 163}
        assert get_update_device_type(raw) == DeviceType.TIMER

    def test_device_type_legacy(self):
        raw = {"cmd_name": "timer_update_ind", "id": 163}
        assert get_update_device_type(raw) == DeviceType.TIMER

    def test_defaults_when_fields_missing(self):
        raw = {"cmd_name": "timer_info_ind", "id": 1}
        update = parse_update(raw)
        assert isinstance(update, TimerUpdate)
        assert update.enabled is False
        assert update.days == 0
        assert update.bars == 0
        assert update.timetable == []


class TestEnergyMeterUpdate:
    def test_parse_meter_instant_power_ind(self):
        """Real traffic: push received after the measured power changed."""
        raw = METER_INSTANT_POWER_IND_STATUS_UPDATE_RESP["result"][0]
        update = parse_update(raw)
        assert isinstance(update, EnergyMeterUpdate)
        assert update.id == 3
        assert update.name == "S1 + S2 + S3"
        assert update.meter_type == EnergyMeterType.POWER
        assert update.instant_power == 636
        assert update.unit == "W"
        assert update.energy_unit == "Wh"
        assert update.produced == 0
        assert update.last_24h_avg == 7788947
        assert update.last_month_avg == 7788947

    def test_device_id_is_raw_id(self):
        raw = {"cmd_name": "meter_instant_power_ind", "id": 3}
        update = parse_update(raw)
        assert isinstance(update, EnergyMeterUpdate)
        assert update.device_id == 3

    def test_device_type(self):
        raw = {"cmd_name": "meter_instant_power_ind", "id": 3}
        assert get_update_device_type(raw) == DeviceType.ENERGY_SENSOR

    def test_update_indicator(self):
        raw = {"cmd_name": "meter_instant_power_ind", "id": 3}
        update = parse_update(raw)
        assert update.update_indicator == UpdateIndicator.ENERGY_METER

    def test_meter_type_unknown_value(self):
        raw = {"cmd_name": "meter_instant_power_ind", "id": 3, "meter_type": 99}
        update = parse_update(raw)
        assert isinstance(update, EnergyMeterUpdate)
        assert update.meter_type == EnergyMeterType.UNKNOWN

    def test_meter_type_missing(self):
        raw = {"cmd_name": "meter_instant_power_ind", "id": 3}
        update = parse_update(raw)
        assert isinstance(update, EnergyMeterUpdate)
        assert update.meter_type == EnergyMeterType.UNKNOWN

    def test_defaults_when_fields_missing(self):
        raw = {"cmd_name": "meter_instant_power_ind", "id": 3}
        update = parse_update(raw)
        assert isinstance(update, EnergyMeterUpdate)
        assert update.instant_power == 0
        assert update.unit == "W"
        assert update.energy_unit == "Wh"
        assert update.produced == 0
        assert update.last_24h_avg == 0
        assert update.last_month_avg == 0

    def test_get_typed_by_device_type(self):
        updates = UpdateList(METER_INSTANT_POWER_IND_STATUS_UPDATE_RESP["result"])
        typed = updates.get_typed_by_device_type(DeviceType.ENERGY_SENSOR)
        assert len(typed) == 1
        assert isinstance(typed[0], EnergyMeterUpdate)


class TestLoadsCtrlRelayUpdate:
    def test_parse_loadsctrl_relay_ind(self):
        """Real traffic: push echoed after an accepted relay set command."""
        raw = LOADSCTRL_RELAY_IND_STATUS_UPDATE_RESP["result"][0]
        update = parse_update(raw)
        assert isinstance(update, LoadsCtrlRelayUpdate)
        assert update.id == 65602
        assert update.name == "Air conditioner"
        assert update.act_id == 131
        assert update.priority == 131
        assert update.enabled is True
        assert update.detached is False
        assert update.status == LoadsCtrlRelayStatus.ON
        assert update.loadtype == 1

    def test_device_id_is_raw_id_not_act_id(self):
        # Both act_id and id are present and differ: device_id must be the
        # loadsctrl 'id', the key every loadsctrl command uses.
        raw = {"cmd_name": "loadsctrl_relay_ind", "id": 65600, "act_id": 129}
        update = parse_update(raw)
        assert isinstance(update, LoadsCtrlRelayUpdate)
        assert update.device_id == 65600

    def test_device_type(self):
        raw = {"cmd_name": "loadsctrl_relay_ind", "id": 65600}
        assert get_update_device_type(raw) == DeviceType.LOADSCTRL_RELAY

    def test_update_indicator(self):
        raw = {"cmd_name": "loadsctrl_relay_ind", "id": 65600}
        update = parse_update(raw)
        assert update.update_indicator == UpdateIndicator.LOADSCTRL_RELAY

    def test_status_unknown_value(self):
        raw = {"cmd_name": "loadsctrl_relay_ind", "id": 65600, "status": 99}
        update = parse_update(raw)
        assert isinstance(update, LoadsCtrlRelayUpdate)
        assert update.status == LoadsCtrlRelayStatus.UNKNOWN

    def test_defaults_when_fields_missing(self):
        raw = {"cmd_name": "loadsctrl_relay_ind", "id": 65600}
        update = parse_update(raw)
        assert isinstance(update, LoadsCtrlRelayUpdate)
        assert update.act_id == 0
        assert update.priority == 0
        assert update.enabled is False
        assert update.detached is False
        assert update.status == LoadsCtrlRelayStatus.UNKNOWN
        assert update.loadtype == 0

    def test_get_typed_by_device_type(self):
        updates = UpdateList(LOADSCTRL_RELAY_IND_STATUS_UPDATE_RESP["result"])
        typed = updates.get_typed_by_device_type(DeviceType.LOADSCTRL_RELAY)
        assert len(typed) == 1
        assert isinstance(typed[0], LoadsCtrlRelayUpdate)


class TestLoadsCtrlMeterUpdate:
    def test_parse_loadsctrl_meter_ind(self):
        """Earlier capture: push echoed after an accepted meter set command."""
        raw = LOADSCTRL_METER_IND_STATUS_UPDATE_RESP["result"][0]
        update = parse_update(raw)
        assert isinstance(update, LoadsCtrlMeterUpdate)
        assert update.id == 123456
        assert update.name == "Meter 1"
        assert update.meter_id == 1
        assert update.power == 455
        assert update.max_power == 4800
        assert update.hysteresis == 1000
        assert update.profile_data[0] == "155555555555555555555555"
        assert len(update.profile_data) == 7

    def test_profile_data_returns_copy(self):
        raw = LOADSCTRL_METER_IND_STATUS_UPDATE_RESP["result"][0]
        update = parse_update(raw)
        assert isinstance(update, LoadsCtrlMeterUpdate)
        profile = update.profile_data
        profile[0] = "tampered"
        assert update.raw_data["profile_data"][0] == "155555555555555555555555"

    def test_device_id_is_raw_id(self):
        raw = {"cmd_name": "loadsctrl_meter_ind", "id": 123456}
        update = parse_update(raw)
        assert isinstance(update, LoadsCtrlMeterUpdate)
        assert update.device_id == 123456

    def test_device_type(self):
        raw = {"cmd_name": "loadsctrl_meter_ind", "id": 123456}
        assert get_update_device_type(raw) == DeviceType.LOADSCTRL_METER

    def test_update_indicator(self):
        raw = {"cmd_name": "loadsctrl_meter_ind", "id": 123456}
        update = parse_update(raw)
        assert update.update_indicator == UpdateIndicator.LOADSCTRL_METER

    def test_defaults_when_fields_missing(self):
        raw = {"cmd_name": "loadsctrl_meter_ind", "id": 123456}
        update = parse_update(raw)
        assert isinstance(update, LoadsCtrlMeterUpdate)
        assert update.meter_id == 0
        assert update.power == 0
        assert update.max_power == 0
        assert update.hysteresis == 0
        assert update.profile_data == []

    def test_get_typed_by_device_type(self):
        updates = UpdateList(LOADSCTRL_METER_IND_STATUS_UPDATE_RESP["result"])
        typed = updates.get_typed_by_device_type(DeviceType.LOADSCTRL_METER)
        assert len(typed) == 1
        assert isinstance(typed[0], LoadsCtrlMeterUpdate)
