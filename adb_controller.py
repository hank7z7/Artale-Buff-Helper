import subprocess
import random
import time
import logging

logger = logging.getLogger(__name__)


class ADBController:
    def __init__(self, device_id: str | None = None, timing: dict | None = None):
        self.device_id = device_id
        self._base = ["adb"]
        if device_id:
            self._base += ["-s", device_id]
        self._timing = timing or {
            "key_hold_min_ms": 80,
            "key_hold_max_ms": 180,
            "action_delay_min_ms": 120,
            "action_delay_max_ms": 450,
        }

    def _run(self, args: list[str], timeout: int = 10) -> str:
        try:
            result = subprocess.run(
                self._base + args,
                capture_output=True, text=True, timeout=timeout
            )
            if result.returncode != 0 and result.stderr:
                logger.debug(f"ADB stderr: {result.stderr.strip()}")
            return result.stdout.strip()
        except subprocess.TimeoutExpired:
            logger.warning(f"ADB command timed out: {args}")
            return ""

    def devices(self) -> list[str]:
        out = subprocess.run(["adb", "devices"], capture_output=True, text=True).stdout
        result = []
        for line in out.strip().splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 2 and parts[1] == "device":
                result.append(parts[0])
        return result

    def screen_size(self) -> tuple[int, int]:
        out = self._run(["shell", "wm", "size"])
        # "Physical size: 1080x2340"
        part = out.split(":")[-1].strip()
        w, h = part.split("x")
        return int(w), int(h)

    def screenshot_raw(self) -> bytes:
        try:
            result = subprocess.run(
                self._base + ["exec-out", "screencap", "-p"],
                capture_output=True, timeout=15
            )
            return result.stdout
        except subprocess.TimeoutExpired:
            logger.warning("Screenshot timed out")
            return b""

    # ------------------------------------------------------------------ #
    #  Human-like helpers                                                  #
    # ------------------------------------------------------------------ #

    def _jitter(self, x: int, y: int, px: int = 4) -> tuple[int, int]:
        return (
            x + random.randint(-px, px),
            y + random.randint(-px, px),
        )

    def _human_delay(self):
        min_ms = self._timing["action_delay_min_ms"]
        max_ms = self._timing["action_delay_max_ms"]
        time.sleep(random.randint(min_ms, max_ms) / 1000)

    def tap(self, x: int, y: int, jitter_px: int = 4):
        jx, jy = self._jitter(x, y, jitter_px)
        self._run(["shell", "input", "tap", str(jx), str(jy)])
        self._human_delay()

    def swipe(self, x1: int, y1: int, x2: int, y2: int, duration_ms: int = 200):
        # slight jitter on both endpoints
        jx1, jy1 = self._jitter(x1, y1, 3)
        jx2, jy2 = self._jitter(x2, y2, 3)
        dur = duration_ms + random.randint(-20, 20)
        self._run(["shell", "input", "swipe",
                   str(jx1), str(jy1), str(jx2), str(jy2), str(dur)])
        self._human_delay()

    def hold_key(self, keycode: str, duration_ms: int | None = None):
        """
        Simulate holding a key for a given duration.

        Runs a shell loop on-device in a single ADB call to avoid per-keypress
        round-trip overhead. Each iteration fires one keyevent + 50ms sleep.
        """
        if duration_ms is None:
            duration_ms = random.randint(
                self._timing["key_hold_min_ms"],
                self._timing["key_hold_max_ms"]
            )
        else:
            duration_ms += random.randint(-15, 15)
        duration_ms = max(50, duration_ms)

        # True key hold: ACTION_DOWN, wait, ACTION_UP — single ADB shell session.
        # usleep takes microseconds.
        shell_cmd = (
            f"input keyevent ACTION_DOWN {keycode}; "
            f"usleep {duration_ms * 1000}; "
            f"input keyevent ACTION_UP {keycode}"
        )
        shell_timeout = max(10, duration_ms // 1000 + 3)
        self._run(["shell", shell_cmd], timeout=shell_timeout)
