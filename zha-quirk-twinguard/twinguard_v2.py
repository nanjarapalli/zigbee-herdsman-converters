"""Bosch Twinguard smoke detector with air quality sensors - Full HA integration."""

from __future__ import annotations

import math
from typing import Any

import zigpy.types as t
from zigpy.profiles import zha
from zigpy.quirks import CustomCluster, CustomDevice
from zigpy.zcl import foundation
from zigpy.zcl.clusters.general import (
    Alarms,
    Basic,
    Groups,
    Identify,
    OnOff,
    Ota,
    PollControl,
    PowerConfiguration,
    Time,
)
from zigpy.zcl.clusters.measurement import (
    CarbonDioxideConcentration,
    IlluminanceMeasurement,
    PressureMeasurement,
    RelativeHumidity,
    TemperatureMeasurement,
)
from zigpy.zcl.clusters.security import IasZone

from zhaquirks import Bus, LocalDataCluster, MotionOnEvent
from zhaquirks.const import (
    DEVICE_TYPE,
    ENDPOINTS,
    INPUT_CLUSTERS,
    MODELS_INFO,
    OUTPUT_CLUSTERS,
    PROFILE_ID,
)

BOSCH_MANUFACTURER_CODE = 0x1209

# Cluster IDs
TWINGUARD_SMOKE_DETECTOR_CLUSTER_ID = 0xE000
TWINGUARD_MEASUREMENTS_CLUSTER_ID = 0xE002
TWINGUARD_OPTIONS_CLUSTER_ID = 0xE004
TWINGUARD_SETUP_CLUSTER_ID = 0xE006
TWINGUARD_ALARM_CLUSTER_ID = 0xE007

# Smoke detector attributes
ATTR_SENSITIVITY = 0x4003

# Measurement attributes
ATTR_HUMIDITY = 0x4000
ATTR_UNKNOWN1 = 0x4001
ATTR_UNKNOWN2 = 0x4002
ATTR_AIRPURITY = 0x4003
ATTR_TEMPERATURE = 0x4004
ATTR_ILLUMINANCE = 0x4005
ATTR_BATTERY = 0x4006
ATTR_UNKNOWN3 = 0x4007
ATTR_UNKNOWN4 = 0x4008
ATTR_PRESSURE = 0x4009
ATTR_UNKNOWN6 = 0x400A
ATTR_UNKNOWN7 = 0x400B
ATTR_UNKNOWN8 = 0x400C

# Options attributes
ATTR_OPTIONS_UNKNOWN1 = 0x4000
ATTR_PRE_ALARM = 0x4001

# Setup attributes
ATTR_SETUP_UNKNOWN1 = 0x5003
ATTR_SETUP_UNKNOWN2 = 0x5004
ATTR_HEARTBEAT = 0x5005

# Alarm attributes
ATTR_ALARM_STATUS = 0x5000

# Commands
CMD_INITIATE_TEST_MODE = 0x00
CMD_PAIRING_COMPLETED = 0x01
CMD_BURGLAR_ALARM = 0x01


class TwinguardSmokeDetectorCluster(CustomCluster):
    """Twinguard smoke detector cluster."""

    cluster_id = TWINGUARD_SMOKE_DETECTOR_CLUSTER_ID
    name = "Twinguard Smoke Detector"
    ep_attribute = "twinguard_smoke_detector"

    class AttributeDefs(foundation.BaseAttributeDefs):
        """Attribute definitions."""

        sensitivity = foundation.ZCLAttributeDef(
            id=ATTR_SENSITIVITY, type=t.uint16_t, access="rw", is_manufacturer_specific=True
        )

    class ServerCommandDefs(foundation.BaseCommandDefs):
        """Server command definitions."""

        initiate_test_mode = foundation.ZCLCommandDef(
            id=CMD_INITIATE_TEST_MODE, schema={}, direction=foundation.Direction.Client_to_Server
        )

    manufacturer_id_override = BOSCH_MANUFACTURER_CODE


class TwinguardMeasurementsCluster(CustomCluster):
    """Twinguard measurements cluster."""

    cluster_id = TWINGUARD_MEASUREMENTS_CLUSTER_ID
    name = "Twinguard Measurements"
    ep_attribute = "twinguard_measurements"

    class AttributeDefs(foundation.BaseAttributeDefs):
        """Attribute definitions."""

        humidity = foundation.ZCLAttributeDef(
            id=ATTR_HUMIDITY, type=t.uint16_t, access="r", is_manufacturer_specific=True
        )
        unknown1 = foundation.ZCLAttributeDef(
            id=ATTR_UNKNOWN1, type=t.uint16_t, access="r", is_manufacturer_specific=True
        )
        unknown2 = foundation.ZCLAttributeDef(
            id=ATTR_UNKNOWN2, type=t.uint16_t, access="r", is_manufacturer_specific=True
        )
        airpurity = foundation.ZCLAttributeDef(
            id=ATTR_AIRPURITY, type=t.uint16_t, access="r", is_manufacturer_specific=True
        )
        temperature = foundation.ZCLAttributeDef(
            id=ATTR_TEMPERATURE, type=t.int16s, access="r", is_manufacturer_specific=True
        )
        illuminance = foundation.ZCLAttributeDef(
            id=ATTR_ILLUMINANCE, type=t.uint16_t, access="r", is_manufacturer_specific=True
        )
        battery = foundation.ZCLAttributeDef(
            id=ATTR_BATTERY, type=t.uint16_t, access="r", is_manufacturer_specific=True
        )
        unknown3 = foundation.ZCLAttributeDef(
            id=ATTR_UNKNOWN3, type=t.uint16_t, access="r", is_manufacturer_specific=True
        )
        unknown4 = foundation.ZCLAttributeDef(
            id=ATTR_UNKNOWN4, type=t.uint16_t, access="r", is_manufacturer_specific=True
        )
        pressure = foundation.ZCLAttributeDef(
            id=ATTR_PRESSURE, type=t.uint16_t, access="r", is_manufacturer_specific=True
        )
        unknown6 = foundation.ZCLAttributeDef(
            id=ATTR_UNKNOWN6, type=t.uint16_t, access="r", is_manufacturer_specific=True
        )
        unknown7 = foundation.ZCLAttributeDef(
            id=ATTR_UNKNOWN7, type=t.uint16_t, access="r", is_manufacturer_specific=True
        )
        unknown8 = foundation.ZCLAttributeDef(
            id=ATTR_UNKNOWN8, type=t.uint16_t, access="r", is_manufacturer_specific=True
        )

    manufacturer_id_override = BOSCH_MANUFACTURER_CODE

    def _update_attribute(self, attrid: int, value: Any) -> None:
        """Update attributes and calculate derived values."""
        super()._update_attribute(attrid, value)

        # Update corresponding standard clusters
        if attrid == ATTR_HUMIDITY and value is not None:
            # Convert to percentage (divide by 100)
            humidity = value / 100.0
            if 0 <= humidity <= 100:
                # Update RelativeHumidity cluster (expects value * 100 as per Zigbee spec)
                humidity_value = int(humidity * 100)
                self.endpoint.relative_humidity._update_attribute(0x0000, humidity_value)

        elif attrid == ATTR_AIRPURITY and value is not None:
            # Air Quality Index (AQI) processing
            iaq = value
            
            # Calculate VOC and CO2 based on AQI ranges
            if iaq <= 50:
                factor_voc = 6
                factor_co2 = 2
            elif 51 <= iaq <= 100:
                factor_voc = 10
                factor_co2 = 4
            elif 101 <= iaq <= 150:
                factor_voc = 20
                factor_co2 = 4
            elif 151 <= iaq <= 200:
                factor_voc = 50
                factor_co2 = 4
            elif 201 <= iaq <= 250:
                factor_voc = 100
                factor_co2 = 4
            else:  # 251+
                factor_voc = 100
                factor_co2 = 4
            
            voc_ppm = iaq * factor_voc / 1000000  # Convert µg/m³ to ppm for cluster
            co2_ppm = iaq * factor_co2 + 400
            
            # Update VOC cluster (using measured_value attribute)
            self.endpoint.voc_level._update_attribute(0x0000, voc_ppm)
            # Update CO2 cluster
            self.endpoint.carbon_dioxide_concentration._update_attribute(0x0000, co2_ppm)
            # Update AQI in analog input
            self.endpoint.aqi_sensor._update_attribute(0x0055, float(iaq))

        elif attrid == ATTR_TEMPERATURE and value is not None:
            # Convert to degrees Celsius (divide by 100)
            temperature = value / 100.0
            # Update TemperatureMeasurement cluster (expects centidegrees)
            self.endpoint.temperature._update_attribute(0x0000, int(temperature * 100))

        elif attrid == ATTR_ILLUMINANCE and value is not None:
            # Convert to lux (divide by 2 and round)
            illuminance_lux = value / 2.0
            # Update IlluminanceMeasurement cluster
            # Convert to logarithmic scale: 10000 * log10(lux) + 1
            if illuminance_lux > 0:
                log_illuminance = int(10000 * math.log10(illuminance_lux) + 1)
                self.endpoint.illuminance._update_attribute(0x0000, log_illuminance)
            else:
                self.endpoint.illuminance._update_attribute(0x0000, 0)

        elif attrid == ATTR_BATTERY and value is not None:
            # Convert to percentage (divide by 2)
            battery_pct = value / 2.0
            if 0 <= battery_pct <= 100:
                # Update PowerConfiguration cluster battery percentage
                # Zigbee spec: battery percentage in 0.5% increments (200 = 100%)
                battery_value = int(battery_pct * 2)
                self.endpoint.device.endpoints[4].power._update_attribute(0x0021, battery_value)


class TwinguardOptionsCluster(CustomCluster):
    """Twinguard options cluster."""

    cluster_id = TWINGUARD_OPTIONS_CLUSTER_ID
    name = "Twinguard Options"
    ep_attribute = "twinguard_options"

    class AttributeDefs(foundation.BaseAttributeDefs):
        """Attribute definitions."""

        unknown1 = foundation.ZCLAttributeDef(
            id=ATTR_OPTIONS_UNKNOWN1, type=t.bitmap8, access="r", is_manufacturer_specific=True
        )
        pre_alarm = foundation.ZCLAttributeDef(
            id=ATTR_PRE_ALARM, type=t.bitmap8, access="rw", is_manufacturer_specific=True
        )

    manufacturer_id_override = BOSCH_MANUFACTURER_CODE

    def _update_attribute(self, attrid: int, value: Any) -> None:
        """Update attributes."""
        super()._update_attribute(attrid, value)
        
        # Update pre-alarm on/off cluster
        if attrid == ATTR_PRE_ALARM:
            self.endpoint.pre_alarm_switch._update_attribute(0x0000, bool(value))


class TwinguardSetupCluster(CustomCluster):
    """Twinguard setup cluster."""

    cluster_id = TWINGUARD_SETUP_CLUSTER_ID
    name = "Twinguard Setup"
    ep_attribute = "twinguard_setup"

    class AttributeDefs(foundation.BaseAttributeDefs):
        """Attribute definitions."""

        unknown1 = foundation.ZCLAttributeDef(
            id=ATTR_SETUP_UNKNOWN1, type=t.int8s, access="r", is_manufacturer_specific=True
        )
        unknown2 = foundation.ZCLAttributeDef(
            id=ATTR_SETUP_UNKNOWN2, type=t.uint8_t, access="r", is_manufacturer_specific=True
        )
        heartbeat = foundation.ZCLAttributeDef(
            id=ATTR_HEARTBEAT, type=t.bitmap8, access="rw", is_manufacturer_specific=True
        )

    class ServerCommandDefs(foundation.BaseCommandDefs):
        """Server command definitions."""

        pairing_completed = foundation.ZCLCommandDef(
            id=CMD_PAIRING_COMPLETED, schema={}, direction=foundation.Direction.Client_to_Server
        )

    manufacturer_id_override = BOSCH_MANUFACTURER_CODE

    def _update_attribute(self, attrid: int, value: Any) -> None:
        """Update attributes."""
        super()._update_attribute(attrid, value)
        
        # Update heartbeat on/off cluster
        if attrid == ATTR_HEARTBEAT:
            self.endpoint.heartbeat_switch._update_attribute(0x0000, bool(value))


class TwinguardAlarmCluster(CustomCluster):
    """Twinguard alarm cluster."""

    cluster_id = TWINGUARD_ALARM_CLUSTER_ID
    name = "Twinguard Alarm"
    ep_attribute = "twinguard_alarm"

    class AttributeDefs(foundation.BaseAttributeDefs):
        """Attribute definitions."""

        alarm_status = foundation.ZCLAttributeDef(
            id=ATTR_ALARM_STATUS, type=t.bitmap32, access="r", is_manufacturer_specific=True
        )

    class ServerCommandDefs(foundation.BaseCommandDefs):
        """Server command definitions."""

        burglar_alarm = foundation.ZCLCommandDef(
            id=CMD_BURGLAR_ALARM,
            schema={"data": t.uint8_t},
            direction=foundation.Direction.Client_to_Server,
        )

    manufacturer_id_override = BOSCH_MANUFACTURER_CODE

    def _update_attribute(self, attrid: int, value: Any) -> None:
        """Update alarm attributes and parse status."""
        super()._update_attribute(attrid, value)

        if attrid == ATTR_ALARM_STATUS and value is not None:
            # Parse alarm status bitmap
            # Bit 7: Smoke detected
            # Bit 24: Self-test
            smoke = (value & (1 << 7)) > 0
            self_test = (value & (1 << 24)) > 0

            # Siren state lookup
            siren_states = {
                2097184: 0,   # clear -> stop
                18874400: 0,  # self_test -> stop
                35651616: 3,  # burglar
                2097282: 1,   # pre_alarm
                2097281: 2,   # fire
                2097216: 0,   # silenced -> stop
            }
            
            siren_state = siren_states.get(value, 0)
            
            # Update IAS zone for smoke
            if smoke:
                self.endpoint.ias_zone._update_attribute(0x0002, 0x0001)  # Zone status: alarm1
            else:
                self.endpoint.ias_zone._update_attribute(0x0002, 0x0000)  # Zone status: normal
            
            # Update self-test switch
            self.endpoint.self_test_switch._update_attribute(0x0000, self_test)
            
            # Update alarm mode (using writable attribute to store state)
            self._update_attribute(0x5010, siren_state)  # Custom attribute for current mode


# LocalDataClusters for proper HA exposure

class CustomTemperatureMeasurement(TemperatureMeasurement, LocalDataCluster):
    """Custom temperature measurement cluster."""

    cluster_id = TemperatureMeasurement.cluster_id
    MEASURED_VALUE_ID = 0x0000


class CustomRelativeHumidity(RelativeHumidity, LocalDataCluster):
    """Custom relative humidity cluster."""

    cluster_id = RelativeHumidity.cluster_id
    MEASURED_VALUE_ID = 0x0000


class CustomIlluminanceMeasurement(IlluminanceMeasurement, LocalDataCluster):
    """Custom illuminance measurement cluster."""

    cluster_id = IlluminanceMeasurement.cluster_id
    MEASURED_VALUE_ID = 0x0000


class VOCLevelCluster(LocalDataCluster):
    """VOC Level sensor cluster using CarbonDioxideConcentration as a template."""

    cluster_id = 0x040C  # Using standard VOC cluster ID
    name = "VOC Level"
    ep_attribute = "voc_level"
    
    class AttributeDefs(foundation.BaseAttributeDefs):
        """Attribute definitions."""
        
        measured_value = foundation.ZCLAttributeDef(
            id=0x0000, type=t.Single, access="r"
        )
        min_measured_value = foundation.ZCLAttributeDef(
            id=0x0001, type=t.Single, access="r"
        )
        max_measured_value = foundation.ZCLAttributeDef(
            id=0x0002, type=t.Single, access="r"
        )


class CustomCarbonDioxideConcentration(CarbonDioxideConcentration, LocalDataCluster):
    """Custom CO2 concentration cluster."""

    cluster_id = CarbonDioxideConcentration.cluster_id
    MEASURED_VALUE_ID = 0x0000


class AQISensorCluster(LocalDataCluster):
    """AQI sensor cluster using Analog Input."""

    cluster_id = 0x000C  # Analog Input
    name = "AQI Sensor"
    ep_attribute = "aqi_sensor"
    
    class AttributeDefs(foundation.BaseAttributeDefs):
        """Attribute definitions."""
        
        present_value = foundation.ZCLAttributeDef(
            id=0x0055, type=t.Single, access="r"
        )
        description = foundation.ZCLAttributeDef(
            id=0x001C, type=t.CharacterString, access="r"
        )


class PreAlarmSwitch(OnOff, LocalDataCluster):
    """Pre-alarm switch cluster."""

    cluster_id = 0x0006
    ep_attribute = "pre_alarm_switch"
    
    async def command(
        self,
        command_id: int,
        *args,
        manufacturer: int | None = None,
        expect_reply: bool = True,
        tsn: int | None = None,
        **kwargs: Any,
    ):
        """Handle switch commands."""
        if command_id in (0x0000, 0x0001, 0x0002):  # Off, On, Toggle
            # Get current state
            current = self._attr_cache.get(0x0000, 0)
            
            if command_id == 0x0000:  # Off
                new_value = 0
            elif command_id == 0x0001:  # On
                new_value = 1
            else:  # Toggle
                new_value = 0 if current else 1
            
            # Write to options cluster
            options_cluster = self.endpoint.device.endpoints[1].twinguard_options
            await options_cluster.write_attributes(
                {ATTR_PRE_ALARM: new_value},
                manufacturer=BOSCH_MANUFACTURER_CODE
            )
            
            self._update_attribute(0x0000, new_value)
            return foundation.GENERAL_COMMANDS[foundation.GeneralCommand.Default_Response].schema(
                command_id=command_id, status=foundation.Status.SUCCESS
            )
        
        return await super().command(command_id, *args, manufacturer=manufacturer, expect_reply=expect_reply, tsn=tsn, **kwargs)


class HeartbeatSwitch(OnOff, LocalDataCluster):
    """Heartbeat LED switch cluster."""

    cluster_id = 0x0006
    ep_attribute = "heartbeat_switch"
    
    async def command(
        self,
        command_id: int,
        *args,
        manufacturer: int | None = None,
        expect_reply: bool = True,
        tsn: int | None = None,
        **kwargs: Any,
    ):
        """Handle switch commands."""
        if command_id in (0x0000, 0x0001, 0x0002):  # Off, On, Toggle
            # Get current state
            current = self._attr_cache.get(0x0000, 0)
            
            if command_id == 0x0000:  # Off
                new_value = 0
            elif command_id == 0x0001:  # On
                new_value = 1
            else:  # Toggle
                new_value = 0 if current else 1
            
            # Write to setup cluster
            setup_cluster = self.endpoint.twinguard_setup
            await setup_cluster.write_attributes(
                {ATTR_HEARTBEAT: new_value},
                manufacturer=BOSCH_MANUFACTURER_CODE
            )
            
            self._update_attribute(0x0000, new_value)
            return foundation.GENERAL_COMMANDS[foundation.GeneralCommand.Default_Response].schema(
                command_id=command_id, status=foundation.Status.SUCCESS
            )
        
        return await super().command(command_id, *args, manufacturer=manufacturer, expect_reply=expect_reply, tsn=tsn, **kwargs)


class SelfTestSwitch(OnOff, LocalDataCluster):
    """Self-test switch cluster."""

    cluster_id = 0x0006
    ep_attribute = "self_test_switch"
    
    async def command(
        self,
        command_id: int,
        *args,
        manufacturer: int | None = None,
        expect_reply: bool = True,
        tsn: int | None = None,
        **kwargs: Any,
    ):
        """Handle switch commands."""
        if command_id == 0x0001:  # On (trigger test)
            # Trigger self-test
            smoke_cluster = self.endpoint.device.endpoints[1].twinguard_smoke_detector
            await smoke_cluster.command(
                CMD_INITIATE_TEST_MODE,
                manufacturer=BOSCH_MANUFACTURER_CODE
            )
            
            return foundation.GENERAL_COMMANDS[foundation.GeneralCommand.Default_Response].schema(
                command_id=command_id, status=foundation.Status.SUCCESS
            )
        
        return await super().command(command_id, *args, manufacturer=manufacturer, expect_reply=expect_reply, tsn=tsn, **kwargs)


class CustomIasZone(IasZone, LocalDataCluster):
    """Custom IAS Zone for smoke detection."""

    cluster_id = IasZone.cluster_id


class CustomAlarms(CustomCluster, Alarms):
    """Custom alarms cluster with response handling."""

    name = "Alarms"
    ep_attribute = "alarms"

    def handle_cluster_request(
        self,
        hdr: foundation.ZCLHeader,
        args: list[Any],
        *,
        dst_addressing: None = None,
    ) -> None:
        """Handle alarm requests and send responses."""
        super().handle_cluster_request(hdr, args, dst_addressing=dst_addressing)
        
        # Handle fire and pre-alarm commands
        if hdr.command_id == 0x00:  # Alarm command
            if len(args) >= 1:
                alarm_code = args[0]
                # Respond to fire (0x10) and pre-alarm (0x11) alarms
                if alarm_code in (0x10, 0x11):
                    # Send response
                    self.create_catching_task(
                        self.command(
                            0x00,  # Alarm command
                            alarm_code,
                            0xE000,  # Cluster ID
                            manufacturer=BOSCH_MANUFACTURER_CODE,
                        )
                    )


class CustomPowerConfiguration(PowerConfiguration, LocalDataCluster):
    """Custom power configuration cluster."""

    cluster_id = PowerConfiguration.cluster_id


class BoschTwinguard(CustomDevice):
    """Bosch Twinguard smoke detector with air quality sensors."""

    signature = {
        MODELS_INFO: [
            ("BOSCH", "Champion"),
            ("BOSCH ST", "Champion"),
            ("BoschSmartHomeGmbH", "Champion"),
        ],
        ENDPOINTS: {
            1: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: 0x0060,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    Groups.cluster_id,
                    Alarms.cluster_id,
                    TWINGUARD_SMOKE_DETECTOR_CLUSTER_ID,
                    TWINGUARD_OPTIONS_CLUSTER_ID,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                    Alarms.cluster_id,
                ],
            },
            3: {
                PROFILE_ID: 0x0104,
                DEVICE_TYPE: 0xF000,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    TWINGUARD_MEASUREMENTS_CLUSTER_ID,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                ],
            },
            4: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: 0x0062,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    PowerConfiguration.cluster_id,
                    Identify.cluster_id,
                    Groups.cluster_id,
                    Alarms.cluster_id,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                    Alarms.cluster_id,
                ],
            },
            7: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: zha.DeviceType.REMOTE_CONTROL,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    PollControl.cluster_id,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                    Time.cluster_id,
                    Ota.cluster_id,
                ],
            },
            12: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: 0x03F3,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    TWINGUARD_SETUP_CLUSTER_ID,
                    TWINGUARD_ALARM_CLUSTER_ID,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                ],
            },
        },
    }

    replacement = {
        ENDPOINTS: {
            1: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: 0x0060,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    Groups.cluster_id,
                    CustomAlarms,
                    TwinguardSmokeDetectorCluster,
                    TwinguardOptionsCluster,
                    PreAlarmSwitch,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                    Alarms.cluster_id,
                ],
            },
            3: {
                PROFILE_ID: 0x0104,
                DEVICE_TYPE: 0xF000,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    TwinguardMeasurementsCluster,
                    CustomTemperatureMeasurement,
                    CustomRelativeHumidity,
                    CustomIlluminanceMeasurement,
                    VOCLevelCluster,
                    CustomCarbonDioxideConcentration,
                    AQISensorCluster,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                ],
            },
            4: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: 0x0062,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    CustomPowerConfiguration,
                    Identify.cluster_id,
                    Groups.cluster_id,
                    Alarms.cluster_id,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                    Alarms.cluster_id,
                ],
            },
            7: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: zha.DeviceType.REMOTE_CONTROL,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    PollControl.cluster_id,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                    Time.cluster_id,
                    Ota.cluster_id,
                ],
            },
            12: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: 0x03F3,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    TwinguardSetupCluster,
                    TwinguardAlarmCluster,
                    CustomIasZone,
                    HeartbeatSwitch,
                    SelfTestSwitch,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                ],
            },
        },
    }
