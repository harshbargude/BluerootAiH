#!/usr/bin/env python3
"""
pH Sensor Calibration Script for ADS1115
Calibrate your pH sensor using known pH solutions
"""

import os
import sys
import time
import yaml

# Add the src directory to the path so we can import our modules
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from sensors.ph_sensor_ads1115 import PH_Sensor_ADS1115

def load_config():
    """Load configuration from config.yaml"""
    cfg_path = os.path.join(os.path.dirname(__file__), "config", "config.yaml")
    try:
        with open(cfg_path) as f:
            return yaml.safe_load(f)
    except Exception as e:
        print(f"❌ Error loading config: {e}")
        return {}

def calibrate_ph_sensor():
    """Main calibration function"""
    print("🧪 pH Sensor Calibration Tool for ADS1115")
    print("=" * 50)
    print("This tool will help you calibrate your pH sensor")
    print("You'll need known pH solutions (e.g., pH 4.0, pH 7.0)")
    print()
    
    # Load configuration
    cfg = load_config()
    
    # Initialize pH sensor
    try:
        ph_sensor = PH_Sensor_ADS1115(
            i2c_address=cfg.get("adc", {}).get("address", 0x48),
            gain=cfg.get("adc", {}).get("gain", 1),
            data_rate=cfg.get("adc", {}).get("data_rate", 128)
        )
    except Exception as e:
        print(f"❌ Error initializing pH sensor: {e}")
        return False
    
    # Get sensor info
    info = ph_sensor.get_info()
    print("📊 Sensor Information:")
    for key, value in info.items():
        print(f"   {key}: {value}")
    print()
    
    # Test current readings
    print("🔍 Testing current pH readings:")
    for i in range(3):
        ph_data = ph_sensor.read_ph_detailed()
        print(f"Reading {i+1}: pH={ph_data['ph']}, Voltage={ph_data['voltage']:.4f}V, Status={ph_data['status']}")
        time.sleep(1)
    print()
    
    # Calibration options
    print("🎯 Calibration Options:")
    print("1. Single-point calibration (using drinking water pH ~7.0)")
    print("2. Two-point calibration (using pH 4.0 and pH 7.0 solutions)")
    print("3. Manual calibration (enter your own formula)")
    print("4. Reset to default calibration")
    print("5. Exit without calibration")
    
    choice = input("\nSelect option (1-5): ").strip()
    
    if choice == "1":
        return single_point_calibration(ph_sensor)
    elif choice == "2":
        return two_point_calibration(ph_sensor)
    elif choice == "3":
        return manual_calibration(ph_sensor)
    elif choice == "4":
        return reset_calibration(ph_sensor)
    elif choice == "5":
        print("👋 Exiting without calibration")
        return True
    else:
        print("❌ Invalid choice")
        return False

def single_point_calibration(ph_sensor):
    """Single-point calibration using drinking water"""
    print("\n🎯 Single-Point Calibration")
    print("This assumes your drinking water has pH = 7.0")
    print()
    
    # Get known pH value
    known_ph = float(input("Enter known pH value (e.g., 7.0 for drinking water): "))
    
    print(f"\n📋 Calibrating with pH = {known_ph}")
    print("Make sure your pH sensor is in the solution and press Enter...")
    input()
    
    # Take multiple readings for stability
    print("📊 Taking calibration readings...")
    voltages = []
    for i in range(10):
        voltage = ph_sensor.read_voltage()
        if voltage is not None:
            voltages.append(voltage)
            print(f"  Reading {i+1}: {voltage:.4f}V")
        time.sleep(0.2)
    
    if not voltages:
        print("❌ Failed to get voltage readings")
        return False
    
    # Calculate average voltage
    avg_voltage = sum(voltages) / len(voltages)
    print(f"\n📈 Average voltage: {avg_voltage:.4f}V")
    
    # Calculate calibration coefficients
    # For single-point calibration: pH = voltage + offset
    # offset = known_ph - voltage
    a = 1.0  # slope = 1
    b = known_ph - avg_voltage  # offset
    
    print(f"\n📊 Calculated calibration:")
    print(f"   Formula: pH = {a:.3f} * voltage + {b:.3f}")
    print(f"   Offset: {b:.3f}")
    
    # Test the calibration
    test_ph = a * avg_voltage + b
    print(f"   Test: {avg_voltage:.4f}V → pH {test_ph:.2f}")
    
    # Save calibration
    return save_calibration(ph_sensor, a, b)

def two_point_calibration(ph_sensor):
    """Two-point calibration using two known pH solutions"""
    print("\n🎯 Two-Point Calibration")
    print("You'll need two known pH solutions (e.g., pH 4.0 and pH 7.0)")
    print()
    
    # First point
    print("📋 First calibration point:")
    ph1 = float(input("Enter first known pH value (e.g., 4.0): "))
    print(f"Dip sensor in pH {ph1} solution and press Enter...")
    input()
    
    print("📊 Taking readings for first point...")
    voltages1 = []
    for i in range(10):
        voltage = ph_sensor.read_voltage()
        if voltage is not None:
            voltages1.append(voltage)
            print(f"  Reading {i+1}: {voltage:.4f}V")
        time.sleep(0.2)
    
    if not voltages1:
        print("❌ Failed to get voltage readings for first point")
        return False
    
    avg_voltage1 = sum(voltages1) / len(voltages1)
    print(f"Average voltage for pH {ph1}: {avg_voltage1:.4f}V")
    
    # Second point
    print(f"\n📋 Second calibration point:")
    ph2 = float(input("Enter second known pH value (e.g., 7.0): "))
    print(f"Dip sensor in pH {ph2} solution and press Enter...")
    input()
    
    print("📊 Taking readings for second point...")
    voltages2 = []
    for i in range(10):
        voltage = ph_sensor.read_voltage()
        if voltage is not None:
            voltages2.append(voltage)
            print(f"  Reading {i+1}: {voltage:.4f}V")
        time.sleep(0.2)
    
    if not voltages2:
        print("❌ Failed to get voltage readings for second point")
        return False
    
    avg_voltage2 = sum(voltages2) / len(voltages2)
    print(f"Average voltage for pH {ph2}: {avg_voltage2:.4f}V")
    
    # Calculate calibration coefficients
    if avg_voltage1 == avg_voltage2:
        print("❌ Error: Both voltages are the same. Check sensor.")
        return False
    
    # Linear calibration: pH = a * voltage + b
    # a = (ph2 - ph1) / (voltage2 - voltage1)
    # b = ph1 - a * voltage1
    a = (ph2 - ph1) / (avg_voltage2 - avg_voltage1)
    b = ph1 - a * avg_voltage1
    
    print(f"\n📊 Calculated calibration:")
    print(f"   Formula: pH = {a:.6f} * voltage + {b:.6f}")
    
    # Test the calibration
    test_ph1 = a * avg_voltage1 + b
    test_ph2 = a * avg_voltage2 + b
    print(f"   Test: pH {ph1} → {test_ph1:.2f}, pH {ph2} → {test_ph2:.2f}")
    
    # Save calibration
    return save_calibration(ph_sensor, a, b)

def manual_calibration(ph_sensor):
    """Manual calibration formula entry"""
    print("\n🎯 Manual Calibration")
    print("Enter calibration coefficients manually")
    print()
    
    a = float(input("Enter slope (a): "))
    b = float(input("Enter offset (b): "))
    
    print(f"\n📊 Your calibration:")
    print(f"   Formula: pH = {a:.6f} * voltage + {b:.6f}")
    
    # Test with current reading
    voltage = ph_sensor.read_voltage()
    if voltage is not None:
        test_ph = a * voltage + b
        print(f"   Test: {voltage:.4f}V → pH {test_ph:.2f}")
    
    return save_calibration(ph_sensor, a, b)

def reset_calibration(ph_sensor):
    """Reset to default calibration"""
    print("\n🔄 Resetting to default calibration")
    print("   Formula: pH = 1.0 * voltage + 0.0")
    
    return save_calibration(ph_sensor, 1.0, 0.0)

def save_calibration(ph_sensor, a, b):
    """Save calibration to file"""
    cal_path = os.path.join(os.path.dirname(__file__), "config", "calibration.yaml")
    
    try:
        # Load existing calibration
        try:
            with open(cal_path) as f:
                cal_data = yaml.safe_load(f) or {}
        except:
            cal_data = {}
        
        # Update pH calibration
        cal_data['ph'] = {'a': a, 'b': b}
        
        # Save back
        with open(cal_path, 'w') as f:
            yaml.dump(cal_data, f, default_flow_style=False)
        
        print(f"✅ Calibration saved to {cal_path}")
        
        # Test the new calibration
        print("\n🧪 Testing new calibration:")
        ph_data = ph_sensor.read_ph_detailed()
        print(f"   pH: {ph_data['ph']}")
        print(f"   Voltage: {ph_data['voltage']:.4f}V")
        print(f"   Status: {ph_data['status']}")
        
        print("\n🔄 Restart your application to use the new calibration")
        return True
        
    except Exception as e:
        print(f"❌ Error saving calibration: {e}")
        return False

if __name__ == "__main__":
    try:
        success = calibrate_ph_sensor()
        if success:
            print("\n✅ Calibration completed successfully!")
        else:
            print("\n❌ Calibration failed!")
    except KeyboardInterrupt:
        print("\n\n👋 Calibration cancelled by user")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
