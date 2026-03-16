"""
ADS1115 pH Sensor Driver for Raspberry Pi
High-precision 16-bit ADC for accurate pH measurements
"""

import time
import yaml
import os
from typing import Optional, Tuple

try:
    import board
    import busio
    import adafruit_ads1x15.ads1115 as ADS1115
    from adafruit_ads1x15.analog_in import AnalogIn
    ADS1115_AVAILABLE = True
    print("✅ ADS1115 libraries loaded successfully")
except ImportError as e:
    print(f"WARNING: ADS1115 libraries not available: {e}")
    print("Install with: pip install adafruit-circuitpython-ads1x15")
    ADS1115_AVAILABLE = False

class PH_Sensor_ADS1115:
    """
    High-precision pH sensor using ADS1115 16-bit ADC
    Designed for Raspberry Pi with pH sensor connected to A0
    """
    
    def __init__(self, i2c_address=0x48, gain=1, data_rate=128):
        """
        Initialize pH sensor with ADS1115
        
        Args:
            i2c_address: I2C address of ADS1115 (default 0x48)
            gain: PGA gain setting (1=±4.096V, 2=±2.048V, 4=±1.024V, 8=±0.512V, 16=±0.256V)
            data_rate: Data rate in SPS (8, 16, 32, 64, 128, 250, 475, 860)
        """
        self.i2c_address = i2c_address
        self.gain = gain
        self.data_rate = data_rate
        self.ads = None
        self.ph_channel = None
        
        # Load calibration data
        self._load_calibration()
        
        # Initialize ADS1115
        self._initialize_ads1115()
        
    def _load_calibration(self):
        """Load pH calibration data from file"""
        try:
            cal_path = os.path.join(os.path.dirname(__file__), '..', '..', 'config', 'calibration.yaml')
            if os.path.exists(cal_path):
                with open(cal_path) as f:
                    cal_data = yaml.safe_load(f) or {}
                self.ph_calibration = cal_data.get('ph', {'a': 1.0, 'b': 0.0})
            else:
                self.ph_calibration = {'a': 1.0, 'b': 0.0}
                print("⚠️  No calibration file found, using default values")
        except Exception as e:
            print(f"❌ Error loading calibration: {e}")
            self.ph_calibration = {'a': 1.0, 'b': 0.0}
    
    def _initialize_ads1115(self):
        """Initialize ADS1115 ADC"""
        if not ADS1115_AVAILABLE:
            print("⚠️  ADS1115 not available, using mock mode")
            return
            
        try:
            # Initialize I2C bus
            i2c = busio.I2C(board.SCL, board.SDA)
            
            # Initialize ADS1115
            self.ads = ADS1115.ADS1115(i2c, address=self.i2c_address)
            
            # Set gain (Programmable Gain Amplifier)
            # Use the gains attribute from the ADS1115 instance
            available_gains = self.ads.gains
            print(f"Available gains: {available_gains}")
            
            # Set gain - the library handles the conversion
            self.ads.gain = self.gain
            
            # Set data rate
            # Use the rates attribute from the ADS1115 instance
            available_rates = self.ads.rates
            print(f"Available rates: {available_rates}")
            
            # Set data rate - the library handles the conversion
            self.ads.data_rate = self.data_rate
            
            # Initialize pH channel (A0) - use direct channel number
            self.ph_channel = AnalogIn(self.ads, 0)  # Channel 0 for A0
            
            print(f"✅ ADS1115 pH sensor initialized:")
            print(f"   Address: 0x{self.i2c_address:02x}")
            print(f"   Gain: {self.gain} (±{self._get_voltage_range():.3f}V)")
            print(f"   Data Rate: {self.data_rate} SPS")
            print(f"   Channel: A0")
            print(f"   Calibration: pH = {self.ph_calibration['a']:.3f} * voltage + {self.ph_calibration['b']:.3f}")
            
        except Exception as e:
            print(f"❌ Error initializing ADS1115: {e}")
            self.ads = None
            self.ph_channel = None
    
    def _get_voltage_range(self):
        """Get voltage range based on current gain setting"""
        ranges = {1: 4.096, 2: 2.048, 4: 1.024, 8: 0.512, 16: 0.256}
        return ranges.get(self.gain, 4.096)
    
    def read_raw(self) -> Optional[int]:
        """
        Read raw ADC value from pH sensor
        
        Returns:
            int: Raw ADC value (0-32767 for 16-bit) or None if error
        """
        if not ADS1115_AVAILABLE or self.ph_channel is None:
            # Return mock data for testing
            return 20000  # Simulate pH ~7.0
        
        try:
            return self.ph_channel.value
        except Exception as e:
            print(f"❌ Error reading raw pH value: {e}")
            return None
    
    def read_voltage(self) -> Optional[float]:
        """
        Read voltage from pH sensor
        
        Returns:
            float: Voltage reading in volts or None if error
        """
        if not ADS1115_AVAILABLE or self.ph_channel is None:
            # Return mock data for testing
            return 2.5  # Simulate pH ~7.0 voltage
        
        try:
            voltage = self.ph_channel.voltage
            return round(voltage, 4)
        except Exception as e:
            print(f"❌ Error reading pH voltage: {e}")
            return None
    
    def read_ph(self, samples=5, delay=0.1) -> Optional[float]:
        """
        Read pH value with averaging for stability
        
        Args:
            samples: Number of samples to average (default 5)
            delay: Delay between samples in seconds (default 0.1)
            
        Returns:
            float: pH value or None if error
        """
        if not ADS1115_AVAILABLE or self.ph_channel is None:
            # Return mock data for testing
            return 7.0
        
        try:
            voltages = []
            for i in range(samples):
                voltage = self.read_voltage()
                if voltage is not None:
                    voltages.append(voltage)
                if i < samples - 1:  # Don't delay after last sample
                    time.sleep(delay)
            
            if not voltages:
                return None
            
            # Calculate average voltage
            avg_voltage = sum(voltages) / len(voltages)
            
            # Apply calibration
            ph_value = self.ph_calibration['a'] * avg_voltage + self.ph_calibration['b']
            
            return round(ph_value, 2)
            
        except Exception as e:
            print(f"❌ Error reading pH: {e}")
            return None
    
    def read_ph_detailed(self, samples=5, delay=0.1) -> dict:
        """
        Read pH with detailed information
        
        Args:
            samples: Number of samples to average
            delay: Delay between samples
            
        Returns:
            dict: Detailed pH reading information
        """
        if not ADS1115_AVAILABLE or self.ph_channel is None:
            return {
                'ph': 7.0,
                'voltage': 2.5,
                'raw': 20000,
                'samples': samples,
                'calibration': self.ph_calibration,
                'status': 'mock_mode'
            }
        
        try:
            voltages = []
            raw_values = []
            
            for i in range(samples):
                voltage = self.read_voltage()
                raw = self.read_raw()
                
                if voltage is not None and raw is not None:
                    voltages.append(voltage)
                    raw_values.append(raw)
                
                if i < samples - 1:
                    time.sleep(delay)
            
            if not voltages:
                return {
                    'ph': None,
                    'voltage': None,
                    'raw': None,
                    'samples': samples,
                    'calibration': self.ph_calibration,
                    'status': 'error',
                    'error': 'No valid readings'
                }
            
            # Calculate statistics
            avg_voltage = sum(voltages) / len(voltages)
            avg_raw = sum(raw_values) / len(raw_values)
            voltage_std = (sum((v - avg_voltage)**2 for v in voltages) / len(voltages))**0.5
            
            # Apply calibration
            ph_value = self.ph_calibration['a'] * avg_voltage + self.ph_calibration['b']
            
            return {
                'ph': round(ph_value, 2),
                'voltage': round(avg_voltage, 4),
                'raw': int(avg_raw),
                'voltage_std': round(voltage_std, 4),
                'samples': len(voltages),
                'calibration': self.ph_calibration,
                'status': 'success'
            }
            
        except Exception as e:
            return {
                'ph': None,
                'voltage': None,
                'raw': None,
                'samples': samples,
                'calibration': self.ph_calibration,
                'status': 'error',
                'error': str(e)
            }
    
    def calibrate(self, known_ph: float, samples=10) -> bool:
        """
        Single-point calibration using known pH value
        
        Args:
            known_ph: Known pH value (e.g., 7.0 for drinking water)
            samples: Number of samples for calibration
            
        Returns:
            bool: True if calibration successful
        """
        print(f"🧪 Calibrating pH sensor with known pH = {known_ph}")
        
        # Get current voltage reading
        voltage = self.read_voltage()
        if voltage is None:
            print("❌ Failed to read voltage for calibration")
            return False
        
        # Calculate new calibration coefficients
        # Assuming linear relationship: pH = a * voltage + b
        # For single-point calibration, we'll use slope = 1 and calculate offset
        a = 1.0
        b = known_ph - voltage
        
        # Update calibration
        self.ph_calibration = {'a': a, 'b': b}
        
        # Save calibration to file
        try:
            cal_path = os.path.join(os.path.dirname(__file__), '..', '..', 'config', 'calibration.yaml')
            
            # Load existing calibration
            try:
                with open(cal_path) as f:
                    cal_data = yaml.safe_load(f) or {}
            except:
                cal_data = {}
            
            # Update pH calibration
            cal_data['ph'] = self.ph_calibration
            
            # Save back
            with open(cal_path, 'w') as f:
                yaml.dump(cal_data, f, default_flow_style=False)
            
            print(f"✅ pH calibration updated:")
            print(f"   Formula: pH = {a:.3f} * voltage + {b:.3f}")
            print(f"   Saved to: {cal_path}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error saving calibration: {e}")
            return False
    
    def get_info(self) -> dict:
        """Get sensor information"""
        return {
            'sensor_type': 'pH Sensor with ADS1115',
            'adc_resolution': '16-bit',
            'i2c_address': f'0x{self.i2c_address:02x}',
            'gain': self.gain,
            'voltage_range': f'±{self._get_voltage_range():.3f}V',
            'data_rate': f'{self.data_rate} SPS',
            'channel': 'A0',
            'calibration': self.ph_calibration,
            'status': 'available' if ADS1115_AVAILABLE and self.ph_channel else 'unavailable'
        }

# Convenience function for quick pH reading
def read_ph_simple() -> Optional[float]:
    """Quick pH reading function"""
    sensor = PH_Sensor_ADS1115()
    return sensor.read_ph()

if __name__ == "__main__":
    # Test the pH sensor
    print("🧪 Testing pH Sensor with ADS1115")
    print("=" * 40)
    
    # Initialize sensor
    ph_sensor = PH_Sensor_ADS1115()
    
    # Get sensor info
    info = ph_sensor.get_info()
    print("📊 Sensor Information:")
    for key, value in info.items():
        print(f"   {key}: {value}")
    print()
    
    # Test readings
    print("📈 Testing pH Readings:")
    for i in range(5):
        ph_value = ph_sensor.read_ph()
        detailed = ph_sensor.read_ph_detailed()
        
        print(f"Reading {i+1}:")
        print(f"   pH: {ph_value}")
        print(f"   Voltage: {detailed['voltage']:.4f}V")
        print(f"   Raw: {detailed['raw']}")
        print(f"   Status: {detailed['status']}")
        print()
        
        time.sleep(1)
    
    print("🏁 Test completed!")
