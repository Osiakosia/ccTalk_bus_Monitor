# python
import serial
from enum import Enum
from dataclasses import dataclass
from typing import List, Optional


class FrameType(Enum):
    """ccTalk frame types"""
    COMMAND = 0x00
    REPLY = 0x80


class CommandType(Enum):
    """Common ccTalk commands"""
    RESET = 1
    GET_STATUS = 2
    GET_DEVICE_ID = 4
    POLL = 254


@dataclass
class CCTalkFrame:
    """Represents a ccTalk bus frame"""
    destination: int
    source: int
    length: int
    header: int
    data: List[int]
    checksum: int = 0

    def calculate_checksum(self) -> int:
        """Calculate ccTalk checksum: (256 - (sum of bytes % 256)) % 256"""
        total = self.destination + self.length + self.source + self.header + sum(self.data)
        return (256 - (total % 256)) % 256

    def to_bytes(self) -> bytes:
        """Serialize frame to bytes (destination, length, source, header, data..., checksum)"""
        self.length = len(self.data)
        self.checksum = self.calculate_checksum()
        buf = bytearray([self.destination, self.length, self.source, self.header])
        buf.extend(self.data)
        buf.append(self.checksum)
        return bytes(buf)

    @staticmethod
    def from_bytes(raw: bytes) -> Optional["CCTalkFrame"]:
        """Parse bytes into a CCTalkFrame. Returns None on invalid/short data or checksum mismatch."""
        if not raw or len(raw) < 5:  # minimum: dest, len, source, header, checksum
            return None

        destination = raw[0]
        length = raw[1]
        source = raw[2]
        header = raw[3]

        expected_len = 4 + length + 1  # dest, len, source, header, data..., checksum
        if len(raw) < expected_len:
            return None

        data = list(raw[4:4 + length]) if length > 0 else []
        checksum = raw[4 + length]

        frame = CCTalkFrame(
            destination=destination,
            source=source,
            length=length,
            header=header,
            data=data,
            checksum=checksum,
        )

        if frame.calculate_checksum() != checksum:
            return None

        return frame


class CCTalkBusDescriptor:
    """Manages ccTalk bus serial communication"""

    def __init__(self, port: str = "COM4", baudrate: int = 9600, timeout: float = 1.0):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.serial: Optional[serial.Serial] = None

    def connect(self) -> bool:
        """Open serial port"""
        try:
            self.serial = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=self.timeout,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
            )
            print(f"Connected to {self.port}")
            return True
        except (serial.SerialException, ValueError) as e:
            print(f"Failed to open serial port {self.port}: {e}")
            self.serial = None
            return False

    def disconnect(self) -> None:
        """Close serial port"""
        if self.serial and self.serial.is_open:
            try:
                self.serial.close()
                print(f"Disconnected from {self.port}")
            except serial.SerialException as e:
                print(f"Error closing serial port: {e}")
        self.serial = None

    def send_frame(self, frame: CCTalkFrame) -> bool:
        """Write a frame to the serial port"""
        if not self.serial or not self.serial.is_open:
            print("Serial port not open")
            return False
        try:
            data = frame.to_bytes()
            print(f"[DEBUG] Sending frame: DEST={frame.destination} HDR={frame.header} LEN={frame.length} DATA={' '.join(f'{b:02X}' for b in data)}")
            self.serial.write(data)
            self.serial.flush()
            return True
        except serial.SerialException as e:
            print(f"Failed to send frame: {e}")
            return False

    def receive_frame(self) -> Optional[CCTalkFrame]:
        """Read one frame from the serial port and parse it"""
        if not self.serial or not self.serial.is_open:
            return None
        try:
            # Check if there's data available
            if self.serial.in_waiting == 0:
                return None

            # Read header (destination, length, source, header)
            header = self.serial.read(4)
            if len(header) < 4:
                return None

            destination = header[0]
            length = header[1]
            source = header[2]
            header_byte = header[3]

            # Read data bytes + checksum
            rest = self.serial.read(length + 1)
            if len(rest) < (length + 1):
                return None

            raw = header + rest
            frame = CCTalkFrame.from_bytes(raw)
            if frame:
                print(f"[DEBUG] Received frame: DEST={frame.destination} SRC={frame.source} HDR={frame.header} LEN={frame.length} DATA={' '.join(f'{b:02X}' for b in frame.data) if frame.data else 'none'}")
            return frame
        except serial.SerialException as e:
            print(f"Failed to receive frame: {e}")
            return None

    def send_command(self, destination: int, header: int, data: Optional[List[int]] = None) -> Optional[CCTalkFrame]:
        """Send a command frame and wait for a reply (if any)"""
        if data is None:
            data = []
        # Source should typically be 1 (host/master) when sending commands
        frame = CCTalkFrame(destination=destination, source=1, length=len(data), header=header, data=data)
        if not self.send_frame(frame):
            return None
        return self.receive_frame()

    # Convenience command methods
    def reset_device(self, destination: int) -> Optional[CCTalkFrame]:
        return self.send_command(destination, CommandType.RESET.value)

    def get_status(self, destination: int) -> Optional[CCTalkFrame]:
        return self.send_command(destination, CommandType.GET_STATUS.value)

    def get_device_id(self, destination: int) -> Optional[CCTalkFrame]:
        return self.send_command(destination, CommandType.GET_DEVICE_ID.value)

    def poll_device(self, destination: int) -> Optional[CCTalkFrame]:
        return self.send_command(destination, CommandType.POLL.value)
