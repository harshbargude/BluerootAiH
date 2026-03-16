"""
Simple turbidity sensor that works with existing ADS1115 setup
"""
import time
from typing import Optional

try:
    import board
    import busio
    import adafruit_ads1x15.ads1115 as ADS1115
    from adafruit_ads1x15.analog_in import AnalogIn
    ADS1115_AVAILABLE = True
except ImportError:
    ADS1115_AVAILABLE = False

class SimpleTurbiditySensor:
    def __init__(self, i2c_address=0x48, channel=1, gain=1, data_rate=128):
        """
        Initialize turbidity sensor with ADS1115
        
        Args:
            i2c_address: I2C address of ADS1115 (default 0x48)
            channel: ADC channel (0=A0, 1=A1, 2=A2, 3=A3)
            gain: PGA gain setting (1=±4.096V, 2=±2.048V, 4=±1.024V, 8=±0.512V, 16=±0.256V)
            data_rate: Data rate in SPS (8, 16, 32, 64, 128, 250, 475, 860)
        """
        self.i2c_address = i2c_address
        self.channel = channel
        self.gain = gain
        self.data_rate = data_rate
        self.ads = None
        self.turbidity_channel = None
        
        if not ADS1115_AVAILABLE:
            print("⚠️  ADS1115 libraries not available, turbidity sensor will return None")
            return
        
        self._initialize_ads1115()
    
    def _initialize_ads1115(self):
        """Initialize ADS1115 and configure turbidity channel"""
        try:
            # Initialize I2C bus
            i2c = busio.I2C(board.SCL, board.SDA)
            
            # Initialize ADS1115
            self.ads = ADS1115.ADS1115(i2c, address=self.i2c_address)
            
            # Configure ADS1115
            self.ads.gain = self.gain
            self.ads.data_rate = self.data_rate
            
            # Configure turbidity channel
            self.turbidity_channel = AnalogIn(self.ads, self.channel)
            
            print(f"✅ Simple Turbidity sensor ADS1115 initialized: Channel={self.channel}")
            
        except Exception as e:
            print(f"❌ Failed to initialize turbidity sensor ADS1115: {e}")
            self.ads = None
            self.turbidity_channel = None
    
    def read_raw(self):
        """Read raw ADC value"""
        if self.turbidity_channel is None:
            return None
        return self.turbidity_channel.value
    
    def read_voltage(self):
        """Read voltage from turbidity sensor"""
        if self.turbidity_channel is None:
            return None
        return self.turbidity_channel.voltage
    
    def read_turbidity(self):
        """Read turbidity value (returns voltage for now)"""
        voltage = self.read_voltage()
        if voltage is None:
            return None
        
        # For now, return voltage directly
        # You can add calibration/conversion logic here later
        return voltage

if __name__ == "__main__":
    sensor = SimpleTurbiditySensor(channel=1)
    while True:
        raw = sensor.read_raw()
        voltage = sensor.read_voltage()
        turbidity = sensor.read_turbidity()
        print(f"Raw: {raw}, Voltage: {voltage:.3f}V, Turbidity: {turbidity:.3f}")
        time.sleep(1)
