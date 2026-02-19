"""
ccTalk Bus Monitor

This module provides functionality to monitor ccTalk bus communication,
capturing and displaying all traffic between devices.
"""

import serial
import time
import threading
from datetime import datetime
from typing import Optional, Callable, List
from queue import Queue
from cctalk_protocol import CCTalkPacket, CCTalkHeader


class CCTalkBusMonitor:
    """
    Monitor ccTalk bus traffic
    Captures all communication on the serial bus and provides callbacks for packet processing
    """
    
    def __init__(self, port: str, baudrate: int = 9600, 
                 on_packet_callback: Optional[Callable[[CCTalkPacket, str], None]] = None):
        """
        Initialize the bus monitor
        
        Args:
            port: Serial port name (e.g., 'COM1', '/dev/ttyUSB0')
            baudrate: Baud rate (default 9600 for ccTalk)
            on_packet_callback: Callback function called when a packet is received
                               Signature: callback(packet: CCTalkPacket, direction: str)
        """
        self.port = port
        self.baudrate = baudrate
        self.on_packet_callback = on_packet_callback
        self.serial_port: Optional[serial.Serial] = None
        self.running = False
        self.monitor_thread: Optional[threading.Thread] = None
        self.packet_buffer = bytearray()
        self.packet_log: List[tuple] = []  # List of (timestamp, packet, direction)
        
    def start(self):
        """Start monitoring the bus"""
        if self.running:
            return
        
        try:
            self.serial_port = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=0.1
            )
            
            self.running = True
            self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
            self.monitor_thread.start()
            print(f"Bus monitor started on {self.port} at {self.baudrate} baud")
            
        except serial.SerialException as e:
            print(f"Failed to open serial port: {e}")
            raise
    
    def stop(self):
        """Stop monitoring the bus"""
        self.running = False
        
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2.0)
        
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
        
        print("Bus monitor stopped")
    
    def _monitor_loop(self):
        """Main monitoring loop (runs in separate thread)"""
        while self.running:
            try:
                # Read available data from serial port
                if self.serial_port and self.serial_port.in_waiting > 0:
                    data = self.serial_port.read(self.serial_port.in_waiting)
                    self.packet_buffer.extend(data)
                    self._process_buffer()
                else:
                    time.sleep(0.01)  # Small delay to prevent busy waiting
                    
            except serial.SerialException as e:
                print(f"Serial error: {e}")
                break
            except Exception as e:
                print(f"Monitor error: {e}")
    
    def _process_buffer(self):
        """Process accumulated data in buffer and extract packets"""
        while len(self.packet_buffer) >= 5:  # Minimum packet size
            # Try to parse a packet starting at the beginning
            if len(self.packet_buffer) >= 2:
                length = self.packet_buffer[1]  # Length field
                expected_size = 5 + length  # dest + len + src + header + data + checksum
                
                if len(self.packet_buffer) >= expected_size:
                    # Try to parse the packet
                    packet_bytes = bytes(self.packet_buffer[:expected_size])
                    packet = CCTalkPacket.from_bytes(packet_bytes)
                    
                    if packet:
                        # Valid packet found
                        timestamp = datetime.now()
                        self._handle_packet(packet, timestamp)
                        # Remove processed bytes from buffer
                        self.packet_buffer = self.packet_buffer[expected_size:]
                    else:
                        # Invalid packet, remove first byte and try again
                        self.packet_buffer.pop(0)
                else:
                    # Not enough data yet
                    break
            else:
                break
    
    def _handle_packet(self, packet: CCTalkPacket, timestamp: datetime):
        """Handle a received packet"""
        # Determine direction based on source/destination
        direction = "TX" if packet.source == 1 else "RX"
        
        # Store in log
        self.packet_log.append((timestamp, packet, direction))
        
        # Call user callback if provided
        if self.on_packet_callback:
            try:
                self.on_packet_callback(packet, direction)
            except Exception as e:
                print(f"Error in packet callback: {e}")
    
    def get_packet_log(self) -> List[tuple]:
        """Get the packet log"""
        return self.packet_log.copy()
    
    def clear_log(self):
        """Clear the packet log"""
        self.packet_log.clear()
    
    @staticmethod
    def format_packet(packet: CCTalkPacket, timestamp: datetime, direction: str) -> str:
        """Format a packet for display"""
        time_str = timestamp.strftime("%H:%M:%S.%f")[:-3]
        
        # Get header name if available
        try:
            header_name = CCTalkHeader(packet.header).name
        except ValueError:
            header_name = f"Unknown(0x{packet.header:02X})"
        
        # Format data
        data_str = ' '.join(f'{b:02X}' for b in packet.data) if packet.data else ''
        
        return (f"[{time_str}] {direction} | "
                f"Dst:{packet.destination:3d} Src:{packet.source:3d} | "
                f"Hdr:{header_name:30s} | "
                f"Len:{packet.length:3d} | "
                f"Data:[{data_str}] | "
                f"Chk:0x{packet.calculate_checksum():02X}")


def example_packet_handler(packet: CCTalkPacket, direction: str):
    """Example callback function for packet handling"""
    timestamp = datetime.now()
    print(CCTalkBusMonitor.format_packet(packet, timestamp, direction))


if __name__ == "__main__":
    import sys
    
    # Example usage
    if len(sys.argv) < 2:
        print("Usage: python bus_monitor.py <serial_port> [baudrate]")
        print("Example: python bus_monitor.py /dev/ttyUSB0 9600")
        sys.exit(1)
    
    port = sys.argv[1]
    baudrate = int(sys.argv[2]) if len(sys.argv) > 2 else 9600
    
    monitor = CCTalkBusMonitor(port, baudrate, on_packet_callback=example_packet_handler)
    
    try:
        monitor.start()
        print("\nMonitoring bus traffic... Press Ctrl+C to stop\n")
        
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nStopping monitor...")
        monitor.stop()
        print("Monitor stopped")
