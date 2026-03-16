# ADS1115 and pH Sensor Setup Guide

## Hardware Connections

### ADS1115 ADC Module Pinout
```
ADS1115 Pin    →    Raspberry Pi Pin    →    Description
VDD           →    3.3V (Pin 1)        →    Power supply
GND           →    GND (Pin 6)         →    Ground
SCL           →    GPIO 3 (Pin 5)      →    I2C Clock
SDA           →    GPIO 2 (Pin 3)      →    I2C Data
ADDR          →    GND (Pin 6)         →    Sets I2C address to 0x48
ALERT         →    Not connected       →    Optional interrupt pin
A0            →    pH Sensor Signal    →    Analog input 0
A1            →    TDS Sensor Signal   →    Analog input 1
A2            →    Turbidity Sensor    →    Analog input 2
A3            →    Available          →    Analog input 3
```

### pH Sensor Connections
```
pH Sensor Pin  →    Connection
VCC           →    5V (Pin 2) - Most pH sensors require 5V
GND           →    GND (Pin 6)
Signal        →    ADS1115 A0 (Channel 0)
```

## Software Setup

### 1. Enable I2C Interface
```bash
sudo raspi-config
# Navigate to: Interfacing Options → I2C → Enable
# Reboot the Raspberry Pi
```

### 2. Install Required Libraries
```bash
pip install adafruit-circuitpython-ads1x15
pip install pyyaml
pip install flask flask-cors
```

### 3. Verify I2C Connection
```bash
# Check if ADS1115 is detected
i2cdetect -y 1
# Should show device at address 0x48
```

### 4. Test the Setup
```bash
cd /home/admin/pi2/BlueRootAi/src/sensors
python3 ads1115_driver.py
```

## Configuration

### config.yaml Settings
```yaml
adc:
  bus: 1
  address: 0x48      # I2C address of ADS1115
  vref: 4.096        # Reference voltage (±4.096V with gain=1)
  gain: 1            # PGA gain (1=±4.096V, 2=±2.048V, etc.)
  data_rate: 128     # Data rate in SPS (8-860)
  channels:
    ph: 0            # pH sensor on channel A0
    tds: 1           # TDS sensor on channel A1
    turbidity: 2     # Turbidity sensor on channel A2
  ph_settings:
    samples: 5       # Number of samples for stable reading
    delay: 0.1       # Delay between samples (seconds)
```

## pH Sensor Calibration

### 1. Run Calibration Tool
```bash
cd /home/admin/pi2/BlueRootAi/src/sensors
python3 ph_calibration.py
```

### 2. Two-Point Calibration (Recommended)
- Use pH 4.0 and pH 7.0 buffer solutions
- Follow the interactive prompts
- Calibration coefficients will be saved automatically

### 3. Three-Point Calibration (More Accurate)
- Use pH 4.0, pH 7.0, and pH 10.0 buffer solutions
- Provides better accuracy across the full pH range

### 4. Calibration File Format
The calibration is saved in `config/calibration.yaml`:
```yaml
ph:
  a: 3.03    # Slope coefficient
  b: 2.0     # Offset coefficient
```

## Usage Examples

### Basic pH Reading
```python
from sensors.ads1115_driver import ADS1115

# Initialize ADC
adc = ADS1115(bus=1, address=0x48)

# Read pH value
ph_value = adc.read_ph_stable(channel=0, samples=5, delay=0.1)
print(f"pH: {ph_value}")
```

### Raw Voltage Reading
```python
# Read raw voltage
voltage = adc.read_voltage(0)
print(f"Voltage: {voltage:.4f}V")
```

### Calibrated Reading
```python
# Read with calibration applied
ph_value = adc.read_calibrated(0, 'ph')
print(f"Calibrated pH: {ph_value}")
```

## Troubleshooting

### Common Issues

1. **"ADS1115 not detected"**
   - Check I2C is enabled: `sudo raspi-config`
   - Verify connections: `i2cdetect -y 1`
   - Check power supply (3.3V)

2. **"pH readings unstable"**
   - Increase number of samples in config
   - Check sensor connections
   - Ensure sensor is properly immersed
   - Wait for sensor to stabilize (2-3 minutes)

3. **"pH readings inaccurate"**
   - Recalibrate with fresh buffer solutions
   - Check temperature compensation
   - Verify sensor is not damaged

4. **"Permission denied"**
   - Add user to i2c group: `sudo usermod -a -G i2c $USER`
   - Reboot after adding to group

### Testing Commands
```bash
# Test I2C communication
i2cdetect -y 1

# Test ADC driver
python3 -c "from sensors.ads1115_driver import ADS1115; adc = ADS1115(); print(f'Raw: {adc.read_raw(0)}, Voltage: {adc.read_voltage(0):.3f}V')"

# Test pH calibration
python3 ph_calibration.py
```

## Performance Optimization

### For Better Stability
- Use lower data rates (8-64 SPS) for better noise rejection
- Increase number of samples for averaging
- Add longer delays between readings

### For Faster Response
- Use higher data rates (250-860 SPS)
- Reduce number of samples
- Use shorter delays

## Safety Notes

- Always rinse pH sensor with distilled water between measurements
- Store pH sensor in proper storage solution
- Handle buffer solutions carefully
- Ensure proper grounding of all components
- Use appropriate voltage levels (5V for pH sensor, 3.3V for ADC)
