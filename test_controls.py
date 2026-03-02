"""
Quick control test - walks left/right to verify ADB keyevents work in Artale.
No setup required.

Usage: python test_controls.py
"""
import subprocess
import time

# ---- config ----
DEVICE_ID = "RFCX305SEXL"  # your S24 USB - change if needed
KEY_LEFT  = "KEYCODE_DPAD_LEFT"
KEY_RIGHT = "KEYCODE_DPAD_RIGHT"
KEY_UP    = "KEYCODE_DPAD_UP"
DELAY_BEFORE_START = 5  # seconds to switch to the game
# ----------------

base = ["adb", "-s", DEVICE_ID]


def list_devices() -> list[str]:
    out = subprocess.run(["adb", "devices", "-l"], capture_output=True, text=True).stdout
    devices = []
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            device_id = parts[0]
            model = next((p[6:] for p in parts if p.startswith("model:")), "")
            devices.append((device_id, model))
    return devices


def pick_device() -> bool:
    global base
    devices = list_devices()
    if not devices:
        print("No ADB devices found.")
        return False
    if len(devices) == 1:
        device_id = devices[0][0]
        print(f"Device: {device_id} ({devices[0][1]})")
    else:
        print("Multiple devices found:")
        for i, (did, model) in enumerate(devices):
            print(f"  [{i}] {did}  ({model})")
        try:
            idx = int(input("Select device [0]: ").strip() or "0")
        except ValueError:
            idx = 0
        device_id = devices[idx][0]
        print(f"Using: {device_id}")
    base = ["adb", "-s", device_id]
    return True


def hold_key(keycode: str):
    subprocess.run(base + ["shell", "input", "keyevent", "--longpress", keycode], timeout=10)

def hold_key_by_sendevent(keycode: str):
    # This is a more "raw" way to send key events, which may work better for some games.
    # You may need to adjust the device path and event codes for your specific device.
    # Example for a common Android input device:
    device_path = "/dev/input/event0"  # TODO: find the correct event device for your game
    keycode_map = {
        KEY_LEFT: 105,   # KEY_LEFT
        KEY_RIGHT: 106,  # KEY_RIGHT
        KEY_UP: 103,     # KEY_UP
    }
    code = keycode_map.get(keycode)
    if code is None:
        print(f"Unsupported keycode: {keycode}")
        return
    subprocess.run(base + ["shell", "sendevent", device_path, "1", str(code), "1"], timeout=10)  # key down
    time.sleep(2)  # hold duration
    subprocess.run(base + ["shell", "sendevent", device_path, "1", str(code), "0"], timeout=10)  # key up

def swipe_tap(x1: int, y1: int, x2: int, y2: int, duration_ms: int = 100):
    """Simulate a human tap/swipe via input swipe."""
    subprocess.run(
        base + ["shell", "input", "swipe",
                str(x1), str(y1), str(x2), str(y2), str(duration_ms)],
        timeout=10
    )


if __name__ == "__main__":
    print(f"Using device: {DEVICE_ID}")
    print(f"\nSwitch to Artale now. Starting in {DELAY_BEFORE_START} seconds...")
    for i in range(DELAY_BEFORE_START, 0, -1):
        print(f"  {i}...")
        time.sleep(1)

    print("Walking RIGHT...")
    hold_key(KEY_RIGHT)
    time.sleep(0.5)

    print("Walking LEFT...")
    hold_key(KEY_LEFT)
    time.sleep(0.5)

    print("Walking RIGHT again...")
    hold_key(KEY_RIGHT)
    time.sleep(0.5)

    print("Pressing UP (portal)...")
    hold_key(KEY_UP)
    time.sleep(0.5)

    # Not work for now since /dev/input/event0 permission denied.
    # print("\nTesting sendevent method (hold RIGHT)...")
    # hold_key_by_sendevent(KEY_RIGHT)
    # time.sleep(0.5)

    print("Swipe tap test (fill in your coords)...")
    # Artale turn left button is around (260, 300) on S24, right button around (240, 574), portal up around (396, 400).
    swipe_tap(254, 294, 264, 300, 1000)  # tap left
    time.sleep(0.5)
    swipe_tap(234, 568, 244, 574, 1000)  # tap right
    time.sleep(0.5)
    swipe_tap(390, 394, 400, 400, 1000)  # tap up
    time.sleep(0.5)

    print("\nDone.")
