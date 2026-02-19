# python
import sys
import os
import importlib
import importlib.util
import config
from utils import create_log_directory, log_message
from ccTalk_frame_descriptor import CCTalkBusDescriptor


def _import_class(module_name: str, class_name: str):
    """Import a class from a module; try normal import, then load local file fallback."""
    try:
        mod = importlib.import_module(module_name)
    except ModuleNotFoundError:
        try:
            base = os.path.dirname(__file__)
            path = os.path.join(base, f"{module_name}.py")
            spec = importlib.util.spec_from_file_location(module_name, path)
            if not spec or not spec.loader:
                return None
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        except Exception:
            return None
    except Exception:
        return None

    return getattr(mod, class_name, None)


def run_cli(duration: int | None = None):
    CCTalkBusAnalyzer = _import_class("ccTalk_bus_analyzer", "CCTalkBusAnalyzer")
    CCTalkMonitor = _import_class("ccTalk_monitor", "CCTalkMonitor")
    if not CCTalkBusAnalyzer or not CCTalkMonitor:
        print("Required runtime modules not available. Aborting CLI run.")
        return

    create_log_directory(config.LOG_DIR)
    log_file = os.path.join(config.LOG_DIR, config.LOG_FILE)

    log_message("=== ccTalk Bus Analyzer (CLI) ===", log_file)
    log_message(f"Connecting to {config.SERIAL_PORT}...", log_file)

    descriptor = CCTalkBusDescriptor(
        port=getattr(config, "SERIAL_PORT", "COM4"),
        baudrate=getattr(config, "BAUDRATE", 9600),
        timeout=getattr(config, "TIMEOUT", 1.0),
    )

    if not descriptor.connect():
        log_message("Failed to connect to ccTalk bus", log_file)
        return

    analyzer = CCTalkBusAnalyzer(descriptor)
    monitor = CCTalkMonitor(descriptor, analyzer, log_file)

    try:
        dur = duration if duration is not None else getattr(config, "CLI_DURATION", 30)
        monitor.start_monitoring(duration=dur)

        try:
            print(analyzer.get_statistics_summary())
        except Exception:
            pass

        try:
            analyzer.print_captured_frames(10)
        except Exception:
            pass

        try:
            errors = analyzer.detect_errors() or []
        except Exception:
            errors = []

        if errors:
            print("\n=== Detected Errors ===")
            for err in errors:
                print(err)

    finally:
        descriptor.disconnect()
        log_message("Analyzer closed", log_file)


def run_gui():
    CCTalkGUI = _import_class("ccTalk_gui", "CCTalkGUI")
    if not CCTalkGUI:
        print("GUI module not available. Run with --cli for CLI mode.")
        return

    try:
        import tkinter as tk
    except Exception:
        print("tkinter not available; use --cli")
        return

    root = tk.Tk()
    app = CCTalkGUI(root)
    root.mainloop()


def _parse_args(argv):
    cli = False
    duration = None
    for i, a in enumerate(argv[1:], start=1):
        if a in ("--cli", "-c"):
            cli = True
        elif a.startswith("--duration="):
            try:
                duration = int(a.split("=", 1)[1])
            except Exception:
                pass
        elif a == "--duration" and i + 1 < len(argv):
            try:
                duration = int(argv[i + 1])
            except Exception:
                pass
    return cli, duration


if __name__ == "__main__":
    cli_mode, cli_duration = _parse_args(sys.argv)
    if cli_mode:
        run_cli(duration=cli_duration)
    else:
        run_gui()
