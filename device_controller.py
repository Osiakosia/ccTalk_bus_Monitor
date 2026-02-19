"""
ccTalk Device Controller

This module provides functionality to control ccTalk devices,
send commands, and receive responses.
"""

import serial
import time
from typing import Optional, List
from cctalk_protocol import (
    CCTalkPacket, CCTalkProtocol, CCTalkAddress, CCTalkHeader
)


class CCTalkController:
    """
    ccTalk device controller
    Manages communication with ccTalk devices, sending commands and receiving responses
    """
    
    def __init__(self, port: str, baudrate: int = 9600, timeout: float = 1.0):
        """
        Initialize the controller
        
        Args:
            port: Serial port name (e.g., 'COM1', '/dev/ttyUSB0')
            baudrate: Baud rate (default 9600 for ccTalk)
            timeout: Response timeout in seconds
        """
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.serial_port: Optional[serial.Serial] = None
        self.response_timeout = timeout
    
    def connect(self):
        """Open the serial port connection"""
        try:
            self.serial_port = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=self.timeout
            )
            print(f"Connected to {self.port} at {self.baudrate} baud")
        except serial.SerialException as e:
            print(f"Failed to open serial port: {e}")
            raise
    
    def disconnect(self):
        """Close the serial port connection"""
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
            print("Disconnected")
    
    def is_connected(self) -> bool:
        """Check if connected to serial port"""
        return self.serial_port is not None and self.serial_port.is_open
    
    def send_packet(self, packet: CCTalkPacket) -> bool:
        """
        Send a ccTalk packet
        
        Args:
            packet: CCTalkPacket to send
            
        Returns:
            True if sent successfully, False otherwise
        """
        if not self.is_connected():
            print("Error: Not connected to serial port")
            return False
        
        try:
            packet_bytes = packet.to_bytes()
            self.serial_port.write(packet_bytes)
            self.serial_port.flush()
            return True
        except serial.SerialException as e:
            print(f"Error sending packet: {e}")
            return False
    
    def receive_packet(self, timeout: Optional[float] = None) -> Optional[CCTalkPacket]:
        """
        Receive a ccTalk packet
        
        Args:
            timeout: Optional timeout override in seconds
            
        Returns:
            CCTalkPacket if received, None if timeout or error
        """
        if not self.is_connected():
            print("Error: Not connected to serial port")
            return None
        
        if timeout is None:
            timeout = self.response_timeout
        
        start_time = time.time()
        buffer = bytearray()
        
        try:
            while time.time() - start_time < timeout:
                if self.serial_port.in_waiting > 0:
                    data = self.serial_port.read(self.serial_port.in_waiting)
                    buffer.extend(data)
                    
                    # Try to parse packet if we have minimum size
                    if len(buffer) >= 5:
                        length = buffer[1]
                        expected_size = 5 + length
                        
                        if len(buffer) >= expected_size:
                            packet_bytes = bytes(buffer[:expected_size])
                            packet = CCTalkPacket.from_bytes(packet_bytes)
                            if packet:
                                return packet
                            else:
                                # Invalid packet, remove first byte
                                buffer.pop(0)
                
                time.sleep(0.01)  # Small delay
            
            return None  # Timeout
            
        except serial.SerialException as e:
            print(f"Error receiving packet: {e}")
            return None
    
    def send_and_receive(self, packet: CCTalkPacket, 
                        timeout: Optional[float] = None) -> Optional[CCTalkPacket]:
        """
        Send a packet and wait for response
        
        Args:
            packet: CCTalkPacket to send
            timeout: Optional timeout override in seconds
            
        Returns:
            Response packet if received, None if timeout or error
        """
        # Clear any pending data
        if self.serial_port and self.serial_port.in_waiting > 0:
            self.serial_port.read(self.serial_port.in_waiting)
        
        if not self.send_packet(packet):
            return None
        
        return self.receive_packet(timeout)
    
    # High-level device operations
    
    def poll_device(self, device_address: int) -> bool:
        """
        Poll a device (simple poll)
        
        Args:
            device_address: Target device address
            
        Returns:
            True if device responded with ACK, False otherwise
        """
        packet = CCTalkProtocol.create_simple_poll(device_address)
        response = self.send_and_receive(packet)
        
        if response:
            return CCTalkProtocol.is_ack(response)
        return False
    
    def reset_device(self, device_address: int) -> bool:
        """
        Reset a device
        
        Args:
            device_address: Target device address
            
        Returns:
            True if device responded with ACK, False otherwise
        """
        packet = CCTalkProtocol.create_reset_device(device_address)
        response = self.send_and_receive(packet, timeout=2.0)  # Reset may take longer
        
        if response:
            return CCTalkProtocol.is_ack(response)
        return False
    
    def get_device_info(self, device_address: int) -> dict:
        """
        Get device information (serial number, product code, etc.)
        
        Args:
            device_address: Target device address
            
        Returns:
            Dictionary with device information
        """
        info = {}
        
        # Get serial number
        packet = CCTalkProtocol.create_request_serial_number(device_address)
        response = self.send_and_receive(packet)
        if response:
            info['serial_number'] = CCTalkProtocol.parse_ascii_response(response)
        
        # Small delay between commands
        time.sleep(0.1)
        
        # Get product code
        packet = CCTalkProtocol.create_request_product_code(device_address)
        response = self.send_and_receive(packet)
        if response:
            info['product_code'] = CCTalkProtocol.parse_ascii_response(response)
        
        return info
    
    def request_status(self, device_address: int) -> Optional[List[int]]:
        """
        Request device status
        
        Args:
            device_address: Target device address
            
        Returns:
            List of status bytes if received, None otherwise
        """
        packet = CCTalkProtocol.create_request_status(device_address)
        response = self.send_and_receive(packet)
        
        if response:
            return response.data
        return None
    
    def set_inhibit_status(self, device_address: int, mask1: int, mask2: int) -> bool:
        """
        Set inhibit status (enable/disable coin/bill channels)
        
        Args:
            device_address: Target device address
            mask1, mask2: 16-bit inhibit mask
            
        Returns:
            True if device responded with ACK, False otherwise
        """
        packet = CCTalkProtocol.create_modify_inhibit_status(device_address, mask1, mask2)
        response = self.send_and_receive(packet)
        
        if response:
            return CCTalkProtocol.is_ack(response)
        return False
    
    def scan_devices(self, start_address: int = 2, end_address: int = 50) -> List[int]:
        """
        Scan for active devices on the bus
        
        Args:
            start_address: Starting device address
            end_address: Ending device address
            
        Returns:
            List of responding device addresses
        """
        found_devices = []
        print(f"Scanning for devices (address {start_address}-{end_address})...")
        
        for address in range(start_address, end_address + 1):
            if self.poll_device(address):
                print(f"  Device found at address {address}")
                found_devices.append(address)
            time.sleep(0.05)  # Small delay between polls
        
        print(f"Scan complete. Found {len(found_devices)} device(s)")
        return found_devices


if __name__ == "__main__":
    import sys
    
    # Example usage
    if len(sys.argv) < 2:
        print("Usage: python device_controller.py <serial_port> [baudrate]")
        print("Example: python device_controller.py /dev/ttyUSB0 9600")
        sys.exit(1)
    
    port = sys.argv[1]
    baudrate = int(sys.argv[2]) if len(sys.argv) > 2 else 9600
    
    controller = CCTalkController(port, baudrate)
    
    try:
        controller.connect()
        
        # Scan for devices
        devices = controller.scan_devices()
        
        # Get info for each found device
        for device_addr in devices:
            print(f"\nDevice at address {device_addr}:")
            info = controller.get_device_info(device_addr)
            for key, value in info.items():
                print(f"  {key}: {value}")
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        controller.disconnect()
