"""
Interactive setup wizard.
Run this once to configure device, character template, buff button, and target location.
"""
import os
import io
import cv2
import numpy as np
import yaml
from PIL import Image
from rich.console import Console
from rich.prompt import Prompt, Confirm
from adb_controller import ADBController

console = Console()
CONFIG_PATH = "config.yaml"
TEMPLATE_DIR = "templates"


def load_config() -> dict:
    with open(CONFIG_PATH, encoding='utf-8') as f:
        return yaml.safe_load(f)


def save_config(cfg: dict):
    with open(CONFIG_PATH, "w", encoding='utf-8') as f:
        yaml.dump(cfg, f, default_flow_style=False, sort_keys=False)
    console.print(f"[green]Config saved to {CONFIG_PATH}[/green]")


def screenshot_to_cv2(adb: ADBController) -> np.ndarray:
    raw = adb.screenshot_raw()
    if not raw:
        console.print("[red]Screenshot failed - check ADB connection.[/red]")
        raise KeyboardInterrupt("Screenshot failed")
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    arr = np.array(img)
    return arr[:, :, ::-1].copy()  # RGB -> BGR


# ------------------------------------------------------------------ #
#  Click-to-pick helpers                                               #
# ------------------------------------------------------------------ #

_click_result: dict = {}


def _mouse_click_cb(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        _click_result["x"] = x
        _click_result["y"] = y


def _mouse_rect_cb(event, x, y, flags, param):
    state = param
    if event == cv2.EVENT_LBUTTONDOWN:
        state["start"] = (x, y)
        state["drawing"] = True
    elif event == cv2.EVENT_MOUSEMOVE and state.get("drawing"):
        state["end"] = (x, y)
    elif event == cv2.EVENT_LBUTTONUP:
        state["end"] = (x, y)
        state["done"] = True


def pick_point(frame: np.ndarray, title: str) -> tuple[int, int]:
    """Show frame, let user left-click a point. Returns (x, y)."""
    _click_result.clear()
    win = title
    cv2.namedWindow(win, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win, 540, 960)
    cv2.setMouseCallback(win, _mouse_click_cb)
    console.print(f"[cyan]{title}[/cyan] - left-click the target, then press [bold]Enter[/bold]")
    while True:
        display = frame.copy()
        if "x" in _click_result:
            cv2.circle(display, (_click_result["x"], _click_result["y"]), 8, (0, 255, 0), -1)
        cv2.imshow(win, display)
        key = cv2.waitKey(30) & 0xFF
        if key == 13 and "x" in _click_result:  # Enter
            break
        if key == 27:  # Esc - cancel
            cv2.destroyWindow(win)
            raise KeyboardInterrupt("Setup cancelled")
    cv2.destroyWindow(win)
    return _click_result["x"], _click_result["y"]


def pick_rect(frame: np.ndarray, title: str) -> tuple[int, int, int, int]:
    """Show frame, let user drag a rectangle. Returns (x, y, w, h)."""
    state = {"drawing": False, "done": False, "start": None, "end": None}
    win = title
    cv2.namedWindow(win, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win, 540, 960)
    cv2.setMouseCallback(win, _mouse_rect_cb, state)
    console.print(f"[cyan]{title}[/cyan] - drag to select region, then press [bold]Enter[/bold]")
    while True:
        display = frame.copy()
        if state.get("start") and state.get("end"):
            cv2.rectangle(display, state["start"], state["end"], (0, 255, 0), 2)
        cv2.imshow(win, display)
        key = cv2.waitKey(30) & 0xFF
        if key == 13 and state.get("done"):  # Enter
            break
        if key == 27:
            cv2.destroyWindow(win)
            raise KeyboardInterrupt("Setup cancelled")
    cv2.destroyWindow(win)
    x1, y1 = state["start"]
    x2, y2 = state["end"]
    x, y = min(x1, x2), min(y1, y2)
    w, h = abs(x2 - x1), abs(y2 - y1)
    return x, y, w, h


# ------------------------------------------------------------------ #
#  Setup steps                                                         #
# ------------------------------------------------------------------ #

def step_device(cfg: dict) -> ADBController:
    console.rule("[bold]Step 1 - ADB Device[/bold]")
    adb = ADBController()
    devices = adb.devices()
    if not devices:
        console.print("[red]No ADB devices found. Connect your phone and enable USB debugging.[/red]")
        raise SystemExit(1)
    if len(devices) == 1:
        device_id = devices[0]
        console.print(f"Using device: [bold]{device_id}[/bold]")
    else:
        for i, d in enumerate(devices):
            console.print(f"  [{i}] {d}")
        try:
            idx = int(input("Select device index [0]: ").strip() or "0")
        except (ValueError, EOFError):
            idx = 0
        device_id = devices[idx]
        console.print(f"Using device: [bold]{device_id}[/bold]")
    cfg["adb"]["device_id"] = device_id
    return ADBController(device_id)


def step_character_template(adb: ADBController, cfg: dict):
    console.rule("[bold]Step 2 - Character Template[/bold]")
    console.print("Take a screenshot and drag a box around your character sprite.")
    frame = screenshot_to_cv2(adb)
    x, y, w, h = pick_rect(frame, "Drag around character sprite")
    if w < 5 or h < 5:
        console.print("[red]Selection too small, try again.[/red]")
        return step_character_template(adb, cfg)

    os.makedirs(TEMPLATE_DIR, exist_ok=True)
    tmpl_path = os.path.join(TEMPLATE_DIR, "character.png")
    crop = frame[y:y+h, x:x+w]
    cv2.imwrite(tmpl_path, crop)
    cfg["character"]["template_path"] = tmpl_path
    console.print(f"[green]Template saved: {tmpl_path} ({w}x{h}px)[/green]")


def step_nav_buttons(adb: ADBController, cfg: dict):
    console.rule("[bold]Step 3 - Navigation Buttons[/bold]")
    console.print("Click each on-screen navigation button (left, right, up/portal).")
    frame = screenshot_to_cv2(adb)
    lx, ly = pick_point(frame, "Click the LEFT button")
    console.print(f"[green]Left button: ({lx}, {ly})[/green]")
    frame = screenshot_to_cv2(adb)
    rx, ry = pick_point(frame, "Click the RIGHT button")
    console.print(f"[green]Right button: ({rx}, {ry})[/green]")
    frame = screenshot_to_cv2(adb)
    ux, uy = pick_point(frame, "Click the UP / portal button")
    console.print(f"[green]Up button: ({ux}, {uy})[/green]")
    cfg["navigation"]["nav_buttons"] = {
        "left":  {"x": lx, "y": ly},
        "right": {"x": rx, "y": ry},
        "up":    {"x": ux, "y": uy},
    }


def step_buff_buttons(adb: ADBController, cfg: dict):
    console.rule("[bold]Step 4 - Buff Buttons[/bold]")
    console.print("Click each buff button on screen. You can add multiple.")
    buttons = []
    while True:
        frame = screenshot_to_cv2(adb)
        label = f"Click buff button #{len(buttons)+1}"
        x, y = pick_point(frame, label)
        buttons.append({"x": x, "y": y})
        console.print(f"[green]Button {len(buttons)} set to ({x}, {y})[/green]")
        if not Confirm.ask("Add another buff button?", default=False):
            break
    cfg["buff"]["buttons"] = buttons


def step_target_location(adb: ADBController, cfg: dict):
    console.rule("[bold]Step 5 - Navigation Target[/bold]")
    console.print("Navigate your character close to the buff spot, then take a fresh screenshot.")
    input("Press Enter when your character is near the buff spot...")
    frame = screenshot_to_cv2(adb)
    console.print("Click on where your character should stand to use the buff.")
    x, y = pick_point(frame, "Click the target buff spot")
    cfg["navigation"]["target_x"] = x
    cfg["navigation"]["target_y"] = y
    console.print(f"[green]Target location set to ({x}, {y})[/green]")


def step_return_to_origin(cfg: dict):
    console.rule("[bold]Step 5 - Return to Origin[/bold]")
    val = Confirm.ask("Return to original position after buffing?", default=True)
    cfg["navigation"]["return_to_origin"] = val


def step_search_region(adb: ADBController, cfg: dict):
    console.rule("[bold]Step 6 - Search Region (optional)[/bold]")
    if not Confirm.ask("Restrict character detection to a sub-region of the screen? (faster, more reliable)", default=False):
        cfg["character"]["search_region"] = None
        return
    frame = screenshot_to_cv2(adb)
    x, y, w, h = pick_rect(frame, "Drag the region where your character can appear")
    cfg["character"]["search_region"] = [x, y, w, h]
    console.print(f"[green]Search region set to x={x} y={y} w={w} h={h}[/green]")


# ------------------------------------------------------------------ #
#  Entry point                                                         #
# ------------------------------------------------------------------ #

def run_setup():
    console.print("[bold magenta]Artale Buff Helper - Setup Wizard[/bold magenta]\n")
    cfg = load_config()

    try:
        adb = step_device(cfg)
        step_character_template(adb, cfg)
        step_buff_buttons(adb, cfg)
        step_target_location(adb, cfg)
        step_return_to_origin(cfg)
        step_search_region(adb, cfg)
    except KeyboardInterrupt:
        console.print("\n[yellow]Setup cancelled.[/yellow]")
        return

    save_config(cfg)
    console.print("\n[bold green]Setup complete! Run [white]python main.py[/white] to start.[/bold green]")


if __name__ == "__main__":
    run_setup()
