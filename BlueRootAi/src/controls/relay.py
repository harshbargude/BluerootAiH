from gpiozero import OutputDevice

class Relay:
    def __init__(self, pin: int, active_high: bool = False):
        # When active_high=False: LOW=ON, HIGH=OFF. So initial_value=True (HIGH) = relay OFF
        # When active_high=True: HIGH=ON, LOW=OFF. So initial_value=False (LOW) = relay OFF
        initial_state = True if not active_high else False
        self.dev = OutputDevice(pin, active_high=active_high, initial_value=initial_state)

    def on(self):
        self.dev.on()

    def off(self):
        self.dev.off()

    @property
    def is_on(self) -> bool:
        return bool(self.dev.value)
