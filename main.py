import argparse
import logging
import os
import sys
import yaml
from rich.logging import RichHandler


def _setup_logging(debug: bool, log_file: str | None):
    handlers = [RichHandler(rich_tracebacks=True)]
    if log_file:
        os.makedirs(os.path.dirname(log_file) or ".", exist_ok=True)
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))
    logging.basicConfig(
        level=logging.DEBUG if debug else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
        handlers=handlers,
    )


def load_config(path: str) -> dict:
    if not os.path.exists(path):
        print(f"Config not found: {path}\nRun 'python setup.py' first.")
        sys.exit(1)
    with open(path, encoding='utf-8') as f:
        return yaml.safe_load(f)


def validate_config(cfg: dict):
    errors = []

    tmpl = cfg["character"]["template_path"]
    if not os.path.exists(tmpl):
        errors.append(f"Character template missing: {tmpl}  →  run 'python setup.py'")

    buttons = cfg["buff"].get("buttons", [])
    if not buttons:
        errors.append("No buff buttons configured  →  run 'python setup.py'")
    elif all(b["x"] == 0 and b["y"] == 0 for b in buttons):
        errors.append("Buff buttons are still at (0,0)  →  run 'python setup.py'")

    tx, ty = cfg["navigation"]["target_x"], cfg["navigation"]["target_y"]
    if tx == 0 and ty == 0:
        errors.append("Navigation target is still (0,0)  →  run 'python setup.py'")

    if errors:
        print("Pre-flight check failed:")
        for e in errors:
            print(f"  • {e}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Artale Buff Helper")
    parser.add_argument("--config", default="config.yaml", help="Path to config file")
    parser.add_argument("--once", action="store_true", help="Run buff cycle once and exit")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")
    parser.add_argument("--log", default=None, metavar="FILE",
                        help="Also write logs to this file (e.g. logs/run.log)")
    parser.add_argument("--setup", action="store_true", help="Launch the setup wizard")
    args = parser.parse_args()

    if args.setup:
        from setup import run_setup
        run_setup()
        return

    _setup_logging(args.debug, args.log)
    cfg = load_config(args.config)
    validate_config(cfg)

    from buff_helper import BuffHelper
    helper = BuffHelper(cfg)

    if args.once:
        helper.run_once()
    else:
        helper.run()


if __name__ == "__main__":
    main()
