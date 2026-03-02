import io
import logging
import numpy as np
from PIL import Image
from adb_controller import ADBController

logger = logging.getLogger(__name__)


class ScreenCapture:
    def __init__(self, adb: ADBController):
        self.adb = adb
        self._last_frame: np.ndarray | None = None

    def capture(self) -> np.ndarray:
        """Return a BGR numpy array of the current screen."""
        raw = self.adb.screenshot_raw()
        if not raw:
            logger.warning("Empty screenshot - reusing last frame")
            if self._last_frame is not None:
                return self._last_frame
            raise RuntimeError("No screenshot available and no cached frame")
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        arr = np.array(img)
        self._last_frame = arr[:, :, ::-1].copy()
        return self._last_frame

    def capture_region(self, x: int, y: int, w: int, h: int) -> np.ndarray:
        frame = self.capture()
        return frame[y:y+h, x:x+w]
