# Bosch Twinguard - Quick Start Guide

## 🚀 Immediate Action Required

Your device is pairing but most sensors/controls are missing. Here's what to do:

### Step 1: Install Updated Quirk (5 minutes)

```bash
# Copy to Home Assistant custom quirks directory
cp /workspace/zha-quirk-twinguard/twinguard_v2.py /config/custom_zha_quirks/

# If directory doesn't exist:
mkdir -p /config/custom_zha_quirks
```

### Step 2: Enable Debug Logging (2 minutes)

Add to `/config/configuration.yaml`:

```yaml
zha:
  custom_quirks_path: /config/custom_zha_quirks/
  enable_quirks: true

logger:
  default: warning
  logs:
    zhaquirks.bosch: debug
    zhaquirks.bosch.twinguard_v2: debug
    zigpy.zcl: debug
```

### Step 3: Re-pair Device (5 minutes)

1. In Home Assistant: **Settings** → **Devices & Services** → **ZHA**
2. Find Twinguard device, click the **3 dots** → **Delete**
3. **Restart Home Assistant**
4. Go to **ZHA** → **Add Device**  → **Add Device**
5. Put Twinguard in pairing mode (hold button for 10 seconds)
6. Wait for pairing to complete

### Step 4: Check What Appeared (2 minutes)

Go to the device page and check:

**Expected (working):**
- ✅ Battery sensor

**Should appear (might be missing):**
- ❓ Temperature sensor
- ❓ Humidity sensor
- ❓ Illuminance sensor
- ❓ VOC sensor (might show "Unknown")
- ❓ CO2 sensor
- ❓ AQI sensor

**Will definitely be missing (need more work):**
- ❌ Pre-alarm switch
- ❌ Heartbeat switch
- ❌ Self-test button
- ❌ Sensitivity select
- ❌ Alarm mode select
- ❌ Smoke binary sensor

### Step 5: Collect Diagnostics (2 minutes)

On the device page:
1. Click **"Download Diagnostics"** button
2. Save the JSON file

### Step 6: Share Information

Please share with me:

1. **Screenshot of device page** showing what entities appeared
2. **ZHA diagnostics file** (JSON)
3. **Relevant log entries** from Settings → System → Logs
   - Filter for "twinguard" or "bosch"
   - Copy any ERROR or WARNING messages
   - Copy cluster initialization messages (DEBUG level)

## 📊 What Each File Does

| File | Purpose | When to Use |
|------|---------|-------------|
| `twinguard.py` | Original version | ❌ Don't use (incomplete) |
| `twinguard_v2.py` | Updated version | ✅ **Use this** |
| `INSTALLATION.md` | Detailed setup guide | For installation help |
| `STATUS_UPDATE.md` | Current status & diagnosis | Understand what's wrong |
| `QUICK_START.md` | This file | Get started quickly |
| `README.md` | PR instructions | For contributing to zigpy |

## 🔍 Quick Diagnosis

### If ONLY battery appears:
**Problem:** Quirk not loaded or device not using quirk  
**Solution:** Check logs for "quirk loaded" message

### If temperature/humidity appear:
**Problem:** Partial success! Some clusters working  
**Solution:** Good progress, need to expose remaining entities

### If VOC shows "Unknown":
**Problem:** Unit conversion issue or cluster not recognized  
**Solution:** Check cluster ID 0x040C in diagnostics

### If NO sensors appear (only device):
**Problem:** Quirk failed to load or major error  
**Solution:** Check logs for error messages during pairing

## 📝 What to Tell Me

For fastest resolution, please provide:

1. **Home Assistant version:** (Settings → About)
2. **ZHA integration version:** (check in integrations page)
3. **What appears:** Screenshot of device page
4. **Diagnostics file:** Downloaded JSON file
5. **Log snippet:** Any errors mentioning twinguard/bosch
6. **Zigbee coordinator:** Which hardware (ConBee, Sonoff, etc.)

## ⏱️ Estimated Time to Full Fix

Based on diagnostics data:
- **If clusters appear correctly:** 1-2 hours to add entity hints
- **If clusters missing:** 2-4 hours to debug cluster exposure
- **If major issues:** May need zigpy maintainer help (1-2 days)

## 🎯 Success Criteria

You'll know it's fully working when you see:

**In Home Assistant Device Page:**
```
15+ entities including:
- 8 sensors (temp, humidity, VOC, CO2, AQI, lux, battery, smoke)
- 3 switches (pre-alarm, heartbeat, self-test)
- 2 selects (sensitivity, alarm mode)
- 1 binary sensor (smoke detection)
- 1 text sensor (siren state)
```

**And all values match what you see in Zigbee2MQTT!**

## 📞 Need Help?

I'm here to help! Please share:
- Diagnostics file
- Screenshots
- Log entries

And I'll:
- Identify the exact issue
- Update the quirk
- Get all entities working

Let's get your Twinguard fully functional! 🎉
