import cv2
import numpy as np
from dataclasses import dataclass


@dataclass
class DetectionResult:
    found: bool
    x: int = 0
    y: int = 0
    confidence: float = 0.0


class CharacterDetector:
    def __init__(self, template_path: str, threshold: float = 0.75,
                 search_region: list | None = None):
        self.threshold = threshold
        self.search_region = search_region  # [x, y, w, h] or None
        self.template = self._load_template(template_path)

    def _load_template(self, path: str) -> np.ndarray:
        tmpl = cv2.imread(path, cv2.IMREAD_COLOR)
        if tmpl is None:
            raise FileNotFoundError(f"Template not found: {path}")
        return tmpl

    def reload_template(self, path: str):
        self.template = self._load_template(path)

    def detect(self, frame: np.ndarray) -> DetectionResult:
        if self.search_region:
            x, y, w, h = self.search_region
            roi = frame[y:y+h, x:x+w]
            offset_x, offset_y = x, y
        else:
            roi = frame
            offset_x, offset_y = 0, 0

        result = cv2.matchTemplate(roi, self.template, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(result)

        if max_val < self.threshold:
            return DetectionResult(found=False, confidence=max_val)

        th, tw = self.template.shape[:2]
        cx = offset_x + max_loc[0] + tw // 2
        cy = offset_y + max_loc[1] + th // 2

        return DetectionResult(found=True, x=cx, y=cy, confidence=max_val)

    def draw_debug(self, frame: np.ndarray, result: DetectionResult) -> np.ndarray:
        out = frame.copy()
        if result.found:
            th, tw = self.template.shape[:2]
            top_left = (result.x - tw // 2, result.y - th // 2)
            bottom_right = (result.x + tw // 2, result.y + th // 2)
            cv2.rectangle(out, top_left, bottom_right, (0, 255, 0), 2)
            cv2.circle(out, (result.x, result.y), 4, (0, 0, 255), -1)
            cv2.putText(out, f"{result.confidence:.2f}", top_left,
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        return out
