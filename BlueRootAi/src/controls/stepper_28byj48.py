import time
import RPi.GPIO as GPIO


class Stepper28BYJ48:
    """
    Simple driver for 28BYJ-48 stepper motor via ULN2003 board.

    Uses a half-step sequence for smoother motion. Steps are blocking.
    """

    def __init__(self, in1: int, in2: int, in3: int, in4: int, step_delay_s: float = 0.002):
        self.in1 = in1
        self.in2 = in2
        self.in3 = in3
        self.in4 = in4
        self.step_delay_s = max(0.0005, float(step_delay_s))

        GPIO.setwarnings(False)
        GPIO.setmode(GPIO.BCM)
        for pin in (self.in1, self.in2, self.in3, self.in4):
            GPIO.setup(pin, GPIO.OUT)
            GPIO.output(pin, GPIO.LOW)

        # Half-step sequence (8 states)
        self.sequence = (
            (1, 0, 0, 0),
            (1, 1, 0, 0),
            (0, 1, 0, 0),
            (0, 1, 1, 0),
            (0, 0, 1, 0),
            (0, 0, 1, 1),
            (0, 0, 0, 1),
            (1, 0, 0, 1),
        )
        self._seq_index = 0

    def _energize(self, a: int, b: int, c: int, d: int) -> None:
        GPIO.output(self.in1, GPIO.HIGH if a else GPIO.LOW)
        GPIO.output(self.in2, GPIO.HIGH if b else GPIO.LOW)
        GPIO.output(self.in3, GPIO.HIGH if c else GPIO.LOW)
        GPIO.output(self.in4, GPIO.HIGH if d else GPIO.LOW)

    def _step_once(self, direction: int) -> None:
        self._seq_index = (self._seq_index + direction) % len(self.sequence)
        self._energize(*self.sequence[self._seq_index])
        time.sleep(self.step_delay_s)

    def step(self, steps: int, clockwise: bool = True) -> None:
        direction = -1 if clockwise else 1
        for _ in range(abs(int(steps))):
            self._step_once(direction)
        self.release()

    def rotate_degrees(self, degrees: float, clockwise: bool = True, steps_per_rev: int = 4096) -> None:
        steps = int(abs(float(degrees)) * steps_per_rev / 360.0)
        self.step(steps, clockwise)

    def release(self) -> None:
        # De-energize coils to avoid heating
        self._energize(0, 0, 0, 0)

    def cleanup(self) -> None:
        self.release()
        GPIO.cleanup([self.in1, self.in2, self.in3, self.in4])


