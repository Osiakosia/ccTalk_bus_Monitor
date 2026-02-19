import time
from typing import Optional
from ccTalk_frame_descriptor import CCTalkBusDescriptor, CCTalkFrame
from ccTalk_bus_analyzer import CCTalkBusAnalyzer
from ccTalk_commands import get_command_name
from utils import log_message, get_timestamp


class CCTalkMonitor:
    """Real-time monitoring of ccTalk bus"""

    def __init__(
        self,
        descriptor: CCTalkBusDescriptor,
        analyzer: CCTalkBusAnalyzer,
        log_file: Optional[str] = None,
    ):
        self.descriptor = descriptor
        self.analyzer = analyzer
        self.log_file = log_file
        self.is_monitoring = False
        self.poll_interval = 0.5  # Poll devices every 0.5 seconds
        self.last_poll_time = 0
        self.device_addresses = list(range(1, 16))  # Scan addresses 1-15 (0 is broadcast)

    def start_monitoring(self, duration: int = None) -> None:
        """Start real-time monitoring with active polling"""
        self.is_monitoring = True
        start_time = time.time()
        self.last_poll_time = time.time()

        log_message("Starting bus monitoring with active polling...", self.log_file)

        try:
            while self.is_monitoring:
                if duration and (time.time() - start_time) > duration:
                    break

                current_time = time.time()

                # Actively poll devices at regular intervals
                if current_time - self.last_poll_time >= self.poll_interval:
                    self._poll_devices()
                    self.last_poll_time = current_time

                # Try to receive any frames (with timeout)
                frame = self.descriptor.receive_frame()
                if frame:
                    self._process_frame(frame, "Received")

                time.sleep(0.01)

        except KeyboardInterrupt:
            log_message("Monitoring stopped by user", self.log_file)
        except Exception as e:
            log_message(f"Error during monitoring: {e}", self.log_file)
        finally:
            self.stop_monitoring()

    def _poll_devices(self) -> None:
        """Poll all known devices on the bus"""
        for address in self.device_addresses:
            try:
                # Send POLL command (254)
                frame = self.descriptor.poll_device(address)
                if frame:
                    self._process_frame(frame, "Polled")
                    # Add this address to discovered devices
                    self.analyzer.discovered_devices.add(address)
            except Exception:
                pass

    def stop_monitoring(self) -> None:
        """Stop monitoring"""
        self.is_monitoring = False
        log_message("Bus monitoring stopped", self.log_file)

    def _process_frame(self, frame: CCTalkFrame, frame_type: str = "Received") -> None:
        """Process received frame"""
        self.analyzer.capture_frame(frame)

        cmd_name = get_command_name(frame.header)
        msg = (
            f"[{frame_type}] "
            f"DEST: {frame.destination:3d} | "
            f"SRC: {frame.source:3d} | "
            f"CMD: {cmd_name:30s} | "
            f"LEN: {frame.length:3d} | "
            f"DATA: {' '.join(f'{b:02X}' for b in frame.data) if frame.data else 'none'}"
        )
        log_message(msg, self.log_file)
