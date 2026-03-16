#!/usr/bin/env python3
"""
ADS1115 Sensor Calibration Script
Enhanced calibration tool for high-precision ADS1115 ADC
"""

import os
import yaml
import time
from src.sensors.ads1115_driver import ADS1115

def load_config():
    cfg_path = os.path.join(os.path.dirname(__file__), "config", "config.yaml")
    with open(cfg_path) as f:
        return yaml.safe_load(f)

def get_sensor_readings(adc, channel, sensor_name, num_readings=20):
    """Get multiple sensor readings for averaging with ADS1115 precision"""
    readings = []
    print(f"📊 Taking {sensor_name} readings with ADS1115...")
    
    for i in range(num_readings):
        try:
            raw = adc.read_raw(channel)
            voltage = adc.read_voltage(channel)
            readings.append((raw, voltage))
            print(f"  Reading {i+1:2d}: Raw={raw:5d}, Voltage={voltage:.4f}V")
            time.sleep(0.2)  # Faster sampling with ADS1115
        except Exception as e:
            print(f"  Error reading {i+1}: {e}")
    
    if readings:
        avg_raw = sum(r[0] for r in readings) / len(readings)
        avg_voltage = sum(r[1] for r in readings) / len(readings)
        std_voltage = (sum((r[1] - avg_voltage)**2 for r in readings) / len(readings))**0.5
        return avg_raw, avg_voltage, std_voltage
    return None, None, None

def calibrate_sensor(sensor_name, channel, adc):
    """Calibrate a specific sensor"""
    print(f"\n🧪 Calibrating {sensor_name.upper()} Sensor")
    print("=" * 50)
    
    # Get current readings
    print(f"🔍 Current {sensor_name} sensor readings:")
    raw, voltage, std = get_sensor_readings(adc, channel, sensor_name)
    
    if raw is None:
        print(f"❌ Failed to read {sensor_name} sensor. Check connections.")
        return False
    
    print(f"\n📈 Average readings:")
    print(f"   Raw ADC: {raw:.1f}")
    print(f"   Voltage: {voltage:.4f}V")
    print(f"   Std Dev: {std:.4f}V (lower is better)")
    print(f"   Resolution: {voltage/raw*1000:.2f}mV per step")
    
    # Show current calibration
    print(f"\n⚙️  Current calibration:")
    cal_path = os.path.join(os.path.dirname(__file__), "config", "calibration.yaml")
    try:
        with open(cal_path) as f:
            cal_data = yaml.safe_load(f)
        sensor_cal = cal_data.get(sensor_name, {})
        print(f"   Formula: {sensor_name} = {sensor_cal.get('a', 'N/A')} * voltage + {sensor_cal.get('b', 'N/A')}")
        if sensor_cal.get('a') and sensor_cal.get('b'):
            current_value = sensor_cal.get('a') * voltage + sensor_cal.get('b')
            print(f"   Current calculated {sensor_name}: {current_value:.3f}")
    except Exception as e:
        print(f"   Error reading calibration: {e}")
    
    print(f"\n🎯 Calibration Options for {sensor_name}:")
    print("1. Two-point calibration (recommended)")
    print("2. Single-point calibration")
    print("3. Manual formula entry")
    print("4. Reset to default")
    print("5. Skip this sensor")
    
    choice = input(f"\nSelect option for {sensor_name} (1-5): ").strip()
    
    if choice == "1":
        return two_point_calibration(sensor_name, channel, adc, voltage)
    elif choice == "2":
        return single_point_calibration(sensor_name, channel, adc, voltage)
    elif choice == "3":
        return manual_calibration(sensor_name)
    elif choice == "4":
        return reset_calibration(sensor_name)
    elif choice == "5":
        print(f"⏭️  Skipping {sensor_name} calibration")
        return True
    else:
        print("Invalid choice")
        return False

def two_point_calibration(sensor_name, channel, adc, current_voltage):
    """Two-point calibration using known values"""
    print(f"\n🎯 Two-Point Calibration for {sensor_name.upper()}")
    
    if sensor_name == 'ph':
        print("You'll need two known pH solutions (e.g., pH 4.0 and pH 7.0)")
    elif sensor_name == 'tds':
        print("You'll need two known TDS solutions (e.g., 100ppm and 500ppm)")
    elif sensor_name == 'turbidity':
        print("You'll need two known turbidity levels (e.g., clear water and cloudy water)")
    
    print()
    
    # First point
    print(f"📋 First calibration point:")
    value1 = float(input(f"Enter known {sensor_name} value: "))
    print(f"Apply {sensor_name} = {value1} solution and press Enter...")
    input()
    
    raw1, voltage1, std1 = get_sensor_readings(adc, channel, sensor_name)
    print(f"Voltage for {sensor_name} = {value1}: {voltage1:.4f}V (±{std1:.4f}V)")
    
    # Second point
    print(f"\n📋 Second calibration point:")
    value2 = float(input(f"Enter known {sensor_name} value: "))
    print(f"Apply {sensor_name} = {value2} solution and press Enter...")
    input()
    
    raw2, voltage2, std2 = get_sensor_readings(adc, channel, sensor_name)
    print(f"Voltage for {sensor_name} = {value2}: {voltage2:.4f}V (±{std2:.4f}V)")
    
    # Calculate calibration coefficients
    if voltage1 != voltage2:
        a = (value2 - value1) / (voltage2 - voltage1)
        b = value1 - a * voltage1
        
        print(f"\n📊 Calculated calibration:")
        print(f"   Formula: {sensor_name} = {a:.6f} * voltage + {b:.6f}")
        
        # Test the calibration
        test_value1 = a * voltage1 + b
        test_value2 = a * voltage2 + b
        print(f"   Test: {value1} → {test_value1:.3f}, {value2} → {test_value2:.3f}")
        
        return save_calibration(sensor_name, a, b)
    else:
        print("❌ Error: Both voltages are the same. Check sensor.")
        return False

def single_point_calibration(sensor_name, channel, adc, current_voltage):
    """Single-point calibration"""
    print(f"\n🎯 Single-Point Calibration for {sensor_name.upper()}")
    
    if sensor_name == 'ph':
        known_value = float(input("Enter known pH value (e.g., 7.0 for drinking water): "))
    elif sensor_name == 'tds':
        known_value = float(input("Enter known TDS value (e.g., 150 for drinking water): "))
    elif sensor_name == 'turbidity':
        known_value = float(input("Enter known turbidity value: "))
    
    # Calculate offset (assume slope = 1)
    b = known_value - current_voltage
    a = 1.0
    
    print(f"\n📊 Calculated calibration:")
    print(f"   Formula: {sensor_name} = {a:.6f} * voltage + {b:.6f}")
    print(f"   Offset: {b:.6f}")
    
    return save_calibration(sensor_name, a, b)

def manual_calibration(sensor_name):
    """Manual calibration formula entry"""
    print(f"\n🎯 Manual Calibration for {sensor_name.upper()}")
    print("Enter calibration coefficients manually")
    print()
    
    a = float(input("Enter slope (a): "))
    b = float(input("Enter offset (b): "))
    
    print(f"\n📊 Your calibration:")
    print(f"   Formula: {sensor_name} = {a:.6f} * voltage + {b:.6f}")
    
    return save_calibration(sensor_name, a, b)

def reset_calibration(sensor_name):
    """Reset to default calibration"""
    print(f"\n🔄 Resetting {sensor_name} to default calibration")
    print(f"   Formula: {sensor_name} = 1.0 * voltage + 0.0")
    
    return save_calibration(sensor_name, 1.0, 0.0)

def save_calibration(sensor_name, a, b):
    """Save calibration to file"""
    cal_path = os.path.join(os.path.dirname(__file__), "config", "calibration.yaml")
    
    try:
        # Load existing calibration
        try:
            with open(cal_path) as f:
                cal_data = yaml.safe_load(f) or {}
        except:
            cal_data = {}
        
        # Update sensor calibration
        cal_data[sensor_name] = {'a': a, 'b': b}
        
        # Save back
        with open(cal_path, 'w') as f:
            yaml.dump(cal_data, f, default_flow_style=False)
        
        print(f"✅ {sensor_name.upper()} calibration saved to {cal_path}")
        return True
        
    except Exception as e:
        print(f"❌ Error saving {sensor_name} calibration: {e}")
        return False

def calibrate_all_sensors():
    """Calibrate all sensors with ADS1115"""
    print("🧪 ADS1115 Sensor Calibration Tool")
    print("=" * 50)
    print("This tool will help you calibrate all sensors with the high-precision ADS1115 ADC")
    print()
    
    # Load configuration
    cfg = load_config()
    
    # Initialize ADS1115
    adc = ADS1115(
        bus=cfg["adc"]["bus"],
        address=cfg["adc"]["address"],
        vref=cfg["adc"]["vref"]
    )
    
    ch = cfg["adc"]["channels"]
    
    print(f"📡 ADS1115 initialized: Address=0x{cfg['adc']['address']:02x}")
    print(f"🔌 Channels: pH={ch['ph']}, TDS={ch['tds']}, Turbidity={ch['turbidity']}")
    print()
    
    # Calibrate each sensor
    sensors = [
        ('ph', ch['ph'], 'pH'),
        ('tds', ch['tds'], 'TDS'),
        ('turbidity', ch['turbidity'], 'Turbidity')
    ]
    
    success_count = 0
    for sensor_name, channel, display_name in sensors:
        if calibrate_sensor(sensor_name, channel, adc):
            success_count += 1
        print()
    
    print("🏁 Calibration Summary")
    print("=" * 30)
    print(f"Successfully calibrated: {success_count}/{len(sensors)} sensors")
    
    if success_count == len(sensors):
        print("✅ All sensors calibrated successfully!")
        print("🔄 Restart your application to use the new calibrations")
    else:
        print("⚠️  Some sensors were not calibrated. Check connections and try again.")
    
    return success_count == len(sensors)

if __name__ == "__main__":
    calibrate_all_sensors()
