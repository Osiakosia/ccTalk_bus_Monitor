from dataclasses import dataclass
from typing import List, Dict, Set
from collections import defaultdict
from ccTalk_frame_descriptor import CCTalkFrame, CCTalkBusDescriptor
from ccTalk_commands import get_command_name


@dataclass
class FrameStatistics:
    """Statistics for a single frame type"""
    command_id: int
    count: int = 0
    success_count: int = 0
    error_count: int = 0
    last_seen: str = ""


class CCTalkBusAnalyzer:
    """Analyzes ccTalk bus traffic"""

    def __init__(self, descriptor: CCTalkBusDescriptor):
        self.descriptor = descriptor
        self.frame_buffer: List[CCTalkFrame] = []
        self.statistics: Dict[int, FrameStatistics] = defaultdict(
            lambda: FrameStatistics(command_id=0)
        )
        self.device_map: Dict[int, str] = {}
        self.discovered_devices: Set[int] = set()
        self.sent_frames: List[CCTalkFrame] = []

    def capture_frame(self, frame: CCTalkFrame) -> None:
        """Capture and analyze a frame"""
        self.frame_buffer.append(frame)
        self._update_statistics(frame)

    def _update_statistics(self, frame: CCTalkFrame) -> None:
        """Update statistics for the frame"""
        cmd_id = frame.header
        stats = self.statistics[cmd_id]
        stats.command_id = cmd_id
        stats.count += 1

    def get_statistics_summary(self) -> str:
        """Get summary of captured statistics"""
        summary = "\n=== Frame Statistics ===\n"
        for cmd_id, stats in self.statistics.items():
            cmd_name = get_command_name(cmd_id)
            summary += f"{cmd_name:30s}: {stats.count:5d} frames\n"
        return summary

    def detect_errors(self) -> List[str]:
        """Detect errors in captured frames"""
        errors = []
        for i, frame in enumerate(self.frame_buffer):
            if frame.calculate_checksum() != frame.checksum:
                errors.append(f"Frame {i}: Checksum mismatch")
        return errors

    def print_captured_frames(self, count: int = 10) -> None:
        """Print last N captured frames"""
        print(f"\n=== Last {count} Frames ===")
        for frame in self.frame_buffer[-count:]:
            print(
                f"DEST: {frame.destination:3d} | "
                f"HDR: {frame.header:3d} ({get_command_name(frame.header):20s}) | "
                f"LEN: {frame.length:3d}"
            )
