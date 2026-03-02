import time
import random
import logging
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TimeRemainingColumn, TextColumn
from adb_controller import ADBController
from screen_capture import ScreenCapture
from character_detector import CharacterDetector
from navigator import Navigator

logger = logging.getLogger(__name__)
console = Console()

MAX_NAV_FAILURES = 3  # skip buff cycle after this many consecutive nav failures


class BuffHelper:
    def __init__(self, config: dict):
        self.cfg = config
        self.adb = ADBController(config["adb"].get("device_id"), config.get("timing"))
        self.capture = ScreenCapture(self.adb)
        self.detector = CharacterDetector(
            template_path=config["character"]["template_path"],
            threshold=config["character"]["detection_threshold"],
            search_region=config["character"].get("search_region"),
        )
        self.navigator = Navigator(self.adb, self.capture, self.detector, config)
        self._running = False
        self._nav_failures = 0
        self._cycle_count = 0

    def _buff_interval(self) -> float:
        base = self.cfg["buff"]["interval_seconds"]
        jitter = self.cfg["buff"]["interval_jitter_seconds"]
        return base + random.uniform(-jitter, jitter)

    def _do_buff(self):
        buttons = self.cfg["buff"]["buttons"]
        jitter = self.cfg["timing"]["tap_jitter_px"]
        delay_ms = self.cfg["buff"].get("delay_between_buttons_ms", 400)
        for i, btn in enumerate(buttons):
            bx, by = btn["x"], btn["y"]
            logger.info(f"Tapping buff button {i+1}/{len(buttons)} at ({bx}, {by})")
            self.adb.tap(bx, by, jitter_px=jitter)
            if i < len(buttons) - 1:
                time.sleep(delay_ms / 1000 + random.uniform(-0.05, 0.1))

    def _current_position(self) -> tuple[int, int] | None:
        frame = self.capture.capture()
        result = self.detector.detect(frame)
        if result.found:
            return result.x, result.y
        return None

    def _go_to_buff_spot(self) -> bool:
        tx = self.cfg["navigation"]["target_x"]
        ty = self.cfg["navigation"]["target_y"]
        logger.info(f"Navigating to buff spot ({tx}, {ty})")
        arrived = self.navigator.navigate_to(tx, ty)
        if not arrived:
            logger.warning("Navigation timed out - attempting buff anyway")
        return arrived

    def run_once(self) -> bool:
        """
        Navigate to buff spot, press all buff buttons, then optionally return.
        Returns False if the cycle was skipped due to repeated nav failures.
        """
        if self._nav_failures >= MAX_NAV_FAILURES:
            logger.error(
                f"Navigation failed {self._nav_failures} times in a row - "
                "skipping this cycle. Check your character template and target position."
            )
            self._nav_failures = 0  # reset so we try again next cycle
            return False

        return_to_origin = self.cfg["navigation"].get("return_to_origin", True)
        origin = self._current_position() if return_to_origin else None
        if origin:
            logger.info(f"Origin recorded at {origin}")

        arrived = self._go_to_buff_spot()
        if not arrived:
            self._nav_failures += 1
        else:
            self._nav_failures = 0

        time.sleep(random.uniform(0.3, 0.8))
        self._do_buff()
        self._cycle_count += 1

        if origin:
            logger.info(f"Returning to origin {origin}")
            time.sleep(random.uniform(0.4, 0.9))
            self.navigator.navigate_to(origin[0], origin[1])

        return True

    def run(self):
        """Main loop: buff every ~5 minutes indefinitely."""
        self._running = True
        logger.info("Buff helper started. Press Ctrl+C to stop.")
        try:
            while self._running:
                self.run_once()
                interval = self._buff_interval()
                self._wait_with_countdown(interval)
        except KeyboardInterrupt:
            logger.info("Stopped by user.")
        finally:
            self._running = False

    def stop(self):
        self._running = False

    def _wait_with_countdown(self, seconds: float):
        """Sleep with a live Rich progress bar showing time until next buff."""
        total = int(seconds)
        with Progress(
            SpinnerColumn(),
            TextColumn(f"[cyan]Cycle #{self._cycle_count}[/cyan]"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeRemainingColumn(),
            console=console,
            transient=True,
        ) as progress:
            task = progress.add_task("Next buff", total=total)
            end = time.time() + seconds
            while self._running and not progress.finished:
                elapsed = total - max(0, end - time.time())
                progress.update(task, completed=elapsed)
                time.sleep(min(1.0, max(0, end - time.time())))
