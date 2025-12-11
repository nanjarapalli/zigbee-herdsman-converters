"""Bosch Twinguard smoke detector with air quality sensors - Fixed endpoint matching."""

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
    CarbonMonoxideConcentration,
    IlluminanceMeasurement,
    PressureMeasurement,
    RelativeHumidity,
    TemperatureMeasurement,
)
from zigpy.zcl.clusters.security import IasZone

from zhaquirks import LocalDataCluster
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

        # Update corresponding standard clusters on endpoints 5, 6, 9
        if attrid == ATTR_HUMIDITY and value is not None:
            # Convert to percentage (divide by 100)
            humidity = value / 100.0
            if 0 <= humidity <= 100:
                # Update RelativeHumidity cluster on endpoint 9
                humidity_value = int(humidity * 100)
                self.endpoint.device.endpoints[9].relative_humidity._update_attribute(0x0000, humidity_value)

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
            
            # Store calculated values in custom attributes
            self._update_attribute(0x4010, iaq)  # AQI
            self._update_attribute(0x4011, voc_ppm)  # VOC
            self._update_attribute(0x4012, co2_ppm)  # CO2

        elif attrid == ATTR_TEMPERATURE and value is not None:
            # Convert to degrees Celsius (divide by 100)
            temperature = value / 100.0
            # Update TemperatureMeasurement cluster on endpoint 5
            self.endpoint.device.endpoints[5].temperature._update_attribute(0x0000, int(temperature * 100))

        elif attrid == ATTR_ILLUMINANCE and value is not None:
            # Convert to lux (divide by 2)
            illuminance_lux = value / 2.0
            # Update IlluminanceMeasurement cluster on endpoint 6
            if illuminance_lux > 0:
                log_illuminance = int(10000 * math.log10(illuminance_lux) + 1)
                self.endpoint.device.endpoints[6].illuminance._update_attribute(0x0000, log_illuminance)
            else:
                self.endpoint.device.endpoints[6].illuminance._update_attribute(0x0000, 0)

        elif attrid == ATTR_BATTERY and value is not None:
            # Convert to percentage (divide by 2)
            battery_pct = value / 2.0
            if 0 <= battery_pct <= 100:
                # Update PowerConfiguration cluster on endpoint 4 - battery percentage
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
            smoke = (value & (1 << 7)) > 0
            self_test = (value & (1 << 24)) > 0
            
            # Store parsed values
            self._update_attribute(0x5001, smoke)
            self._update_attribute(0x5002, self_test)


# LocalDataClusters for proper HA exposure

class CustomTemperatureMeasurement(TemperatureMeasurement, LocalDataCluster):
    """Custom temperature measurement cluster."""

    cluster_id = TemperatureMeasurement.cluster_id
    ep_attribute = "temperature"


class CustomRelativeHumidity(RelativeHumidity, LocalDataCluster):
    """Custom relative humidity cluster."""

    cluster_id = RelativeHumidity.cluster_id
    ep_attribute = "relative_humidity"


class CustomIlluminanceMeasurement(IlluminanceMeasurement, LocalDataCluster):
    """Custom illuminance measurement cluster."""

    cluster_id = IlluminanceMeasurement.cluster_id
    ep_attribute = "illuminance"


class CustomPowerConfiguration(PowerConfiguration, LocalDataCluster):
    """Custom power configuration cluster."""

    cluster_id = PowerConfiguration.cluster_id
    ep_attribute = "power"


class CustomAlarms(CustomCluster, Alarms):
    """Custom alarms cluster with response handling."""

    name = "Alarms"
    ep_attribute = "alarms"


class BoschTwinguard(CustomDevice):
    """Bosch Twinguard smoke detector with air quality sensors."""

    signature = {
        MODELS_INFO: [
            ("BOSCH", "Champion"),
            ("BOSCH ST", "Champion"),
            ("BoschSmartHomeGmbH", "Champion"),
        ],
        # MUST include ALL endpoints the device has!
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
            2: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: 0x0061,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    Groups.cluster_id,
                    Alarms.cluster_id,
                    0xE001,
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
            10: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: 0xF002,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    0xE005,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                ],
            },
            11: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: 0x03F2,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    CarbonMonoxideConcentration.cluster_id,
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
                    0xE003,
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
            2: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: 0x0061,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    Groups.cluster_id,
                    Alarms.cluster_id,
                    0xE001,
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
            5: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: zha.DeviceType.TEMPERATURE_SENSOR,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    CustomTemperatureMeasurement,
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
                    CustomIlluminanceMeasurement,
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
                    CustomRelativeHumidity,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                ],
            },
            10: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: 0xF002,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    0xE005,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                ],
            },
            11: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: 0x03F2,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    Identify.cluster_id,
                    CarbonMonoxideConcentration.cluster_id,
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
                    0xE003,
                    TwinguardSetupCluster,
                    TwinguardAlarmCluster,
                ],
                OUTPUT_CLUSTERS: [
                    Identify.cluster_id,
                ],
            },
        },
    }
