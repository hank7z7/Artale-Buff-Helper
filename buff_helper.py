"""buff_helper.py — Artale buff helper

Usage:
    python buff_helper.py <mode> <device> [wait=N] <key1> [key2 ...]

Modes:
    local    - buff on same map, idle between cycles
    neighbor - press up to neighbor map, wait cooldown, return, buff

Arguments:
    wait=N   - max wait seconds before buffing (default: 290)

Example:
    python buff_helper.py local    RFCX305SEXL F1 F2
    python buff_helper.py neighbor RFCX305SEXL wait=180 F1 F2
"""
import sys
import time
import random
import subprocess

try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
except Exception:
    pass

ADB_PATH = r"adb.exe"  # TODO: set this to the full path of adb.exe in your scrcpy folder

BUFF_INTERVAL_MIN = 270   # seconds (4.5 min)
BUFF_INTERVAL_MAX = 290   # seconds (5.5 min)
LONGPRESS_MS      = 800   # hold duration for buff keys

# Android keycodes
KEYCODE_DPAD_LEFT  = "21"
KEYCODE_DPAD_RIGHT = "22"
KEYCODE_DPAD_UP    = "19"
KEYCODE_I          = "39"

KEYCODE_MAP = {
    "F1": "131", "F2": "132", "F3": "133", "F4": "134",
    "F5": "135", "F6": "136", "F7": "137", "F8": "138",
    "F9": "139", "F10": "140", "F11": "141", "F12": "142",
    "1": "8", "2": "9", "3": "10", "4": "11", "5": "12",
    "6": "13", "7": "14", "8": "15", "9": "16", "0": "7",
}


def adb(device: str, *args, timeout: int = 5) -> bool:
    cmd = [ADB_PATH, "-s", device] + list(args)
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout)
        return r.returncode == 0
    except Exception as e:
        print(f"[!] adb error: {e}")
        return False


def key_longpress(device: str, keycode: str, hold_ms: int = LONGPRESS_MS):
    """Long-press a key by holding it down then releasing."""
    adb(device, "shell", "input", "keyevent", "--longpress", keycode)


def key_tap(device: str, keycode: str):
    adb(device, "shell", "input", "keyevent", keycode)


def press_buffs(device: str, buff_keys: list[str]):
    print(f"[*] pressing buffs: {buff_keys}")
    for key in buff_keys:
        key_longpress(device, key)
        time.sleep(random.uniform(0.4, 0.9))


def idle_action(device: str):
    """Perform one random idle action: walk left/right or open/close info."""
    action = random.choice(["left", "right", "info"])
    if action == "left":
        hold = random.uniform(0.3, 1.2)
        print(f"[~] walk left {hold:.1f}s")
        adb(device, "shell", "input", "keyevent", "--longpress", KEYCODE_DPAD_LEFT)
        time.sleep(hold)
    elif action == "right":
        hold = random.uniform(0.3, 1.2)
        print(f"[~] walk right {hold:.1f}s")
        adb(device, "shell", "input", "keyevent", "--longpress", KEYCODE_DPAD_RIGHT)
        time.sleep(hold)
    else:
        print("[~] open/close info panel")
        key_tap(device, KEYCODE_I)
        time.sleep(random.uniform(1.0, 2.5))
        key_tap(device, KEYCODE_I)


def idle_loop(device: str, duration: float):
    """Fill `duration` seconds with random idle actions and short sleeps."""
    end = time.time() + duration
    while time.time() < end:
        remaining = end - time.time()
        # random sleep between actions (1–8s, capped to remaining)
        sleep_for = min(random.uniform(1.0, 8.0), remaining)
        time.sleep(sleep_for)
        if time.time() < end:
            idle_action(device)


def press_up(device: str):
    """Press up to enter/exit a portal. Waits 2s for map transition."""
    adb(device, "shell", "input", "keyevent", "--longpress", KEYCODE_DPAD_UP)
    time.sleep(2)



def main():
    if len(sys.argv) < 4:
        print("Usage: python buff_helper.py <mode> <device> <key1> [key2 ...]")
        print("  mode   : local | neighbor")
        print("Example: python buff_helper.py local RFCX305SEXL F1 F2")
        sys.exit(1)

    mode      = sys.argv[1].lower()
    device    = sys.argv[2]
    rest      = sys.argv[3:]

    wait_max = BUFF_INTERVAL_MAX
    buff_keys = []
    for arg in rest:
        if arg.startswith("wait="):
            wait_max = int(arg[5:])
        else:
            buff_keys.append(arg)

    if not buff_keys:
        print("Error: at least one buff key required")
        sys.exit(1)

    resolved = [KEYCODE_MAP.get(k.upper(), k) for k in buff_keys]
    wait_min = max(0, wait_max - 20)
    print(f"[*] mode    : {mode}")
    print(f"[*] device  : {device}")
    print(f"[*] buffs   : {buff_keys} -> keycodes {resolved}")
    print(f"[*] interval: {wait_min:.0f}-{wait_max:.0f}s")

    if not adb(device, "shell", "echo", "ok"):
        print(f"[!] cannot reach {device}.")
        sys.exit(1)
    print("[+] connected\n")

    while True:
        if mode == "neighbor":
            print("[>] Pressing UP to neighbor map...")
            press_up(device)

        press_buffs(device, resolved)

        if mode == "neighbor":
            print("[<] Pressing UP to return...")
            press_up(device)

        wait = random.uniform(wait_min, wait_max)
        print(f"[*] next buff in {wait:.0f}s...\n")
        if mode == "neighbor":
            time.sleep(wait)
        else:
            idle_loop(device, wait)




if __name__ == "__main__":
    main()
