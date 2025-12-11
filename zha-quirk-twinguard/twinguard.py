"""Bosch Twinguard smoke detector with air quality sensors."""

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
    Ota,
    PollControl,
    PowerConfiguration,
    Time,
)
from zigpy.zcl.clusters.measurement import (
    IlluminanceMeasurement,
    PressureMeasurement,
    RelativeHumidity,
    TemperatureMeasurement,
)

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
                # Update RelativeHumidity cluster
                self.endpoint.relative_humidity._update_attribute(0x0000, int(humidity * 100))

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
            
            voc = iaq * factor_voc
            co2 = iaq * factor_co2 + 400
            
            # Store calculated values as custom attributes
            self._update_attribute(0x4010, iaq)  # AQI
            self._update_attribute(0x4011, voc)  # VOC in µg/m³
            self._update_attribute(0x4012, co2)  # CO2 in ppm

        elif attrid == ATTR_TEMPERATURE and value is not None:
            # Convert to degrees Celsius (divide by 100)
            temperature = value / 100.0
            # Update TemperatureMeasurement cluster (expects centidegrees)
            self.endpoint.temperature._update_attribute(0x0000, int(temperature * 100))

        elif attrid == ATTR_ILLUMINANCE and value is not None:
            # Convert to lux (divide by 2 and round)
            illuminance = round(value / 2, 2)
            # Update IlluminanceMeasurement cluster
            # Convert to logarithmic scale: 10000 * log10(lux) + 1
            if illuminance > 0:
                log_illuminance = int(10000 * math.log10(illuminance) + 1)
                self.endpoint.illuminance._update_attribute(0x0000, log_illuminance)
            else:
                self.endpoint.illuminance._update_attribute(0x0000, 0)

        elif attrid == ATTR_BATTERY and value is not None:
            # Convert to percentage (divide by 2)
            battery = round(value / 2, 2)
            if 0 <= battery <= 100:
                # Update as battery percentage attribute
                self._update_attribute(0x4013, int(battery * 2))  # Store battery percentage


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
                2097184: "clear",         # 0x00200020
                18874400: "self_test",    # 0x01200020
                35651616: "burglar",      # 0x02200020
                2097282: "pre_alarm",     # 0x00200102
                2097281: "fire",          # 0x00200101
                2097216: "silenced",      # 0x00200040
            }
            
            siren_state = siren_states.get(value, "unknown")
            
            # Store parsed values
            self._update_attribute(0x5001, smoke)
            self._update_attribute(0x5002, self_test)
            self._update_attribute(0x5003, siren_state)


class CustomTemperatureMeasurement(CustomCluster, TemperatureMeasurement):
    """Custom temperature measurement cluster."""

    name = "Temperature Measurement"
    ep_attribute = "temperature"


class CustomRelativeHumidity(CustomCluster, RelativeHumidity):
    """Custom relative humidity cluster."""

    name = "Relative Humidity"
    ep_attribute = "relative_humidity"


class CustomIlluminanceMeasurement(CustomCluster, IlluminanceMeasurement):
    """Custom illuminance measurement cluster."""

    name = "Illuminance Measurement"
    ep_attribute = "illuminance"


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


class BoschTwinguard(CustomDevice):
    """Bosch Twinguard smoke detector with air quality sensors."""

    def __init__(self, *args, **kwargs):
        """Initialize device."""
        super().__init__(*args, **kwargs)

    async def configure_reporting_values(self):
        """Configure reporting for all measurement values."""
        # Configure reporting for measurements cluster on endpoint 3
        measurements_cluster = self.endpoints[3].twinguard_measurements
        
        try:
            await measurements_cluster.bind()
            
            # Configure reporting for key attributes
            await measurements_cluster.configure_reporting(
                ATTR_HUMIDITY, 60, 360, 1
            )
            await measurements_cluster.configure_reporting(
                ATTR_TEMPERATURE, 60, 360, 1
            )
            await measurements_cluster.configure_reporting(
                ATTR_AIRPURITY, 60, 360, 1
            )
            await measurements_cluster.configure_reporting(
                ATTR_ILLUMINANCE, 60, 360, 1
            )
            await measurements_cluster.configure_reporting(
                ATTR_BATTERY, 60, 360, 1
            )
        except Exception as ex:
            self.debug(f"Failed to configure reporting: {ex}")

    async def configure_alarm_binding(self):
        """Configure alarm cluster binding."""
        # Bind alarm cluster on endpoint 1
        try:
            await self.endpoints[1].alarms.bind()
            await self.endpoints[1].twinguard_smoke_detector.bind()
            await self.endpoints[1].twinguard_options.bind()
        except Exception as ex:
            self.debug(f"Failed to configure alarm binding: {ex}")

        # Bind setup and alarm clusters on endpoint 12
        try:
            await self.endpoints[12].twinguard_setup.bind()
            await self.endpoints[12].twinguard_alarm.bind()
        except Exception as ex:
            self.debug(f"Failed to configure setup binding: {ex}")

    async def configure_poll_control(self):
        """Configure poll control on endpoint 7."""
        try:
            await self.endpoints[7].poll_control.bind()
        except Exception as ex:
            self.debug(f"Failed to configure poll control: {ex}")

    async def initialize_device(self):
        """Initialize device with default values and complete pairing."""
        try:
            # Read unknown1 from options cluster (needed for pairing)
            await self.endpoints[1].twinguard_options.read_attributes(
                [ATTR_OPTIONS_UNKNOWN1], manufacturer=BOSCH_MANUFACTURER_CODE
            )
        except Exception as ex:
            self.debug(f"Failed to read options unknown1: {ex}")

        try:
            # Send pairing completed command
            await self.endpoints[12].twinguard_setup.pairing_completed()
        except Exception as ex:
            self.debug(f"Failed to send pairing completed: {ex}")

        try:
            # Set default values
            # Sensitivity: 0x0002 = medium
            await self.endpoints[1].twinguard_smoke_detector.write_attributes(
                {ATTR_SENSITIVITY: 0x0002}, manufacturer=BOSCH_MANUFACTURER_CODE
            )
        except Exception as ex:
            self.debug(f"Failed to set sensitivity: {ex}")

        try:
            # Pre-alarm: 0x01 = ON
            await self.endpoints[1].twinguard_options.write_attributes(
                {ATTR_PRE_ALARM: 0x01}, manufacturer=BOSCH_MANUFACTURER_CODE
            )
        except Exception as ex:
            self.debug(f"Failed to set pre-alarm: {ex}")

        try:
            # Heartbeat: 0x01 = ON
            await self.endpoints[12].twinguard_setup.write_attributes(
                {ATTR_HEARTBEAT: 0x01}, manufacturer=BOSCH_MANUFACTURER_CODE
            )
        except Exception as ex:
            self.debug(f"Failed to set heartbeat: {ex}")

        # Read back configured values
        try:
            await self.endpoints[1].twinguard_smoke_detector.read_attributes(
                [ATTR_SENSITIVITY], manufacturer=BOSCH_MANUFACTURER_CODE
            )
            await self.endpoints[1].twinguard_options.read_attributes(
                [ATTR_PRE_ALARM], manufacturer=BOSCH_MANUFACTURER_CODE
            )
            await self.endpoints[12].twinguard_setup.read_attributes(
                [ATTR_HEARTBEAT], manufacturer=BOSCH_MANUFACTURER_CODE
            )
        except Exception as ex:
            self.debug(f"Failed to read configured values: {ex}")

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
            5: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: zha.DeviceType.TEMPERATURE_SENSOR,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    TemperatureMeasurement.cluster_id,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                ],
            },
            6: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: zha.DeviceType.LIGHT_SENSOR,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    IlluminanceMeasurement.cluster_id,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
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
            8: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: 0x03F4,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    PressureMeasurement.cluster_id,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                ],
            },
            9: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: 0x03F0,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    RelativeHumidity.cluster_id,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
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
            5: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: zha.DeviceType.TEMPERATURE_SENSOR,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                ],
            },
            6: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: zha.DeviceType.LIGHT_SENSOR,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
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
            8: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: 0x03F4,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    PressureMeasurement.cluster_id,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                ],
            },
            9: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: 0x03F0,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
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
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                ],
            },
        },
    }
