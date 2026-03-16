"""
ADS1115 16-bit ADC Driver for High-Precision Sensor Readings
Replaces PCF8591 with much better resolution and stability
"""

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
    print("Using mock mode for testing...")
    ADS1115_AVAILABLE = False

import yaml
import os

class ADS1115Driver:
    def __init__(self, i2c_bus=None, address=0x48, gain=1, data_rate=128):
        """
        Initialize ADS1115 ADC
        
        Args:
            i2c_bus: I2C bus object (if None, will create default)
            address: I2C address (default 0x48)
            gain: PGA gain setting (1, 2, 4, 8, 16)
            data_rate: Data rate in SPS (8, 16, 32, 64, 128, 250, 475, 860)
        """
        self.address = address
        self.gain = gain
        self.data_rate = data_rate
        self.ads = None
        self.channels = {}
        
        # Load calibration data
        self._load_calibration()
        
        if not ADS1115_AVAILABLE:
            print("WARNING: ADS1115 not available, using mock readings")
            return
            
        try:
            # Initialize I2C bus
            if i2c_bus is None:
                i2c = busio.I2C(board.SCL, board.SDA)
            else:
                i2c = i2c_bus
                
            # Initialize ADS1115
            self.ads = ADS1115.ADS1115(i2c, address=address)
            
            # Set gain (Programmable Gain Amplifier)
            # Gain 1 = ±4.096V, Gain 2 = ±2.048V, etc.
            gain_values = {1: ADS1115.PGA_4_096V, 2: ADS1115.PGA_2_048V, 
                          4: ADS1115.PGA_1_024V, 8: ADS1115.PGA_0_512V, 
                          16: ADS1115.PGA_0_256V}
            self.ads.gain = gain_values.get(gain, ADS1115.PGA_4_096V)
            
            # Set data rate for better stability
            data_rate_values = {8: ADS1115.DR_8SPS, 16: ADS1115.DR_16SPS, 
                               32: ADS1115.DR_32SPS, 64: ADS1115.DR_64SPS,
                               128: ADS1115.DR_128SPS, 250: ADS1115.DR_250SPS,
                               475: ADS1115.DR_475SPS, 860: ADS1115.DR_860SPS}
            self.ads.data_rate = data_rate_values.get(data_rate, ADS1115.DR_128SPS)
            
            print(f"✅ ADS1115 initialized: Address=0x{address:02x}, Gain={gain}, DataRate={data_rate}SPS")
            
        except Exception as e:
            print(f"❌ Error initializing ADS1115: {e}")
            self.ads = None

    def _load_calibration(self):
        """Load calibration data from file"""
        try:
            cal_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'calibration.yaml')
            if os.path.exists(cal_path):
                with open(cal_path) as f:
                    self._cal = yaml.safe_load(f) or {}
            else:
                self._cal = {}
        except Exception:
            self._cal = {}

    def read_voltage(self, channel):
        """
        Read voltage from specified channel
        
        Args:
            channel: Channel number (0-3 for ADS1115)
            
        Returns:
            float: Voltage reading in volts
        """
        if not ADS1115_AVAILABLE or self.ads is None:
            # Return mock data for testing
            mock_voltages = {0: 2.5, 1: 1.8, 2: 2.1, 3: 1.5}
            return mock_voltages.get(channel, 2.0)
        
        try:
            # Create analog input for the channel
            if channel not in self.channels:
                if channel == 0:
                    self.channels[channel] = AnalogIn(self.ads, ADS1115.P0)
                elif channel == 1:
                    self.channels[channel] = AnalogIn(self.ads, ADS1115.P1)
                elif channel == 2:
                    self.channels[channel] = AnalogIn(self.ads, ADS1115.P2)
                elif channel == 3:
                    self.channels[channel] = AnalogIn(self.ads, ADS1115.P3)
                else:
                    raise ValueError(f"Invalid channel: {channel}")
            
            # Read voltage
            voltage = self.channels[channel].voltage
            return round(voltage, 4)
            
        except Exception as e:
            print(f"Error reading channel {channel}: {e}")
            return None

    def read_raw(self, channel):
        """
        Read raw ADC value from specified channel
        
        Args:
            channel: Channel number (0-3)
            
        Returns:
            int: Raw ADC value (0-32767 for 16-bit)
        """
        if not ADS1115_AVAILABLE or self.ads is None:
            # Return mock data
            mock_raw = {0: 20000, 1: 15000, 2: 18000, 3: 12000}
            return mock_raw.get(channel, 16000)
        
        try:
            if channel not in self.channels:
                if channel == 0:
                    self.channels[channel] = AnalogIn(self.ads, ADS1115.P0)
                elif channel == 1:
                    self.channels[channel] = AnalogIn(self.ads, ADS1115.P1)
                elif channel == 2:
                    self.channels[channel] = AnalogIn(self.ads, ADS1115.P2)
                elif channel == 3:
                    self.channels[channel] = AnalogIn(self.ads, ADS1115.P3)
                else:
                    raise ValueError(f"Invalid channel: {channel}")
            
            raw_value = self.channels[channel].value
            return raw_value
            
        except Exception as e:
            print(f"Error reading raw channel {channel}: {e}")
            return None

    def read_calibrated(self, channel, sensor_name):
        """
        Read voltage and apply calibration
        
        Args:
            channel: Channel number (0-3)
            sensor_name: Name of sensor for calibration lookup
            
        Returns:
            float: Calibrated sensor value
        """
        voltage = self.read_voltage(channel)
        if voltage is None:
            return None
            
        # Apply calibration if available
        cal = self._cal.get(sensor_name)
        if cal and isinstance(cal, dict) and 'a' in cal and 'b' in cal:
            return cal['a'] * voltage + cal['b']
        
        return voltage

    def read_ph_stable(self, channel=0, samples=5, delay=0.1):
        """
        Read pH with multiple samples for stability
        
        Args:
            channel: Channel number (default 0 for pH)
            samples: Number of samples to average (default 5)
            delay: Delay between samples in seconds (default 0.1)
            
        Returns:
            float: Stable pH reading
        """
        import time
        
        voltages = []
        for _ in range(samples):
            voltage = self.read_voltage(channel)
            if voltage is not None:
                voltages.append(voltage)
            time.sleep(delay)
        
        if not voltages:
            return None
            
        # Calculate average voltage
        avg_voltage = sum(voltages) / len(voltages)
        
        # Apply pH calibration
        cal = self._cal.get('ph')
        if cal and isinstance(cal, dict) and 'a' in cal and 'b' in cal:
            ph_value = cal['a'] * avg_voltage + cal['b']
            return round(ph_value, 2)
        
        return round(avg_voltage, 4)

    def get_resolution(self):
        """Get ADC resolution in bits"""
        return 16

    def get_max_value(self):
        """Get maximum raw ADC value"""
        return 32767

    def get_voltage_range(self):
        """Get voltage range based on current gain setting"""
        ranges = {1: 4.096, 2: 2.048, 4: 1.024, 8: 0.512, 16: 0.256}
        return ranges.get(self.gain, 4.096)

    def set_gain(self, gain):
        """Set PGA gain (1, 2, 4, 8, 16)"""
        if not ADS1115_AVAILABLE or self.ads is None:
            self.gain = gain
            return
            
        try:
            gain_values = {1: ADS1115.PGA_4_096V, 2: ADS1115.PGA_2_048V, 
                          4: ADS1115.PGA_1_024V, 8: ADS1115.PGA_0_512V, 
                          16: ADS1115.PGA_0_256V}
            if gain in gain_values:
                self.ads.gain = gain_values[gain]
                self.gain = gain
                print(f"✅ ADS1115 gain set to {gain}")
            else:
                print(f"❌ Invalid gain value: {gain}")
        except Exception as e:
            print(f"❌ Error setting gain: {e}")

# Backward compatibility wrapper
class ADS1115:
    """Backward compatibility wrapper for PCF8591 interface"""
    
    def __init__(self, bus=1, address=0x48, vref=3.3):
        """
        Initialize ADS1115 with PCF8591-compatible interface
        
        Args:
            bus: I2C bus number (ignored, uses default)
            address: I2C address
            vref: Reference voltage (ignored, uses ADS1115 internal)
        """
        self.driver = ADS1115Driver(address=address)
        self.address = address
        self.vref = vref  # Keep for compatibility

    def read_raw(self, channel):
        """Read raw value (compatible with PCF8591 interface)"""
        return self.driver.read_raw(channel)

    def read_voltage(self, channel):
        """Read voltage (compatible with PCF8591 interface)"""
        return self.driver.read_voltage(channel)

    def read_calibrated(self, channel, sensor_name):
        """Read calibrated value (compatible with PCF8591 interface)"""
        return self.driver.read_calibrated(channel, sensor_name)
    
    def read_ph_stable(self, channel=0, samples=5, delay=0.1):
        """Read stable pH value with averaging"""
        return self.driver.read_ph_stable(channel, samples, delay)

if __name__ == "__main__":
    # Test the ADS1115 driver
    print("🧪 Testing ADS1115 Driver")
    print("=" * 30)
    
    adc = ADS1115(bus=1, address=0x48)
    
    for channel in range(4):
        raw = adc.read_raw(channel)
        voltage = adc.read_voltage(channel)
        print(f"Channel {channel}: Raw={raw}, Voltage={voltage:.3f}V")
