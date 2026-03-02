"""
Navigator for Artale - simple 2D side-scroller.
Operations: walk left, walk right, press up (portal/map transition).
"""
import time
import random
import logging
from adb_controller import ADBController
from character_detector import CharacterDetector, DetectionResult
from screen_capture import ScreenCapture

logger = logging.getLogger(__name__)


class Navigator:
    def __init__(self, adb: ADBController, capture: ScreenCapture,
                 detector: CharacterDetector, config: dict):
        self.adb = adb
        self.capture = capture
        self.detector = detector
        self.cfg = config

    def _get_position(self) -> DetectionResult:
        frame = self.capture.capture()
        return self.detector.detect(frame)

    def _keys(self) -> dict:
        return self.cfg["navigation"]["move_keys"]

    def _step_ms(self) -> int:
        base = self.cfg["navigation"]["step_duration_ms"]
        return base + random.randint(-20, 30)

    def _check_interval(self) -> float:
        base = self.cfg["navigation"]["correction_interval"]
        return base + random.uniform(-0.1, 0.2)

    def _walk(self, direction: str):
        self.adb.hold_key(self._keys()[direction], self._step_ms())

    def _go_up(self):
        """Press up to enter a portal or transition to the next map."""
        self.adb.hold_key(self._keys()["up"], random.randint(200, 350))
        time.sleep(random.uniform(0.5, 1.0))  # wait for map transition

    def navigate_to(self, target_x: int, target_y: int,
                    timeout: float = 90.0) -> bool:
        """
        Walk left/right toward target_x. Press up if target is on a higher map.
        Returns True if arrived within threshold, False on timeout.
        """
        threshold = self.cfg["navigation"]["arrival_threshold"]
        deadline = time.time() + timeout
        stall_counter = 0
        last_x = None

        while time.time() < deadline:
            pos = self._get_position()
            if not pos.found:
                logger.debug("Character not detected, waiting...")
                time.sleep(0.5)
                continue

            dx = target_x - pos.x
            dy = target_y - pos.y  # negative = target is above (smaller y on screen)

            # Arrived?
            if abs(dx) <= threshold:
                logger.info(f"Arrived at target x={target_x}")
                return True

            # Stall detection
            if last_x is not None and abs(pos.x - last_x) < 5:
                stall_counter += 1
            else:
                stall_counter = 0
            last_x = pos.x

            if stall_counter >= 3:
                logger.debug("Stall detected - pressing up to try portal/map transition")
                self._go_up()
                stall_counter = 0
                time.sleep(self._check_interval())
                continue

            # If target is significantly above, press up (portal)
            if dy < -60 and abs(dx) <= threshold * 2:
                logger.debug(f"Target is above (dy={dy}) - pressing up")
                self._go_up()
            else:
                direction = "right" if dx > 0 else "left"
                logger.debug(f"Walking {direction} (dx={dx})")
                self._walk(direction)

            time.sleep(self._check_interval())

        logger.warning("Navigation timed out")
        return False
