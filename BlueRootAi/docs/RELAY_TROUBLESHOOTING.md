# Relay Module Troubleshooting Guide

## 🔴 Blinking Red LED Issue (Navinex 7A/250VAC)

### Problem
The relay's red LED is blinking instead of staying solid when turned on.

### Root Cause
The blinking LED indicates the relay coil is **not receiving sufficient power** to fully activate. The relay is trying to switch but cannot latch properly.

### Solution: Missing VCC Power Connection

Most relay modules (including Navinex) require **TWO separate power connections**:

1. **Control Signal** (from GPIO) - 3.3V signal to tell relay when to switch
2. **VCC Power** (external power) - 5V power to actually energize the relay coil

### Required Connections

```
┌─────────────────┐    ┌─────────────────┐
│   Raspberry Pi  │    │  Navinex Relay  │
│                 │    │     Module      │
│ GPIO 17 ────────┼────┤ IN (or IN1)     │  ← Control signal
│                 │    │                 │
│ GND ────────────┼────┤ GND             │  ← Common ground (REQUIRED)
│                 │    │                 │
│ 5V ─────────────┼────┤ VCC             │  ← Power for relay coil (REQUIRED!)
│                 │    │                 │
└─────────────────┘    │ COM ────────────┼─── To load/pump
                       │ NO ─────────────┼─── To load/pump
                       │ NC ─────────────┼─── (Normally Closed, optional)
                       └─────────────────┘
```

### Step-by-Step Fix

1. **Connect Raspberry Pi 5V to Relay VCC:**
   - Find the **5V pin** on Raspberry Pi (Pin 2 or Pin 4 on GPIO header)
   - Connect it to the **VCC** terminal on your Navinex relay module
   - ⚠️ **This is REQUIRED** - the relay cannot work without this!

2. **Verify Common Ground:**
   - Connect Raspberry Pi **GND** (Pin 6, 9, 14, 20, 25, 30, 34, or 39) to relay **GND**
   - This must be connected for the circuit to work

3. **Verify Control Signal:**
   - Connect GPIO pin (e.g., GPIO 17 = Pin 11) to relay **IN** or **IN1**

### Power Requirements

- **VCC Voltage:** 5V (from Raspberry Pi 5V pin is usually sufficient)
- **VCC Current:** Typically 70-100mA per relay channel
- **Control Signal:** 3.3V from GPIO (this is fine, no need for 5V)

### Alternative: External 5V Power Supply

If Raspberry Pi 5V is insufficient or you want to isolate power:

```
External 5V Power Supply:
  + → Relay VCC
  - → Relay GND (also connect to Pi GND for common ground)
```

### Testing the Fix

After connecting VCC:

1. **Visual Check:**
   - LED should be **solid red** when relay is ON
   - LED should be **off** when relay is OFF
   - No more blinking!

2. **Test with Code:**
```python
from gpiozero import OutputDevice
import time

relay = OutputDevice(17, active_high=False, initial_value=False)

print("Turning relay ON...")
relay.on()
time.sleep(2)
print(f"Relay state: {relay.value}")

print("Turning relay OFF...")
relay.off()
time.sleep(2)
print(f"Relay state: {relay.value}")

relay.close()
```

3. **Listen for Click:**
   - You should hear a clear **click** when relay activates
   - If blinking, you might hear rapid clicking (relay trying to activate)

### Common Mistakes

❌ **Only connecting GPIO and GND** - Missing VCC power  
❌ **Using 3.3V pin instead of 5V** - Insufficient voltage  
❌ **No common ground** - Circuit won't work  
❌ **Loose connections** - Check all connections are secure  
❌ **Wrong active_high setting** - Check config.yaml

### Configuration Check

Verify your `config.yaml`:
```yaml
gpio:
  pump_pin: 17
  valve_pin: 27
  relay_active_high: false  # Most relay modules are active LOW
```

**Note:** Most relay modules (including Navinex) are **active LOW** (active_high: false), meaning:
- GPIO LOW (0V) = Relay ON
- GPIO HIGH (3.3V) = Relay OFF

If your relay works backwards, change `relay_active_high: true`

### Still Having Issues?

1. **Check relay module specifications:**
   - Some modules need 12V instead of 5V
   - Check the label on your Navinex module

2. **Measure voltages:**
   ```bash
   # Check 5V pin voltage
   # Should read ~5V between Pi 5V and GND
   ```

3. **Test relay module directly:**
   - Temporarily connect VCC to 5V and IN to GND
   - Relay should activate (LED solid, hear click)
   - If it doesn't, relay module may be faulty

4. **Check power supply:**
   - Raspberry Pi 5V pin can provide limited current
   - If multiple relays, consider external 5V supply

### Safety Notes

⚠️ **Never exceed relay contact ratings:**
- Your Navinex is rated for 7A/250VAC
- Ensure your load (pump, valve, etc.) is within these limits

⚠️ **Isolation:**
- Relay provides electrical isolation between Pi and high-voltage loads
- Keep all connections secure and insulated

