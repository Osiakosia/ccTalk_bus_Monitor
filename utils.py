import os
from datetime import datetime
from typing import List


def format_frame_data(data: List[int]) -> str:
    """Convert list of integers to hex string"""
    return " ".join(f"{b:02X}" for b in data)


def create_log_directory(log_dir: str) -> bool:
    """Create log directory if it doesn't exist"""
    try:
        os.makedirs(log_dir, exist_ok=True)
        return True
    except OSError as e:
        print(f"Failed to create log directory: {e}")
        return False


def get_timestamp() -> str:
    """Get current timestamp"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def log_message(message: str, log_file: str = None) -> None:
    """Log message with timestamp"""
    timestamp = get_timestamp()
    formatted_msg = f"[{timestamp}] {message}"
    print(formatted_msg)

    if log_file:
        try:
            with open(log_file, "a") as f:
                f.write(formatted_msg + "\n")
        except IOError as e:
            print(f"Failed to write to log file: {e}")
