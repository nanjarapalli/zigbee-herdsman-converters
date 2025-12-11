# Bosch Twinguard ZHA Quirk - Installation & Testing Guide

## Current Status

The quirk has been updated to version 2 (`twinguard_v2.py`) which includes:

✅ **Working:**
- Device pairing with ZHA
- Basic sensor readings (temperature, humidity, illuminance, battery)
- Custom cluster definitions
- LocalDataCluster implementation for proper HA exposure

⚠️ **Partially Working:**
- VOC sensor (showing as "Unknown" in HA)
- CO2 sensor (showing but might need calibration)
- Some sensors not appearing

❌ **Not Yet Visible in HA:**
- Sensitivity select (low/medium/high)
- Alarm mode select (stop/pre_alarm/fire/burglar)
- Pre-alarm switch
- Heartbeat switch  
- Self-test button
- Smoke binary sensor
- Siren state sensor
- AQI sensor

## Installation Steps

### Option 1: Custom Quirks Directory (Recommended for Testing)

1. **Create custom quirks directory:**
```bash
mkdir -p ~/.homeassistant/custom_zha_quirks
```

2. **Copy the quirk file:**
```bash
cp /workspace/zha-quirk-twinguard/twinguard_v2.py ~/.homeassistant/custom_zha_quirks/
```

3. **Configure Home Assistant** to use custom quirks:

Edit `~/.homeassistant/configuration.yaml`:
```yaml
zha:
  custom_quirks_path: /config/custom_zha_quirks/
  enable_quirks: true
```

4. **Restart Home Assistant**

5. **Remove and re-pair** the Twinguard device

### Option 2: Install in zha-quirks Package

If you want to install directly in the zha-quirks package:

```bash
# Find your zha-quirks installation
pip show zha-quirks

# Copy to bosch directory
cp /workspace/zha-quirk-twinguard/twinguard_v2.py /path/to/zhaquirks/bosch/twinguard.py

# Restart Home Assistant
```

## What You Should See in Home Assistant

### Currently Appearing:
- **Sensors:**
  - Temperature (°C)
  - Humidity (%)
  - Illuminance (lux)
  - Battery (%)
  - Pressure (might appear)

### Should Appear But May Be Missing:
- **Sensors:**
  - VOC (µg/m³)
  - CO2 (ppm)  
  - AQI (Air Quality Index)
  - Smoke (binary sensor)
  - Siren state

- **Controls (Switches):**
  - Pre-alarm enable/disable
  - Heartbeat LED enable/disable
  - Self-test trigger

- **Select/Dropdown:**
  - Smoke sensitivity (low/medium/high)
  - Alarm mode (stop/pre_alarm/fire/burglar)

## Troubleshooting

### Enable ZHA Debug Logging

Add to `configuration.yaml`:
```yaml
logger:
  default: info
  logs:
    zhaquirks: debug
    zhaquirks.bosch: debug
    zigpy.zcl: debug
    homeassistant.components.zha: debug
```

### Check ZHA Integration Logs

1. Go to **Settings** → **System** → **Logs**
2. Look for entries related to:
   - `zhaquirks.bosch.twinguard`
   - Device IEEE address: `0x000d6f0019b9872a`
   - Cluster initialization errors

### Common Issues

#### Issue: VOC sensor shows "Unknown"

**Diagnosis:**
- The VOC cluster (0x040C) might not be properly recognized by Home Assistant
- ZHA might not have a standard handler for this cluster

**Solution:**
Check the logs for cluster discovery messages. The quirk converts µg/m³ to ppm for the cluster, but HA might need additional configuration.

#### Issue: Switches/Selects Not Appearing

**Diagnosis:**
- Home Assistant discovers entities based on cluster IDs
- Multiple OnOff clusters on different endpoints might confuse the discovery
- Select entities require specific attribute types

**Solutions:**
1. Check if endpoint 1 and 12 are properly exposing OnOff clusters
2. Verify attribute types match what HA expects
3. Consider using ZHA's `select` entity platform for sensitivity/alarm mode

#### Issue: Sensors Showing Wrong Values

**Diagnosis:**
- Data conversion might be incorrect
- Zigbee spec expects different units

**Solutions:**
- Check Zigbee2MQTT "State" tab to see raw attribute values
- Compare with what HA is displaying
- Adjust conversion formulas in `_update_attribute` methods

## Comparing with Zigbee2MQTT

You can use Zigbee2MQTT alongside ZHA (with a second coordinator) to compare:

### Z2M Shows (from your screenshots):
- Temperature: 21.43°C
- Humidity: 42.21%
- VOC: 0 µg/m³
- CO2: 400 ppm
- AQI: 0
- Illuminance: 176 lx
- Battery: 100%
- Siren state: pre_alarm
- Sensitivity: high
- Pre alarm: ON
- Heartbeat: OFF

### ZHA Should Show:
- Same values for all sensors
- Pre-alarm as a switch (ON)
- Heartbeat as a switch (OFF)
- Sensitivity as a select (high)
- Alarm mode controls

## Next Steps for Full Functionality

To complete the quirk and get all entities in Home Assistant:

### 1. Add Missing Entity Registrations

The current implementation might need explicit entity hints. Consider updating to use ZHA's entity platform hints:

```python
from zigpy.quirks.v2 import EntityPlatform, EntityType
```

### 2. Test Cluster Discovery

Use ZHA's device page to check:
- **Clusters** tab: Verify all clusters are listed
- **State** tab: Check raw attribute values
- **Manage Zigbee Device**: Look for exposed endpoints

### 3. Create GitHub Issue

If entities still don't appear, create an issue at:
https://github.com/zigpy/zha-device-handlers/issues

Include:
- ZHA diagnostics file
- Debug logs showing cluster initialization
- Screenshots comparing with Z2M

## Verification Checklist

After installation and re-pairing:

- [ ] Device pairs successfully
- [ ] Temperature sensor appears with correct value
- [ ] Humidity sensor appears with correct value
- [ ] Illuminance sensor appears with correct value
- [ ] Battery sensor appears with correct value
- [ ] VOC sensor appears (even if "Unknown")
- [ ] CO2 sensor appears
- [ ] AQI sensor appears
- [ ] Smoke binary sensor appears
- [ ] Pre-alarm switch appears
- [ ] Heartbeat switch appears
- [ ] Self-test button/switch appears
- [ ] Sensitivity select appears
- [ ] Alarm mode control appears
- [ ] All values match Zigbee2MQTT

## File Versions

- **`twinguard.py`** - Original version (748 lines)
- **`twinguard_v2.py`** - Updated version with LocalDataCluster (975 lines)

Use `twinguard_v2.py` for testing.

## Questions or Issues?

If you encounter problems:

1. **Check this doc first** - Common issues are listed above
2. **Enable debug logging** - Provides detailed info
3. **Compare with Z2M** - Helps identify data conversion issues
4. **Check cluster discovery** - Verify endpoints and clusters
5. **Create detailed bug report** - Include logs and diagnostics

## Success Criteria

The quirk is working correctly when:

✅ All 10+ sensors appear in Home Assistant  
✅ All sensor values match Zigbee2MQTT  
✅ Switches can be toggled (pre-alarm, heartbeat)  
✅ Self-test can be triggered  
✅ Sensitivity can be changed (low/medium/high)  
✅ Alarm mode can be controlled  
✅ Device remains stable after restarts  

Current completion: **~40%** (basic pairing and some sensors)
