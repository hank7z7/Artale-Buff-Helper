"""
Debug viewer - shows live screen with character detection overlay.
Run this to verify your template is matching correctly before starting the main loop.

Usage: python debug_viewer.py
"""
import cv2
import yaml
from adb_controller import ADBController
from screen_capture import ScreenCapture
from character_detector import CharacterDetector


def load_config(path: str = "config.yaml") -> dict:
    with open(path, encoding='utf-8') as f:
        return yaml.safe_load(f)


def main():
    cfg = load_config()
    adb = ADBController(cfg["adb"].get("device_id"), cfg.get("timing"))

    devices = adb.devices()
    if not devices:
        print("No ADB devices found.")
        return

    capture = ScreenCapture(adb)
    detector = CharacterDetector(
        template_path=cfg["character"]["template_path"],
        threshold=cfg["character"]["detection_threshold"],
        search_region=cfg["character"].get("search_region"),
    )

    target_x = cfg["navigation"]["target_x"]
    target_y = cfg["navigation"]["target_y"]
    buttons = cfg["buff"].get("buttons", [])

    print("Debug viewer running. Press 'q' to quit, 's' to save a screenshot.")
    win = "Artale Debug Viewer"
    cv2.namedWindow(win, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win, 540, 960)

    while True:
        frame = capture.capture()
        result = detector.detect(frame)
        display = detector.draw_debug(frame, result)

        # Draw target location
        cv2.drawMarker(display, (target_x, target_y), (0, 165, 255),
                       cv2.MARKER_CROSS, 20, 2)
        cv2.putText(display, "TARGET", (target_x + 10, target_y - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 165, 255), 1)

        # Draw buff button locations
        for i, btn in enumerate(buttons):
            cv2.circle(display, (btn["x"], btn["y"]), 12, (255, 0, 255), 2)
            cv2.putText(display, f"BUFF{i+1}", (btn["x"] + 14, btn["y"] + 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 255), 1)

        # Status overlay
        status = f"Found: {result.found}  Conf: {result.confidence:.2f}"
        if result.found:
            status += f"  Pos: ({result.x}, {result.y})"
        cv2.putText(display, status, (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        cv2.imshow(win, display)
        key = cv2.waitKey(500) & 0xFF  # refresh ~2fps to avoid hammering ADB
        if key == ord('q'):
            break
        if key == ord('s'):
            path = "debug_screenshot.png"
            cv2.imwrite(path, display)
            print(f"Saved {path}")

    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
