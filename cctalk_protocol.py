"""
ccTalk Protocol Implementation

This module implements the ccTalk serial communication protocol used in 
coin validators, bill acceptors, and other payment/vending machine peripherals.

Protocol Format:
[Destination] [Length] [Source] [Header] [Data...] [Checksum]

- Destination: Device address (1 byte)
- Length: Number of data bytes (1 byte, 0-252)
- Source: Source address (1 byte)
- Header: Command/response code (1 byte)
- Data: Variable length data (0-252 bytes)
- Checksum: 8-bit checksum (1 byte)
"""

from enum import IntEnum
from typing import List, Optional, Tuple
from dataclasses import dataclass


class CCTalkAddress(IntEnum):
    """Standard ccTalk device addresses"""
    BROADCAST = 0
    HOST = 1
    COIN_ACCEPTOR = 2
    BILL_VALIDATOR = 40
    HOPPER = 3
    CARD_READER = 50


class CCTalkHeader(IntEnum):
    """Common ccTalk command/response headers"""
    # Polling and identification
    SIMPLE_POLL = 254
    REQUEST_COMMS_REVISION = 4
    REQUEST_SERIAL_NUMBER = 242
    REQUEST_SOFTWARE_REVISION = 241
    REQUEST_PRODUCT_CODE = 244
    REQUEST_MANUFACTURER_ID = 246
    REQUEST_EQUIPMENT_CATEGORY_ID = 245
    
    # Status and control
    REQUEST_STATUS = 248
    REQUEST_VARIABLE_SET = 247
    MODIFY_INHIBIT_STATUS = 231
    REQUEST_INHIBIT_STATUS = 230
    RESET_DEVICE = 1
    
    # Bill validator specific
    REQUEST_BILL_ID = 157
    ROUTE_BILL = 154
    REQUEST_BILL_POSITION = 156
    
    # Coin acceptor specific
    REQUEST_COIN_ID = 184
    ROUTE_COIN = 210
    REQUEST_BUFFERED_CREDIT = 229
    READ_BUFFERED_CREDIT_OR_ERROR_CODES = 229
    
    # Hopper specific
    DISPENSE_COINS = 167
    REQUEST_HOPPER_STATUS = 176
    
    # Error codes
    ACK = 0
    NAK = 5


@dataclass
class CCTalkPacket:
    """Represents a ccTalk packet"""
    destination: int
    source: int
    header: int
    data: List[int]
    
    @property
    def length(self) -> int:
        """Get the length field value (number of data bytes)"""
        return len(self.data)
    
    def calculate_checksum(self) -> int:
        """
        Calculate ccTalk checksum
        Checksum = 256 - ([Dest] + [Len] + [Source] + [Header] + [Data bytes]) mod 256
        """
        total = self.destination + self.length + self.source + self.header
        total += sum(self.data)
        checksum = (256 - (total % 256)) % 256
        return checksum
    
    def to_bytes(self) -> bytes:
        """Convert packet to byte array"""
        packet = [
            self.destination,
            self.length,
            self.source,
            self.header
        ]
        packet.extend(self.data)
        packet.append(self.calculate_checksum())
        return bytes(packet)
    
    @classmethod
    def from_bytes(cls, data: bytes) -> Optional['CCTalkPacket']:
        """
        Parse a ccTalk packet from bytes
        Returns None if packet is invalid
        """
        if len(data) < 5:  # Minimum packet size
            return None
        
        destination = data[0]
        length = data[1]
        source = data[2]
        header = data[3]
        
        # Check if we have enough data
        expected_length = 5 + length  # dest + len + src + header + data + checksum
        if len(data) < expected_length:
            return None
        
        # Extract data bytes
        packet_data = list(data[4:4+length])
        checksum = data[4+length]
        
        # Create packet and verify checksum
        packet = cls(
            destination=destination,
            source=source,
            header=header,
            data=packet_data
        )
        
        if packet.calculate_checksum() != checksum:
            return None
        
        return packet
    
    def __str__(self) -> str:
        """String representation of packet"""
        data_str = ' '.join(f'{b:02X}' for b in self.data) if self.data else 'None'
        return (f"CCTalkPacket(Dest:{self.destination}, Src:{self.source}, "
                f"Header:{self.header}, Length:{self.length}, Data:[{data_str}], "
                f"Checksum:{self.calculate_checksum():02X})")
    
    def to_hex_string(self) -> str:
        """Convert packet to hex string representation"""
        return ' '.join(f'{b:02X}' for b in self.to_bytes())


class CCTalkProtocol:
    """ccTalk protocol helper class"""
    
    @staticmethod
    def create_simple_poll(destination: int, source: int = CCTalkAddress.HOST) -> CCTalkPacket:
        """Create a simple poll packet"""
        return CCTalkPacket(
            destination=destination,
            source=source,
            header=CCTalkHeader.SIMPLE_POLL,
            data=[]
        )
    
    @staticmethod
    def create_reset_device(destination: int, source: int = CCTalkAddress.HOST) -> CCTalkPacket:
        """Create a reset device packet"""
        return CCTalkPacket(
            destination=destination,
            source=source,
            header=CCTalkHeader.RESET_DEVICE,
            data=[]
        )
    
    @staticmethod
    def create_request_status(destination: int, source: int = CCTalkAddress.HOST) -> CCTalkPacket:
        """Create a request status packet"""
        return CCTalkPacket(
            destination=destination,
            source=source,
            header=CCTalkHeader.REQUEST_STATUS,
            data=[]
        )
    
    @staticmethod
    def create_request_serial_number(destination: int, source: int = CCTalkAddress.HOST) -> CCTalkPacket:
        """Create a request serial number packet"""
        return CCTalkPacket(
            destination=destination,
            source=source,
            header=CCTalkHeader.REQUEST_SERIAL_NUMBER,
            data=[]
        )
    
    @staticmethod
    def create_request_product_code(destination: int, source: int = CCTalkAddress.HOST) -> CCTalkPacket:
        """Create a request product code packet"""
        return CCTalkPacket(
            destination=destination,
            source=source,
            header=CCTalkHeader.REQUEST_PRODUCT_CODE,
            data=[]
        )
    
    @staticmethod
    def create_modify_inhibit_status(destination: int, mask1: int, mask2: int, 
                                     source: int = CCTalkAddress.HOST) -> CCTalkPacket:
        """
        Create a modify inhibit status packet
        mask1, mask2: 16-bit inhibit mask (coin/bill channels to enable/disable)
        """
        return CCTalkPacket(
            destination=destination,
            source=source,
            header=CCTalkHeader.MODIFY_INHIBIT_STATUS,
            data=[mask1, mask2]
        )
    
    @staticmethod
    def is_ack(packet: CCTalkPacket) -> bool:
        """Check if packet is an ACK response"""
        return packet.header == CCTalkHeader.ACK and packet.length == 0
    
    @staticmethod
    def is_nak(packet: CCTalkPacket) -> bool:
        """Check if packet is a NAK response"""
        return packet.header == CCTalkHeader.NAK
    
    @staticmethod
    def parse_ascii_response(packet: CCTalkPacket) -> str:
        """Parse ASCII data from packet response"""
        if packet.data:
            return ''.join(chr(b) for b in packet.data if 32 <= b <= 126)
        return ""
