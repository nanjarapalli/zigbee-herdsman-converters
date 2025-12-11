# Bosch Twinguard Endpoints Explained

## What Are Endpoints?

In Zigbee, **endpoints** are like "pins" or "ports" on the device - each one exposes different functionality. The Twinguard has **12 endpoints**, making it one of the most complex Zigbee devices.

Think of it like a device with 12 USB ports, each serving a different purpose.

## Complete Endpoint Map

```
Bosch Twinguard (Champion)
IEEE: 00:0d:6f:00:19:b9:87:2a
Model: 8750001213

        ┌─────────────────────────────────────┐
        │   BOSCH TWINGUARD SMOKE DETECTOR    │
        │          "Champion"                 │
        └─────────────────────────────────────┘
                        │
        ┌───────────────┴───────────────┐
        │                               │
    Endpoint 1                     Endpoint 2
   (Main Control)              (Secondary Control)
        │                               │
        ├─ Smoke Detector               ├─ Unknown Function
        ├─ Sensitivity Control          ├─ Cluster 0xE001
        ├─ Pre-alarm Settings           └─ Options Cluster
        └─ Alarms
                        │
        ┌───────────────┴───────────────┐
        │                               │
    Endpoint 3                     Endpoint 4
   (Measurements)                (Power/Battery)
        │                               │
        ├─ Temperature (raw)            ├─ Battery %
        ├─ Humidity (raw)               ├─ Battery Voltage
        ├─ Illuminance (raw)            └─ Low Battery Alert
        ├─ VOC/CO2/AQI (raw)
        └─ Pressure
                        │
        ┌───────────────┴───────────────┐
        │                               │
    Endpoint 5                     Endpoint 6
   (Temperature)                  (Illuminance)
        │                               │
        └─ Temperature Sensor           └─ Light Sensor
           (standard cluster)              (standard cluster)
                        │
        ┌───────────────┴───────────────┐
        │                               │
    Endpoint 7                     Endpoint 8
   (Poll Control)                 (Pressure)
        │                               │
        ├─ Check-in Timer               └─ Pressure Sensor
        ├─ Long Poll Interval              (standard cluster)
        └─ Short Poll Interval
                        │
        ┌───────────────┴───────────────┐
        │                               │
    Endpoint 9                     Endpoint 10
   (Humidity)                     (Unknown)
        │                               │
        └─ Humidity Sensor              └─ Cluster 0xE005
           (standard cluster)
                        │
        ┌───────────────┴───────────────┐
        │                               │
    Endpoint 11                    Endpoint 12
   (CO Monitor)                   (Setup/Alarm)
        │                               │
        └─ CO Concentration             ├─ Heartbeat LED Control
           (standard cluster)           ├─ Pairing Commands
                                        ├─ Alarm Status
                                        └─ Burglar Alarm
```

## Detailed Endpoint Breakdown

### 📍 Endpoint 1 - Main Control Hub
**Profile:** ZHA (0x0104)  
**Device Type:** 0x0060 (Unknown/Custom)  
**Purpose:** Primary smoke detector control and configuration

**Input Clusters:**
- `0x0000` - Basic (device info, manufacturer, model)
- `0x0003` - Identify (find device)
- `0x0004` - Groups (group management)
- `0x0009` - Alarms (alarm notifications)
- `0xE000` - **Twinguard Smoke Detector** (Bosch custom)
  - Sensitivity control (high/medium/low)
  - Self-test command
- `0xE004` - **Twinguard Options** (Bosch custom)
  - Pre-alarm enable/disable

**What it does:**
- Controls smoke detector sensitivity
- Triggers self-test mode
- Manages pre-alarm settings
- Sends alarm notifications

**Home Assistant Entities:**
- Sensitivity select (when fully implemented)
- Self-test button (when fully implemented)
- Pre-alarm switch (when fully implemented)

---

### 📍 Endpoint 2 - Secondary Control
**Profile:** ZHA (0x0104)  
**Device Type:** 0x0061 (Unknown/Custom)  
**Purpose:** Secondary control endpoint (exact function unclear)

**Input Clusters:**
- `0x0000` - Basic
- `0x0003` - Identify
- `0x0004` - Groups
- `0x0009` - Alarms
- `0xE001` - Unknown Bosch cluster
- `0xE004` - Twinguard Options

**What it does:**
- Appears to be a duplicate/backup of endpoint 1
- May be used for specific pairing sequences
- Exact purpose not documented in Zigbee2MQTT source

---

### 📍 Endpoint 3 - Sensor Data Hub ⭐
**Profile:** ZHA (0x0104)  
**Device Type:** 0xF000 (Unknown/Custom)  
**Purpose:** Central sensor data collection and processing

**Input Clusters:**
- `0x0000` - Basic
- `0x0003` - Identify
- `0xE002` - **Twinguard Measurements** (Bosch custom) ⭐⭐⭐

**Attributes in 0xE002:**
| Attribute ID | Name | Type | Description |
|--------------|------|------|-------------|
| `0x4000` | humidity | uint16 | Raw humidity × 100 |
| `0x4001` | unknown1 | uint16 | Unknown |
| `0x4002` | unknown2 | uint16 | Unknown |
| `0x4003` | airpurity | uint16 | **AQI value** (0-500) |
| `0x4004` | temperature | int16 | Raw temp × 100 (centidegrees) |
| `0x4005` | illuminance | uint16 | Raw lux × 2 |
| `0x4006` | battery | uint16 | Raw battery × 2 |
| `0x4007` | unknown3 | uint16 | Unknown |
| `0x4008` | unknown4 | uint16 | Unknown |
| `0x4009` | pressure | uint16 | Pressure (possibly) |
| `0x400A` | unknown6 | uint16 | Unknown |
| `0x400B` | unknown7 | uint16 | Unknown |
| `0x400C` | unknown8 | uint16 | Unknown |

**Data Flow:**
```
Endpoint 3 (raw data)
    │
    ├─► Temperature → Endpoint 5 (converted: ÷100 to °C)
    ├─► Humidity    → Endpoint 9 (converted: ÷100 to %)
    ├─► Illuminance → Endpoint 6 (converted: ÷2, log scale to lux)
    ├─► Battery     → Endpoint 4 (converted: ÷2 to %)
    │
    └─► AQI (0x4003)
         │
         ├─► Calculate VOC: AQI × factor (6-100) = µg/m³
         └─► Calculate CO2: AQI × factor (2-4) + 400 = ppm
```

**What it does:**
- Receives ALL raw sensor data from hardware
- Quirk intercepts and processes this data
- Distributes to appropriate endpoints for Home Assistant

**This is the MOST IMPORTANT endpoint!**

---

### 📍 Endpoint 4 - Power & Battery
**Profile:** ZHA (0x0104)  
**Device Type:** 0x0062 (Unknown/Custom)  
**Purpose:** Battery and power management

**Input Clusters:**
- `0x0000` - Basic
- `0x0001` - **Power Configuration** ⚡
  - Battery percentage (0-200, where 200 = 100%)
  - Battery voltage
  - Battery alarm state
- `0x0003` - Identify
- `0x0004` - Groups
- `0x0009` - Alarms

**What it does:**
- Reports battery percentage
- Alerts on low battery
- Receives battery data from Endpoint 3

**Home Assistant Entities:**
- ✅ Battery sensor (%)
- ✅ Battery voltage (V)
- ✅ Low battery alert

---

### 📍 Endpoint 5 - Temperature Sensor
**Profile:** ZHA (0x0104)  
**Device Type:** 0x0302 (Temperature Sensor)  
**Purpose:** Standard Zigbee temperature reporting

**Input Clusters:**
- `0x0000` - Basic
- `0x0003` - Identify
- `0x0402` - **Temperature Measurement** 🌡️
  - Measured value (centidegrees Celsius)
  - Min/max measured values

**Data Flow:**
```
Endpoint 3 receives: 2143 (raw, × 100)
    │
    └─► Quirk converts: 2143 ÷ 100 = 21.43°C
         │
         └─► Endpoint 5 receives: 2143 (centidegrees)
              │
              └─► Home Assistant displays: 21.43°C
```

**What it does:**
- Exposes temperature as standard Zigbee cluster
- Home Assistant automatically discovers as temperature sensor
- Updated by quirk when Endpoint 3 receives data

**Home Assistant Entities:**
- ✅ Temperature sensor (°C)

---

### 📍 Endpoint 6 - Light Sensor
**Profile:** ZHA (0x0104)  
**Device Type:** 0x0106 (Light Sensor)  
**Purpose:** Standard Zigbee illuminance reporting

**Input Clusters:**
- `0x0000` - Basic
- `0x0003` - Identify
- `0x0400` - **Illuminance Measurement** ☀️
  - Measured value (logarithmic scale)
  - Min/max measured values

**Data Flow:**
```
Endpoint 3 receives: 352 (raw, × 2)
    │
    └─► Quirk converts: 352 ÷ 2 = 176 lux
         │
         └─► Calculate log: 10000 × log10(176) + 1 = 22,458
              │
              └─► Endpoint 6 receives: 22,458 (log scale)
                   │
                   └─► Home Assistant displays: 176 lux
```

**What it does:**
- Exposes illuminance as standard Zigbee cluster
- Zigbee spec requires logarithmic scale
- Home Assistant converts back to lux automatically

**Home Assistant Entities:**
- ✅ Illuminance sensor (lux)

---

### 📍 Endpoint 7 - Poll Control
**Profile:** ZHA (0x0104)  
**Device Type:** 0x0010 (Remote Control)  
**Purpose:** Sleepy end device polling management

**Input Clusters:**
- `0x0000` - Basic
- `0x0003` - Identify
- `0x0020` - **Poll Control** 💤
  - Check-in interval
  - Long poll interval
  - Short poll interval

**Output Clusters:**
- `0x0003` - Identify
- `0x000A` - Time
- `0x0019` - OTA (Over-The-Air updates)

**What it does:**
- Manages how often device wakes up
- Controls communication intervals
- Enables OTA firmware updates
- Battery saving mechanism

**Home Assistant Entities:**
- None (internal communication only)

---

### 📍 Endpoint 8 - Pressure Sensor
**Profile:** ZHA (0x0104)  
**Device Type:** 0x03F4 (Pressure Sensor)  
**Purpose:** Atmospheric pressure measurement

**Input Clusters:**
- `0x0000` - Basic
- `0x0003` - Identify
- `0x0403` - **Pressure Measurement** 🌡️
  - Measured value (kilopascals)
  - Min/max measured values

**What it does:**
- Reports atmospheric pressure
- May be used for air quality calculations
- Not prominently featured in Z2M interface

**Home Assistant Entities:**
- ⚠️ Pressure sensor (might appear)

---

### 📍 Endpoint 9 - Humidity Sensor
**Profile:** ZHA (0x0104)  
**Device Type:** 0x03F0 (Humidity Sensor)  
**Purpose:** Standard Zigbee humidity reporting

**Input Clusters:**
- `0x0000` - Basic
- `0x0003` - Identify
- `0x0405` - **Relative Humidity Measurement** 💧
  - Measured value (percentage × 100)
  - Min/max measured values

**Data Flow:**
```
Endpoint 3 receives: 4221 (raw, × 100)
    │
    └─► Quirk converts: 4221 ÷ 100 = 42.21%
         │
         └─► Endpoint 9 receives: 4221 (× 100 as per spec)
              │
              └─► Home Assistant displays: 42.21%
```

**What it does:**
- Exposes humidity as standard Zigbee cluster
- Home Assistant automatically discovers as humidity sensor
- Updated by quirk when Endpoint 3 receives data

**Home Assistant Entities:**
- ✅ Humidity sensor (%)

---

### 📍 Endpoint 10 - Unknown Purpose
**Profile:** ZHA (0x0104)  
**Device Type:** 0xF002 (Unknown/Custom)  
**Purpose:** Unknown - possibly reserved for future use

**Input Clusters:**
- `0x0000` - Basic
- `0x0003` - Identify
- `0xE005` - Unknown Bosch cluster

**What it does:**
- Purpose not documented
- May be reserved for future firmware features
- Not used in Zigbee2MQTT implementation

---

### 📍 Endpoint 11 - CO Monitor
**Profile:** ZHA (0x0104)  
**Device Type:** 0x03F2 (Carbon Monoxide Sensor)  
**Purpose:** Carbon Monoxide concentration

**Input Clusters:**
- `0x0000` - Basic
- `0x0003` - Identify
- `0x040C` - **Carbon Monoxide Concentration** ⚠️
  - Measured value (parts per million)
  - Min/max measured values

**What it does:**
- Reports CO concentration
- Part of air quality monitoring
- May receive calculated values from Endpoint 3's AQI

**Home Assistant Entities:**
- ⚠️ CO sensor (when calculated from AQI)

---

### 📍 Endpoint 12 - Setup & Alarm Control
**Profile:** ZHA (0x0104)  
**Device Type:** 0x03F3 (Unknown/Custom)  
**Purpose:** Device setup, configuration, and alarm management

**Input Clusters:**
- `0x0000` - Basic
- `0x0003` - Identify
- `0xE003` - Unknown Bosch cluster
- `0xE006` - **Twinguard Setup** (Bosch custom)
  - Heartbeat LED control (ON/OFF)
  - Pairing completed command
  - Unknown setup attributes
- `0xE007` - **Twinguard Alarm** (Bosch custom)
  - Alarm status (32-bit bitmap)
  - Burglar alarm command
  - Smoke detection state
  - Self-test state
  - Siren state

**Alarm Status Bitmap (0x5000):**
```
Bit 7:  Smoke detected (0=no, 1=yes)
Bit 24: Self-test active (0=no, 1=yes)

Full Status Values:
0x00200020 = 2097184  → clear
0x01200020 = 18874400 → self_test
0x02200020 = 35651616 → burglar
0x00200102 = 2097282  → pre_alarm
0x00200101 = 2097281  → fire
0x00200040 = 2097216  → silenced
```

**What it does:**
- Manages device pairing process
- Controls heartbeat LED (blue indicator)
- Reports smoke detection state
- Manages alarm/siren states
- Handles burglar alarm mode

**Home Assistant Entities:**
- Heartbeat switch (when fully implemented)
- Smoke binary sensor (when fully implemented)
- Siren state sensor (when fully implemented)
- Alarm mode select (when fully implemented)

---

## Why So Many Endpoints?

**Design Philosophy:**

1. **Separation of Concerns:** Each function gets its own "port"
2. **Standard Compliance:** Endpoints 5, 6, 8, 9, 11 use standard Zigbee clusters for compatibility
3. **Custom Features:** Endpoints 1, 2, 3, 12 use Bosch-specific clusters for advanced features
4. **Data Flow:** Endpoint 3 receives raw data, distributes to standard endpoints
5. **Future Expansion:** Endpoints 2, 10 may be reserved for firmware updates

**Comparison:**

| Device | Endpoints | Complexity |
|--------|-----------|------------|
| Simple light bulb | 1 | Low |
| Smart plug | 1-2 | Low |
| Thermostat | 1-3 | Medium |
| **Twinguard** | **12** | **Very High** |

---

## How the Quirk Works

### Data Collection Flow:
```
1. Hardware Sensors
        ↓
2. Endpoint 3 (0xE002 cluster) ← RAW DATA
        ↓
3. Quirk Intercepts
        ├─► Converts temperature → Endpoint 5
        ├─► Converts humidity → Endpoint 9
        ├─► Converts illuminance → Endpoint 6
        ├─► Converts battery → Endpoint 4
        └─► Calculates VOC/CO2 from AQI
                ↓
4. Home Assistant Discovers Standard Clusters
        ├─► Temperature sensor (endpoint 5)
        ├─► Humidity sensor (endpoint 9)
        ├─► Illuminance sensor (endpoint 6)
        └─► Battery sensor (endpoint 4)
```

### Control Flow:
```
Home Assistant
        ↓
1. User sets sensitivity to "high"
        ↓
2. Quirk sends to Endpoint 1 (0xE000 cluster)
        ↓
3. Attribute 0x4003 = 0x01 (high)
        ↓
4. Device adjusts smoke sensor sensitivity
```

---

## Endpoint Discovery Process

When device pairs with ZHA:

1. **ZHA requests active endpoints:** "What endpoints do you have?"
2. **Device responds:** "I have endpoints 1-12"
3. **ZHA checks signature:** Does quirk match all 12 endpoints?
   - ❌ V1/V2: Only had 5 endpoints → **REJECTED**
   - ✅ V3: Has all 12 endpoints → **ACCEPTED**
4. **Quirk loads:** Custom clusters and data processing active
5. **Clusters initialize:** Each endpoint sets up its clusters
6. **Binding occurs:** Device tells ZHA when data changes
7. **Entities created:** Home Assistant discovers sensors/controls

---

## Critical Endpoints for Functionality

### 🔴 Critical (Must Work):
- **Endpoint 3** - All sensor data flows through here
- **Endpoint 1** - Smoke detection and configuration
- **Endpoint 12** - Alarm management

### 🟡 Important (Core Features):
- **Endpoint 4** - Battery monitoring
- **Endpoint 5** - Temperature sensor
- **Endpoint 6** - Light sensor
- **Endpoint 9** - Humidity sensor

### 🟢 Optional (Nice to Have):
- **Endpoint 7** - Poll control (works automatically)
- **Endpoint 8** - Pressure sensor
- **Endpoint 11** - CO sensor (calculated)
- **Endpoint 2, 10** - Unknown/reserved

---

## Troubleshooting by Endpoint

### No temperature sensor?
→ Check Endpoint 5 initialization  
→ Verify Endpoint 3 is sending data  
→ Check quirk's temperature conversion

### No humidity sensor?
→ Check Endpoint 9 initialization  
→ Verify Endpoint 3 is sending data  
→ Check quirk's humidity conversion

### Battery not updating?
→ Check Endpoint 4 Power Configuration cluster  
→ Verify Endpoint 3 is sending battery data  
→ Check quirk's battery conversion

### No smoke detection?
→ Check Endpoint 12 Alarm cluster  
→ Verify alarm status attribute (0x5000)  
→ Check bit 7 of alarm status

---

## Summary

The Bosch Twinguard's 12 endpoints represent a sophisticated multi-sensor design:

- **4 endpoints** for raw data and custom controls (1, 2, 3, 12)
- **5 endpoints** for standard sensor clusters (5, 6, 8, 9, 11)
- **1 endpoint** for power management (4)
- **1 endpoint** for polling (7)
- **1 endpoint** reserved/unknown (10)

Understanding this structure is crucial for:
- ✅ Getting the quirk to load (all endpoints must match)
- ✅ Understanding data flow
- ✅ Debugging sensor issues
- ✅ Adding new features
- ✅ Troubleshooting problems

**The V3 quirk now correctly defines all 12 endpoints, allowing it to load properly!** 🎉
