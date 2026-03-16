#!/usr/bin/env python3
"""
pH Sensor Calibration Tool for ADS1115
This tool helps calibrate your pH sensor using standard buffer solutions.
"""

import os
import sys
import yaml
import time
from ads1115_driver import ADS1115

class PHCalibration:
    def __init__(self, config_path=None):
        """Initialize pH calibration tool"""
        if config_path is None:
            # Get the absolute path to the config directory
            current_dir = os.path.dirname(os.path.abspath(__file__))
            config_path = os.path.join(current_dir, '..', '..', 'config', 'config.yaml')
        
        self.config_path = os.path.abspath(config_path)
        self.calibration_path = os.path.join(os.path.dirname(self.config_path), 'calibration.yaml')
        self.adc = None
        self.load_config()
        
    def load_config(self):
        """Load configuration from YAML file"""
        try:
            print(f"Looking for config file at: {self.config_path}")
            print(f"Calibration file will be saved to: {self.calibration_path}")
            
            if not os.path.exists(self.config_path):
                print(f"❌ Config file not found at: {self.config_path}")
                print("Please ensure config.yaml exists in the config directory")
                sys.exit(1)
            
            with open(self.config_path) as f:
                self.config = yaml.safe_load(f)
            
            # Initialize ADC
            adc_config = self.config['adc']
            self.adc = ADS1115(
                bus=adc_config['bus'],
                address=adc_config['address'],
                vref=adc_config['vref']
            )
            
            self.ph_channel = adc_config['channels']['ph']
            print(f"✅ Configuration loaded. pH sensor on channel {self.ph_channel}")
            
        except Exception as e:
            print(f"❌ Error loading configuration: {e}")
            print(f"Current working directory: {os.getcwd()}")
            print(f"Script location: {os.path.dirname(os.path.abspath(__file__))}")
            sys.exit(1)
    
    def read_raw_voltage(self, samples=10):
        """Read raw voltage from pH sensor"""
        voltages = []
        print(f"Reading {samples} samples...")
        
        for i in range(samples):
            voltage = self.adc.read_voltage(self.ph_channel)
            if voltage is not None:
                voltages.append(voltage)
                print(f"Sample {i+1}: {voltage:.4f}V")
            time.sleep(0.2)
        
        if voltages:
            avg_voltage = sum(voltages) / len(voltages)
            print(f"Average voltage: {avg_voltage:.4f}V")
            return avg_voltage
        return None
    
    def calibrate_two_point(self):
        """Perform two-point calibration using pH 4.0 and pH 7.0 buffers"""
        print("\n🧪 pH Sensor Two-Point Calibration")
        print("=" * 40)
        print("You will need:")
        print("- pH 4.0 buffer solution")
        print("- pH 7.0 buffer solution")
        print("- Distilled water for rinsing")
        print()
        
        # Calibration point 1: pH 4.0
        input("1. Rinse sensor with distilled water and place in pH 4.0 buffer")
        input("   Press Enter when ready to read...")
        voltage_4 = self.read_raw_voltage()
        
        if voltage_4 is None:
            print("❌ Failed to read voltage for pH 4.0")
            return False
        
        print(f"\npH 4.0 buffer reading: {voltage_4:.4f}V")
        
        # Calibration point 2: pH 7.0
        input("\n2. Rinse sensor with distilled water and place in pH 7.0 buffer")
        input("   Press Enter when ready to read...")
        voltage_7 = self.read_raw_voltage()
        
        if voltage_7 is None:
            print("❌ Failed to read voltage for pH 7.0")
            return False
        
        print(f"\npH 7.0 buffer reading: {voltage_7:.4f}V")
        
        # Calculate calibration coefficients
        # pH = a * voltage + b
        # For two points: pH1 = a * V1 + b, pH2 = a * V2 + b
        # Solving: a = (pH2 - pH1) / (V2 - V1), b = pH1 - a * V1
        
        if abs(voltage_7 - voltage_4) < 0.01:
            print("❌ Voltage difference too small. Check sensor connection.")
            return False
        
        a = (7.0 - 4.0) / (voltage_7 - voltage_4)
        b = 4.0 - a * voltage_4
        
        print(f"\n📊 Calibration Results:")
        print(f"Slope (a): {a:.3f}")
        print(f"Offset (b): {b:.3f}")
        print(f"Formula: pH = {a:.3f} * voltage + {b:.3f}")
        
        # Test calibration
        test_ph_4 = a * voltage_4 + b
        test_ph_7 = a * voltage_7 + b
        
        print(f"\n🧪 Verification:")
        print(f"pH 4.0 buffer: Expected 4.0, Calculated {test_ph_4:.2f}")
        print(f"pH 7.0 buffer: Expected 7.0, Calculated {test_ph_7:.2f}")
        
        # Save calibration
        self.save_calibration(a, b)
        
        return True
    
    def calibrate_three_point(self):
        """Perform three-point calibration using pH 4.0, 7.0, and 10.0 buffers"""
        print("\n🧪 pH Sensor Three-Point Calibration")
        print("=" * 40)
        print("You will need:")
        print("- pH 4.0 buffer solution")
        print("- pH 7.0 buffer solution") 
        print("- pH 10.0 buffer solution")
        print("- Distilled water for rinsing")
        print()
        
        points = [
            (4.0, "pH 4.0 buffer"),
            (7.0, "pH 7.0 buffer"),
            (10.0, "pH 10.0 buffer")
        ]
        
        voltages = []
        
        for i, (ph_value, description) in enumerate(points, 1):
            input(f"{i}. Rinse sensor with distilled water and place in {description}")
            input("   Press Enter when ready to read...")
            
            voltage = self.read_raw_voltage()
            if voltage is None:
                print(f"❌ Failed to read voltage for {description}")
                return False
            
            voltages.append((ph_value, voltage))
            print(f"{description} reading: {voltage:.4f}V")
        
        # Calculate calibration using least squares method
        # For three points, we can use linear regression
        n = len(voltages)
        sum_v = sum(v for _, v in voltages)
        sum_ph = sum(ph for ph, _ in voltages)
        sum_v2 = sum(v*v for _, v in voltages)
        sum_vph = sum(ph*v for ph, v in voltages)
        
        # Linear regression: pH = a * voltage + b
        denominator = n * sum_v2 - sum_v * sum_v
        if abs(denominator) < 1e-10:
            print("❌ Cannot calculate calibration - insufficient data variation")
            return False
        
        a = (n * sum_vph - sum_v * sum_ph) / denominator
        b = (sum_ph - a * sum_v) / n
        
        print(f"\n📊 Calibration Results:")
        print(f"Slope (a): {a:.3f}")
        print(f"Offset (b): {b:.3f}")
        print(f"Formula: pH = {a:.3f} * voltage + {b:.3f}")
        
        # Test calibration
        print(f"\n🧪 Verification:")
        for ph_expected, voltage in voltages:
            ph_calculated = a * voltage + b
            error = abs(ph_calculated - ph_expected)
            print(f"{ph_expected} buffer: Expected {ph_expected}, Calculated {ph_calculated:.2f}, Error {error:.2f}")
        
        # Save calibration
        self.save_calibration(a, b)
        
        return True
    
    def save_calibration(self, a, b):
        """Save calibration coefficients to file"""
        try:
            # Load existing calibration
            if os.path.exists(self.calibration_path):
                with open(self.calibration_path) as f:
                    cal_data = yaml.safe_load(f) or {}
            else:
                cal_data = {}
            
            # Update pH calibration
            cal_data['ph'] = {'a': a, 'b': b}
            
            # Save calibration
            with open(self.calibration_path, 'w') as f:
                yaml.dump(cal_data, f, default_flow_style=False)
            
            print(f"\n✅ Calibration saved to {self.calibration_path}")
            
        except Exception as e:
            print(f"❌ Error saving calibration: {e}")
    
    def test_current_calibration(self):
        """Test current calibration with known buffer solutions"""
        print("\n🧪 Testing Current Calibration")
        print("=" * 30)
        
        # Load current calibration
        try:
            with open(self.calibration_path) as f:
                cal_data = yaml.safe_load(f) or {}
            
            ph_cal = cal_data.get('ph')
            if not ph_cal or 'a' not in ph_cal or 'b' not in ph_cal:
                print("❌ No pH calibration found")
                return
            
            a, b = ph_cal['a'], ph_cal['b']
            print(f"Current calibration: pH = {a:.3f} * voltage + {b:.3f}")
            
        except Exception as e:
            print(f"❌ Error loading calibration: {e}")
            return
        
        # Test with any buffer solution
        input("\nPlace sensor in any known pH buffer solution and press Enter...")
        voltage = self.read_raw_voltage()
        
        if voltage is not None:
            ph_calculated = a * voltage + b
            print(f"\nMeasured voltage: {voltage:.4f}V")
            print(f"Calculated pH: {ph_calculated:.2f}")
            print(f"Compare this with the known pH of your buffer solution")

def main():
    """Main calibration menu"""
    print("🧪 pH Sensor Calibration Tool")
    print("=" * 30)
    
    cal = PHCalibration()
    
    while True:
        print("\nOptions:")
        print("1. Two-point calibration (pH 4.0 & 7.0)")
        print("2. Three-point calibration (pH 4.0, 7.0 & 10.0)")
        print("3. Test current calibration")
        print("4. Read raw voltage")
        print("5. Exit")
        
        choice = input("\nSelect option (1-5): ").strip()
        
        if choice == '1':
            cal.calibrate_two_point()
        elif choice == '2':
            cal.calibrate_three_point()
        elif choice == '3':
            cal.test_current_calibration()
        elif choice == '4':
            print("\nReading raw voltage...")
            voltage = cal.read_raw_voltage()
            if voltage is not None:
                print(f"Raw voltage: {voltage:.4f}V")
        elif choice == '5':
            print("Goodbye!")
            break
        else:
            print("Invalid option. Please try again.")

if __name__ == "__main__":
    main()
