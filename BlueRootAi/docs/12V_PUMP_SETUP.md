# 12V Water Pump Setup Guide

## 🔧 Hardware Connections

### Required Components:
- **12V Water Pump** (2A+ capacity)
- **12V Power Supply** (2A+ recommended)
- **5V Relay Module** (10A+ contacts)
- **Jumper wires**
- **Optional: Flow sensor**

### Wiring Diagram:

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Raspberry Pi  │    │   Relay Module  │    │  12V Power      │
│                 │    │                 │    │  Supply         │
│ GPIO 17 ────────┼────┤ IN1             │    │                 │
│                 │    │                 │    │ + ──────────────┼─── 12V+
│ GND ────────────┼────┤ GND             │    │                 │
│                 │    │                 │    │ - ──────────────┼─── GND
│                 │    │ COM ────────────┼────┤                 │
│                 │    │ NO ─────────────┼────┤                 │
│                 │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                │
                        ┌───────▼───────┐
                        │  12V Water    │
                        │     Pump      │
                        │               │
                        │ + ────────────┼─── To Relay NO
                        │ - ────────────┼─── To Power Supply -
                        └───────────────┘
```

### Step-by-Step Connections:

1. **Power Supply Setup:**
   - Connect 12V power supply to mains
   - Connect power supply GND to relay GND
   - Connect power supply + to relay COM

2. **Raspberry Pi to Relay:**
   - GPIO 17 → Relay IN1 (control signal)
   - Pi GND → Relay GND (common ground - REQUIRED)
   - Pi 5V → Relay VCC (power for relay coil - REQUIRED!)
   
   ⚠️ **IMPORTANT:** The VCC connection is NOT optional! Without it, the relay LED will blink instead of staying solid. The relay needs external power (5V) to energize the coil, not just the GPIO control signal.

3. **Pump Connections:**
   - Pump + → Relay NO (Normally Open)
   - Pump - → Power Supply -

4. **Optional Flow Sensor:**
   - Connect flow sensor to GPIO pin (configure in config.yaml)
   - Provides pump monitoring and safety

## ⚙️ Configuration

### Update config.yaml:
```yaml
gpio:
  pump_pin: 17
  valve_pin: 27
  relay_active_high: false

pump_settings:
  max_runtime_minutes: 30    # Safety: max continuous runtime
  cooldown_minutes: 5        # Safety: cooldown between cycles
  flow_sensor_pin: null      # Optional: GPIO pin for flow sensor
```

## 🛡️ Safety Features

### Automatic Protections:
- **Maximum Runtime:** Auto-shutdown after 30 minutes (configurable)
- **Cooldown Period:** 5-minute cooldown between pump cycles
- **Flow Monitoring:** Optional flow sensor detection
- **Emergency Stop:** Manual emergency shutdown

### API Endpoints:
- `POST /api/control/pump` - Start/stop pump
- `GET /api/control/pump/status` - Get detailed pump status
- `GET /api/control/state` - Get all control states

### Pump Status Information:
```json
{
  "is_running": false,
  "is_available": true,
  "current_runtime_seconds": null,
  "total_runtime_seconds": 0,
  "cycle_count": 0,
  "cooldown_remaining_seconds": null,
  "flow_detected": null,
  "max_runtime_minutes": 30,
  "cooldown_minutes": 5
}
```

## 🧪 Testing

### 1. Test Hardware Connections:
```bash
# Test relay activation
cd /home/admin/pi2/BlueRootAi/src
python -c "
from controls.water_pump import WaterPump
pump = WaterPump(pump_pin=17)
print('Testing pump...')
pump.start()
import time
time.sleep(2)
pump.stop()
print('Test complete')
"
```

### 2. Test API:
```bash
# Start pump
curl -X POST http://localhost:5000/api/control/pump \
  -H "Content-Type: application/json" \
  -d '{"on": true}'

# Check status
curl http://localhost:5000/api/control/pump/status

# Stop pump
curl -X POST http://localhost:5000/api/control/pump \
  -H "Content-Type: application/json" \
  -d '{"on": false}'
```

## ⚠️ Safety Warnings

1. **Power Safety:**
   - Use proper 12V power supply with adequate current rating
   - Ensure all connections are secure before powering on
   - Use appropriate wire gauge for current requirements

2. **Water Safety:**
   - Test pump in safe environment first
   - Monitor for leaks and proper water flow
   - Ensure pump is properly submerged or primed

3. **Electrical Safety:**
   - Double-check all connections before powering on
   - Use relay module with adequate contact rating
   - Keep water away from electrical connections

4. **Software Safety:**
   - Pump has automatic safety shutdowns
   - Cooldown period prevents overheating
   - Monitor pump status through API

## 🔧 Troubleshooting

### Common Issues:

1. **Pump doesn't start:**
   - Check power supply voltage (should be 12V)
   - Verify relay connections
   - Check GPIO pin configuration

2. **Pump starts but no water:**
   - Check pump is properly submerged
   - Verify water lines are clear
   - Check for air locks

3. **Relay not switching / LED blinking:**
   - ⚠️ **MOST COMMON:** Missing VCC connection! Connect Pi 5V to Relay VCC
   - Check relay module power (5V on VCC terminal)
   - Verify GPIO pin number
   - Check relay_active_high setting
   - Ensure common ground (Pi GND to Relay GND)
   - See `RELAY_TROUBLESHOOTING.md` for detailed guide

4. **Safety shutdowns:**
   - Check max_runtime_minutes setting
   - Verify cooldown_period_minutes setting
   - Monitor pump status for issues

### Debug Commands:
```bash
# Check GPIO status
gpio readall

# Test relay manually
echo "17" > /sys/class/gpio/export
echo "out" > /sys/class/gpio/gpio17/direction
echo "1" > /sys/class/gpio/gpio17/value  # Turn on
echo "0" > /sys/class/gpio/gpio17/value  # Turn off
```
