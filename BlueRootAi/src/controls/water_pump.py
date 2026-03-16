"""
Enhanced Water Pump Control for 12V Pump
Includes safety features, monitoring, and protection
"""
import time
import threading
from datetime import datetime, timedelta
from typing import Optional, Callable
from gpiozero import OutputDevice, DigitalInputDevice
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WaterPump:
    def __init__(self, 
                 pump_pin: int = 17, 
                 flow_sensor_pin: Optional[int] = None,
                 active_high: bool = False,
                 max_runtime_minutes: int = 30,
                 cooldown_minutes: int = 0):
        """
        Initialize 12V Water Pump Control
        
        Args:
            pump_pin: GPIO pin for pump relay control
            flow_sensor_pin: Optional GPIO pin for flow sensor (if available)
            active_high: Relay activation logic (False for common relay modules)
            max_runtime_minutes: Maximum continuous runtime before auto-shutdown
            cooldown_minutes: Minimum cooldown period between pump cycles
        """
        self.pump_pin = pump_pin
        self.flow_sensor_pin = flow_sensor_pin
        self.active_high = active_high
        self.max_runtime = timedelta(minutes=max_runtime_minutes)
        self.cooldown_period = timedelta(minutes=cooldown_minutes)
        
        # Initialize GPIO
        # When active_high=False: LOW=ON, HIGH=OFF. So initial_value=True (HIGH) = relay OFF
        # When active_high=True: HIGH=ON, LOW=OFF. So initial_value=False (LOW) = relay OFF
        initial_state = True if not active_high else False
        self.pump_relay = OutputDevice(pump_pin, active_high=active_high, initial_value=initial_state)
        self.flow_sensor = DigitalInputDevice(flow_sensor_pin) if flow_sensor_pin else None
        
        # State tracking
        self.is_running = False
        self.start_time: Optional[datetime] = None
        self.last_stop_time: Optional[datetime] = None
        self.total_runtime = timedelta()
        self.cycle_count = 0
        
        # Safety monitoring
        self.monitor_thread = None
        self.should_monitor = False
        
        # Callbacks
        self.on_pump_start: Optional[Callable] = None
        self.on_pump_stop: Optional[Callable] = None
        self.on_safety_shutdown: Optional[Callable] = None
        
        logger.info(f"Water pump initialized on GPIO {pump_pin}")
        logger.info(f"Max runtime: {max_runtime_minutes} minutes")
        logger.info(f"Cooldown period: {cooldown_minutes} minutes")
    
    def start(self) -> bool:
        """
        Start the water pump with safety checks
        
        Returns:
            bool: True if pump started successfully, False if blocked by safety
        """
        # Check cooldown period
        if self.last_stop_time and datetime.now() - self.last_stop_time < self.cooldown_period:
            remaining = self.cooldown_period - (datetime.now() - self.last_stop_time)
            logger.warning(f"Pump in cooldown. {remaining.total_seconds():.0f} seconds remaining")
            return False
        
        # Check if already running
        if self.is_running:
            logger.warning("Pump is already running")
            return False
        
        # Start pump
        try:
            self.pump_relay.on()
            self.is_running = True
            self.start_time = datetime.now()
            self.cycle_count += 1
            
            # Start monitoring thread
            self.should_monitor = True
            self.monitor_thread = threading.Thread(target=self._monitor_pump, daemon=True)
            self.monitor_thread.start()
            
            logger.info(f"Water pump started (Cycle #{self.cycle_count})")
            
            # Callback
            if self.on_pump_start:
                self.on_pump_start()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to start pump: {e}")
            return False
    
    def stop(self) -> bool:
        """
        Stop the water pump
        
        Returns:
            bool: True if pump stopped successfully
        """
        if not self.is_running:
            logger.info("Pump is already off")
            return True
        
        try:
            self.pump_relay.off()
            self.is_running = False
            
            # Calculate runtime
            if self.start_time:
                runtime = datetime.now() - self.start_time
                self.total_runtime += runtime
                logger.info(f"Pump stopped. Runtime: {runtime.total_seconds():.1f} seconds")
            
            self.last_stop_time = datetime.now()
            self.start_time = None
            
            # Stop monitoring
            self.should_monitor = False
            
            # Callback
            if self.on_pump_stop:
                self.on_pump_stop()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to stop pump: {e}")
            return False
    
    def _monitor_pump(self):
        """Monitor pump for safety shutdown"""
        while self.should_monitor and self.is_running:
            try:
                # Check maximum runtime
                if self.start_time and datetime.now() - self.start_time > self.max_runtime:
                    logger.warning("Pump exceeded maximum runtime - auto-shutdown")
                    self.stop()
                    if self.on_safety_shutdown:
                        self.on_safety_shutdown("Maximum runtime exceeded")
                    break
                
                # Check flow sensor (if available)
                if self.flow_sensor and not self.flow_sensor.value:
                    logger.warning("No flow detected - pump may be blocked")
                    # Don't auto-shutdown for flow issues, just log
                
                time.sleep(1)  # Check every second
                
            except Exception as e:
                logger.error(f"Error in pump monitoring: {e}")
                break
    
    def get_status(self) -> dict:
        """Get comprehensive pump status"""
        current_runtime = None
        if self.is_running and self.start_time:
            current_runtime = (datetime.now() - self.start_time).total_seconds()
        
        cooldown_remaining = None
        if self.last_stop_time and datetime.now() - self.last_stop_time < self.cooldown_period:
            cooldown_remaining = (self.cooldown_period - (datetime.now() - self.last_stop_time)).total_seconds()
        
        return {
            'is_running': self.is_running,
            'is_available': self.last_stop_time is None or datetime.now() - self.last_stop_time >= self.cooldown_period,
            'current_runtime_seconds': current_runtime,
            'total_runtime_seconds': self.total_runtime.total_seconds(),
            'cycle_count': self.cycle_count,
            'cooldown_remaining_seconds': cooldown_remaining,
            'flow_detected': self.flow_sensor.value if self.flow_sensor else None,
            'max_runtime_minutes': self.max_runtime.total_seconds() / 60,
            'cooldown_minutes': self.cooldown_period.total_seconds() / 60
        }
    
    def emergency_stop(self):
        """Emergency stop - bypasses all safety checks"""
        logger.warning("EMERGENCY PUMP STOP")
        self.should_monitor = False
        self.pump_relay.off()
        self.is_running = False
        self.last_stop_time = datetime.now()
    
    def reset_counters(self):
        """Reset runtime and cycle counters"""
        self.total_runtime = timedelta()
        self.cycle_count = 0
        logger.info("Pump counters reset")
    
    def set_callbacks(self, on_start=None, on_stop=None, on_safety=None):
        """Set callback functions"""
        self.on_pump_start = on_start
        self.on_pump_stop = on_stop
        self.on_safety_shutdown = on_safety
    
    def cleanup(self):
        """Cleanup resources"""
        self.stop()
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.should_monitor = False
        self.pump_relay.close()
        if self.flow_sensor:
            self.flow_sensor.close()

# Backward compatibility
class Relay(WaterPump):
    """Backward compatible Relay class"""
    def __init__(self, pin: int, active_high: bool = False):
        super().__init__(pump_pin=pin, active_high=active_high)
    
    @property
    def is_on(self) -> bool:
        return self.is_running
