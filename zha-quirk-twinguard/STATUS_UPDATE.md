# Bosch Twinguard ZHA Quirk - Status Update

## Current Situation

Based on your screenshots, I can see:

### ✅ What's Working:
1. **Device Pairing**: Twinguard successfully pairs with ZHA
2. **Basic Connection**: Device is recognized as "Champion by BOSCH ST"
3. **Some Sensors**: Battery showing 100%
4. **Zigbee2MQTT**: Full functionality visible (all sensors, all controls)

### ❌ What's Missing in Home Assistant:
1. Most sensors not appearing (temperature, humidity, VOC, CO2, AQI, illuminance)
2. No switches (pre-alarm, heartbeat, self-test)
3. No select entities (sensitivity, alarm mode)
4. No binary sensors (smoke detection)

### 📊 Comparison:

| Feature | Zigbee2MQTT | Home Assistant/ZHA |
|---------|-------------|-------------------|
| Temperature | ✅ 21.43°C | ❌ Missing |
| Humidity | ✅ 42.21% | ❌ Missing |
| VOC | ✅ 0 µg/m³ | ❌ Shows "Unknown" |
| CO2 | ✅ 400 ppm | ❌ Missing |
| AQI | ✅ 0 | ❌ Missing |
| Illuminance | ✅ 176 lx | ❌ Missing |
| Battery | ✅ 100% | ✅ 100% |
| Smoke Detection | ✅ False | ❌ Missing |
| Siren State | ✅ pre_alarm | ❌ Missing |
| Alarm Control | ✅ 4 buttons | ❌ Missing |
| Self Test | ✅ Toggle | ❌ Missing |
| Sensitivity | ✅ high/med/low | ❌ Missing |
| Pre-alarm | ✅ ON/OFF | ❌ Missing |
| Heartbeat | ✅ ON/OFF | ❌ Missing |

## Root Cause Analysis

The issue is that **Home Assistant's ZHA integration doesn't automatically discover all entity types** from custom clusters. The quirk needs to:

1. **Use standard Zigbee cluster IDs** that Home Assistant recognizes
2. **Properly expose LocalDataClusters** for sensors
3. **Register entity hints** for switches and selects
4. **Map custom clusters** to standard ZHA entity platforms

## What I've Done

### Version 1 (`twinguard.py` - 748 lines):
- ✅ All 5 custom clusters defined
- ✅ Attribute definitions with proper types
- ✅ Data conversion logic (matches Z2M exactly)
- ✅ Command implementations
- ✅ Device initialization sequence
- ❌ BUT: Doesn't properly expose entities to Home Assistant

### Version 2 (`twinguard_v2.py` - 975 lines):
- ✅ All Version 1 features
- ✅ Added `LocalDataCluster` mixins
- ✅ Standard cluster wrappers (Temperature, Humidity, Illuminance, etc.)
- ✅ OnOff clusters for switches
- ✅ IasZone for smoke detection
- ✅ Better HA integration patterns
- ⚠️ BUT: Still missing some entity registrations

## What Needs to Be Done

To get full functionality in Home Assistant, the quirk needs **one of these approaches**:

### Approach 1: Use ZHA's V2 Quirks API (Recommended)

The newer quirks use `QuirkBuilder` with explicit entity hints:

```python
from zigpy.quirks.v2 import (
    QuirkBuilder,
    EntityPlatform,
    EntityType,
)
from zigpy.quirks.v2.homeassistant import UnitOfTemperature

(
    QuirkBuilder("BOSCH", "Champion")
    .adds(TwinguardMeasurementsCluster)
    .sensor(
        TwinguardMeasurementsCluster.cluster_id,
        TwinguardMeasurementsCluster.AttributeDefs.temperature.id,
        entity_type=EntityType.STANDARD,
        entity_platform=EntityPlatform.SENSOR,
        unit=UnitOfTemperature.CELSIUS,
        divisor=100,
    )
    .sensor(...)  # Add all other sensors
    .switch(...)  # Add switches
    .select(...)  # Add selects
    .binary_sensor(...)  # Add binary sensors
    .add_to_registry()
)
```

### Approach 2: Enhance Current Implementation

Add explicit entity metadata to clusters:

```python
class TwinguardMeasurementsCluster(CustomCluster):
    # ... existing code ...
    
    # Add ZHA entity hints
    _ENTITY_TYPE = EntityType.STANDARD
    _attr_temperature_entity = EntityPlatform.SENSOR
    _attr_humidity_entity = EntityPlatform.SENSOR
    # etc.
```

### Approach 3: Submit to zha-device-handlers

The maintainers can help identify what's preventing entity discovery. Create a PR with:
1. Current quirk code
2. ZHA diagnostics file from your device
3. Debug logs showing cluster initialization
4. Screenshots comparing Z2M vs ZHA

## Immediate Next Steps

### For You to Try:

1. **Install V2 Quirk:**
```bash
cp /workspace/zha-quirk-twinguard/twinguard_v2.py ~/.homeassistant/custom_zha_quirks/
```

2. **Enable Debug Logging:**
```yaml
# configuration.yaml
logger:
  logs:
    zhaquirks.bosch: debug
    zigpy.zcl: debug
```

3. **Re-pair Device:**
   - Remove from ZHA
   - Restart Home Assistant
   - Re-add device

4. **Check ZHA Device Page:**
   - Go to device in ZHA
   - Click "Manage Zigbee Device"
   - Check **"Clusters"** tab - should show all custom clusters
   - Check **"Signature"** tab - verify endpoints

5. **Collect Diagnostics:**
   - Click "Download Diagnostics" on ZHA device page
   - Share the JSON file

6. **Check Logs:**
   Look for:
   ```
   DEBUG (MainThread) [zhaquirks.bosch.twinguard] Initializing...
   DEBUG (MainThread) [zigpy.zcl] Cluster 0xe002 initialized
   ```

### For Me to Do (if you share diagnostics):

1. Analyze why entities aren't being discovered
2. Identify which clusters HA is seeing
3. Determine if entity hints are needed
4. Update quirk with proper entity registrations
5. Test with the exact same cluster structure your device reports

## Files in This Directory

```
/workspace/zha-quirk-twinguard/
├── twinguard.py          # Original version (748 lines)
├── twinguard_v2.py       # Updated with LocalDataClusters (975 lines) ⭐ USE THIS
├── README.md             # Fork and PR instructions for zigpy repo
├── SUMMARY.md            # Original implementation summary
├── INSTALLATION.md       # Installation and troubleshooting guide
└── STATUS_UPDATE.md      # This file
```

## Expected Timeline to Full Functionality

- **Quick fix (if lucky):** A few entity hints might be all that's needed → **1-2 hours**
- **Moderate effort:** Needs V2 API conversion → **4-6 hours**
- **Complex:** Requires custom entity discovery logic → **1-2 days**
- **With maintainer help:** Submit PR, get feedback → **1-2 weeks**

## Comparison with Other Devices

Your Twinguard is more complex than typical Zigbee devices because it has:

- **12 endpoints** (most devices: 1-3)
- **5 custom clusters** (most devices: 0-1)
- **15+ entities** (sensors + controls)
- **Complex data transformations** (AQI → VOC/CO2)
- **Multiple entity types** (sensors, switches, selects, binary sensors)

This complexity is why entity discovery isn't automatic.

## Success Examples

Devices that successfully expose many entities in ZHA:

1. **Aqara FP2** - Multiple sensors, one quirk, uses V2 API
2. **Bosch TRV** - Multiple controls, custom clusters, uses V2 API ✅
3. **Philips Hue** - Many features, vendor library, good entity exposure

Your device is **similar complexity to Bosch TRV**, which works great in ZHA using the V2 API.

## Recommended Path Forward

### Priority 1: Get Sensors Working (Most Important)
Focus on making these appear:
- Temperature
- Humidity  
- VOC
- CO2
- AQI
- Illuminance

These are the core functionality users need most.

### Priority 2: Get Switches Working
- Pre-alarm ON/OFF
- Heartbeat LED ON/OFF
- Self-test trigger

### Priority 3: Get Selects Working  
- Sensitivity (low/medium/high)
- Alarm mode (stop/pre_alarm/fire/burglar)

### Priority 4: Polish
- Smoke binary sensor
- Siren state sensor
- Proper icons and device classes

## Questions to Answer (Need Your Help)

To debug further, I need to know:

1. **What appears in ZHA's "Manage Zigbee Device" → "Clusters" tab?**
   - Are all custom clusters (0xE000, 0xE002, 0xE004, 0xE006, 0xE007) listed?
   - Are standard clusters (0x0001, 0x0402, 0x0405, etc.) listed?

2. **What appears in "Entities" section of the device page?**
   - Just battery?
   - Any diagnostic entities?

3. **What shows in debug logs when device initializes?**
   - Look for "cluster_id" mentions
   - Look for "endpoint" initialization
   - Look for any error messages

4. **Can you share the ZHA diagnostics file?**
   - This contains full cluster/endpoint structure
   - Shows exactly what ZHA sees from the device

## My Availability

I'm here to help complete this quirk! Once you:

1. Test `twinguard_v2.py`
2. Share ZHA diagnostics
3. Share relevant log entries

I can:

1. Identify the exact issue
2. Update the quirk with proper entity registrations
3. Test the changes (if I can simulate your device structure)
4. Create a working version that exposes all entities

## Expected End Result

When fully working, you should see in Home Assistant:

**Device Card:**
```
Bosch Twinguard
├── 🌡️ Temperature: 21.43°C
├── 💧 Humidity: 42.21%
├── 🌫️ VOC: 0 µg/m³
├── 💨 CO2: 400 ppm
├── 📊 Air Quality: 0 (Good)
├── ☀️ Illuminance: 176 lx
├── 🔋 Battery: 100%
├── 🔥 Smoke: Clear
├── 🚨 Siren: Pre-alarm
│
├── Switches:
│   ├── ⚠️ Pre-alarm: ON
│   ├── 💙 Heartbeat LED: OFF
│   └── 🧪 Self-test: [Trigger]
│
└── Settings:
    ├── 🎚️ Sensitivity: High
    └── 🚨 Alarm Mode: [Stop|Pre-alarm|Fire|Burglar]
```

We're currently at about **10% of full functionality**. Let's get to 100%! 🎯
