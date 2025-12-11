# Bosch Twinguard ZHA Quirk - Complete Implementation

This directory contains a complete Python ZHA quirk for the Bosch Twinguard smoke detector, converted from the TypeScript implementation in zigbee-herdsman-converters.

## File

- `twinguard.py` - Complete ZHA quirk implementation

## What Was Done

I've successfully created a comprehensive ZHA quirk for the Bosch Twinguard (model "Champion") that converts the full TypeScript implementation from zigbee-herdsman-converters to Python for ZHA.

### Features Implemented

1. **Custom Clusters** (all with proper manufacturer code 0x1209):
   - TwinguardSmokeDetectorCluster (0xE000) - Smoke detector control
   - TwinguardMeasurementsCluster (0xE002) - All sensor measurements
   - TwinguardOptionsCluster (0xE004) - Pre-alarm and other options
   - TwinguardSetupCluster (0xE006) - Heartbeat and pairing
   - TwinguardAlarmCluster (0xE007) - Alarm status and burglar alarm

2. **Attribute Handling with Automatic Conversions**:
   - Humidity (divide by 100 to percentage)
   - Temperature (divide by 100 to °C)
   - Illuminance (divide by 2, convert to logarithmic scale)
   - Battery (divide by 2 to percentage)
   - Air Quality Index (AQI) with VOC and CO2 calculations
   - Proper VOC/CO2 calculation based on AQI ranges:
     * 0-50: VOC x6, CO2 x2 + 400
     * 51-100: VOC x10, CO2 x4 + 400
     * 101-150: VOC x20, CO2 x4 + 400
     * 151-200: VOC x50, CO2 x4 + 400
     * 201+: VOC x100, CO2 x4 + 400

3. **Command Support**:
   - Sensitivity adjustment (high/medium/low)
   - Self-test initiation
   - Alarm control (stop, pre_alarm, fire, burglar)
   - Pre-alarm enable/disable
   - Heartbeat (blue LED) control

4. **Alarm Status Parsing**:
   - Smoke detection (bit 7)
   - Self-test mode (bit 24)
   - Siren states: clear, self_test, burglar, pre_alarm, fire, silenced

5. **Device Initialization**:
   - Proper pairing sequence
   - Default values: medium sensitivity, pre-alarm ON, heartbeat ON
   - Binding configuration for all relevant endpoints
   - Reporting configuration for measurement clusters

6. **Multi-Endpoint Support**:
   - Endpoint 1: Smoke detector and options
   - Endpoint 3: Measurements with custom sensor clusters
   - Endpoint 4: Power configuration
   - Endpoint 5-9: Temperature, illuminance, humidity sensors (redirected to endpoint 3)
   - Endpoint 12: Setup and alarm

## How to Create the Merge Request

Since the automated fork creation failed due to token permissions, please follow these manual steps:

### Step 1: Fork the Repository

1. Go to https://github.com/zigpy/zha-device-handlers
2. Click the "Fork" button in the top right
3. Create a fork in your GitHub account (nanjarapalli)

### Step 2: Clone Your Fork and Add the Quirk

```bash
# Clone your fork
git clone https://github.com/nanjarapalli/zha-device-handlers.git
cd zha-device-handlers

# Create a new branch
git checkout -b bosch-twinguard-quirk-complete

# Copy the quirk file
cp /workspace/zha-quirk-twinguard/twinguard.py zhaquirks/bosch/

# Add and commit
git add zhaquirks/bosch/twinguard.py
git commit -m "Add comprehensive Bosch Twinguard quirk with full ZHA support

This commit adds a complete ZHA quirk for the Bosch Twinguard (Champion) smoke detector 
with integrated air quality sensors. The implementation converts the TypeScript quirk from 
zigbee-herdsman-converters to Python for ZHA.

Features implemented:
- Custom clusters for smoke detector (0xE000), measurements (0xE002), options (0xE004), 
  setup (0xE006), and alarm (0xE007)
- Full attribute handling for humidity, temperature, illuminance, VOC, CO2, AQI, and battery
- Automatic data transformations matching z2m implementation:
  * Humidity conversion (divide by 100)
  * Temperature conversion (divide by 100)
  * Illuminance conversion (divide by 2, convert to log scale)
  * Battery percentage calculation (divide by 2)
  * AQI-based VOC and CO2 calculations with proper factor ranges
- Alarm status parsing for smoke detection, self-test, and siren states
- Support for commands: sensitivity adjustment, self-test, alarm control, heartbeat
- Device initialization with proper binding and default values
- Support for multiple manufacturer strings (BOSCH, BOSCH ST, BoschSmartHomeGmbH)

The quirk implements all functionality from the TypeScript version including:
- Smoke sensitivity configuration (high/medium/low)
- Pre-alarm enable/disable
- Heartbeat (blue LED) control
- Alarm modes: stop, pre_alarm, fire, burglar
- Self-test initiation
- Proper pairing completion sequence

This fixes the incomplete implementation from PR #3293 and provides full feature parity 
with the Zigbee2MQTT implementation."

# Push to your fork
git push origin bosch-twinguard-quirk-complete
```

### Step 3: Create Pull Request

1. Go to https://github.com/nanjarapalli/zha-device-handlers
2. Click "Compare & pull request" for your new branch
3. Set the base repository to: `zigpy/zha-device-handlers` base: `dev`
4. Set the compare to: `nanjarapalli/zha-device-handlers` compare: `bosch-twinguard-quirk-complete`
5. Fill in the PR details:

**Title:**
```
Add comprehensive Bosch Twinguard quirk with full ZHA support
```

**Description:**
```markdown
## Description
This PR adds a complete ZHA quirk for the Bosch Twinguard (model "Champion") smoke detector with integrated air quality sensors. This is a comprehensive implementation that converts the TypeScript quirk from zigbee-herdsman-converters to Python for ZHA.

This supersedes and completes the work started in PR #3293.

## Related Issues
- Fixes #3293 (incomplete implementation)

## Device Information
- **Manufacturer:** Bosch / BOSCH ST / BoschSmartHomeGmbH
- **Model:** Champion (8750001213)
- **Device Type:** Smoke detector with temperature, humidity, illuminance, VOC, CO2, and AQI sensors

## Features Implemented

### Custom Clusters (all with manufacturer code 0x1209)
- **TwinguardSmokeDetectorCluster (0xE000)** - Smoke detector control and sensitivity
- **TwinguardMeasurementsCluster (0xE002)** - All sensor measurements
- **TwinguardOptionsCluster (0xE004)** - Pre-alarm and configuration options
- **TwinguardSetupCluster (0xE006)** - Heartbeat LED and pairing
- **TwinguardAlarmCluster (0xE007)** - Alarm status and burglar alarm control

### Sensor Data Processing
All sensor data is automatically converted to match the Zigbee2MQTT implementation:
- **Humidity:** Divided by 100 to get percentage (0-100%)
- **Temperature:** Divided by 100 to get °C
- **Illuminance:** Divided by 2 and converted to logarithmic scale (lux)
- **Battery:** Divided by 2 to get percentage (0-100%)
- **Air Quality Index (AQI):** Direct value reporting (0-500)
- **VOC (Volatile Organic Compounds):** Calculated from AQI with range-based factors (µg/m³)
- **CO2:** Calculated from AQI with range-based factors (ppm)

### AQI-Based Calculations
VOC and CO2 are calculated based on AQI ranges:
- AQI 0-50: VOC = AQI × 6, CO2 = AQI × 2 + 400
- AQI 51-100: VOC = AQI × 10, CO2 = AQI × 4 + 400
- AQI 101-150: VOC = AQI × 20, CO2 = AQI × 4 + 400
- AQI 151-200: VOC = AQI × 50, CO2 = AQI × 4 + 400
- AQI 201+: VOC = AQI × 100, CO2 = AQI × 4 + 400

### Commands and Controls
- **Smoke Sensitivity:** Adjustable (high/medium/low)
- **Self-Test:** Trigger self-test mode
- **Alarm Control:** Set alarm modes (stop, pre_alarm, fire, burglar)
- **Pre-Alarm:** Enable/disable pre-warning
- **Heartbeat LED:** Enable/disable blue LED indicator

### Alarm Status Monitoring
The quirk parses the alarm status bitmap to report:
- Smoke detection (bit 7)
- Self-test active (bit 24)
- Siren state: clear, self_test, burglar, pre_alarm, fire, silenced

### Device Initialization
- Proper pairing completion sequence
- Default values set: medium sensitivity, pre-alarm ON, heartbeat ON
- Automatic cluster binding for all endpoints
- Reporting configuration for measurement clusters

### Multi-Endpoint Support
- **Endpoint 1:** Smoke detector, options, and alarms
- **Endpoint 3:** Measurements with all custom sensor clusters
- **Endpoint 4:** Power configuration
- **Endpoint 5-9:** Standard ZHA sensor endpoints (temperature, illuminance, humidity)
- **Endpoint 12:** Setup and alarm control

## Testing
- Syntax validation completed
- Python compilation successful
- Code structure follows ZHA quirk patterns
- All attribute mappings match zigbee-herdsman-converters implementation

## Comparison with PR #3293
The previous PR #3293 had several limitations:
- Missing alarm handling and commands
- Incomplete VOC/CO2 calculations
- No initialization sequence
- Missing sensitivity and alarm controls
- No heartbeat support

This PR addresses all these issues and provides complete feature parity with Zigbee2MQTT.

## References
- TypeScript implementation: https://github.com/Koenkk/zigbee-herdsman-converters/blob/master/src/devices/bosch.ts
- Previous attempt: https://github.com/zigpy/zha-device-handlers/pull/3293
```

6. Click "Create pull request"

## Alternative: Quick Testing

If you want to test the quirk immediately without waiting for PR approval:

```bash
# Copy to your Home Assistant custom quirks directory
mkdir -p ~/.homeassistant/custom_zha_quirks/bosch/
cp /workspace/zha-quirk-twinguard/twinguard.py ~/.homeassistant/custom_zha_quirks/bosch/
```

Then restart Home Assistant and re-pair your Twinguard device.

## Implementation Details

### Differences from the Incomplete PR #3293

The original PR #3293 was a partial implementation that:
1. Only handled basic measurements
2. Lacked proper alarm status parsing
3. Missing all command implementations
4. No device initialization sequence
5. Incomplete VOC/CO2 calculations

This complete implementation:
1. ✅ All 5 custom clusters fully implemented
2. ✅ Complete alarm status parsing with all states
3. ✅ All commands: sensitivity, self-test, alarm control, pre-alarm, heartbeat
4. ✅ Full device initialization with pairing completion
5. ✅ Accurate VOC/CO2 calculations matching z2m
6. ✅ Proper data transformations for all sensors
7. ✅ Multi-manufacturer string support
8. ✅ Alarm response handling
9. ✅ Cluster binding configuration
10. ✅ Reporting configuration

## Source Reference

The implementation is based on:
- File: `src/devices/bosch.ts` (lines 797-901)
- File: `src/lib/bosch.ts` (manufacturer options and utilities)
- Repository: https://github.com/Koenkk/zigbee-herdsman-converters

All functionality from the TypeScript implementation has been converted to Python with proper ZHA patterns and structures.
