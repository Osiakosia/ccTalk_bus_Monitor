#!/usr/bin/env python3
"""
Example usage of the ccTalk Bus Monitor and Device Controller

This script demonstrates various ways to use the ccTalk library.
"""

import time
from device_controller import CCTalkController
from bus_monitor import CCTalkBusMonitor
from cctalk_protocol import (
    CCTalkPacket, CCTalkProtocol, CCTalkAddress, CCTalkHeader
)


def example_device_scan():
    """Example: Scan for devices on the bus"""
    print("Example 1: Device Scanning")
    print("-" * 50)
    
    # Note: This will fail if no serial port is connected
    # Replace with your actual serial port
    port = "/dev/ttyUSB0"  # Linux
    # port = "COM3"  # Windows
    
    controller = CCTalkController(port, baudrate=9600)
    
    try:
        controller.connect()
        devices = controller.scan_devices(start_address=2, end_address=10)
        print(f"Found devices: {devices}")
    except Exception as e:
        print(f"Error: {e}")
        print("(This is expected if no serial port is connected)")
    finally:
        controller.disconnect()
    
    print()


def example_device_info():
    """Example: Get information from a specific device"""
    print("Example 2: Device Information")
    print("-" * 50)
    
    port = "/dev/ttyUSB0"  # Replace with your port
    device_address = CCTalkAddress.COIN_ACCEPTOR
    
    controller = CCTalkController(port, baudrate=9600)
    
    try:
        controller.connect()
        
        # Poll device
        if controller.poll_device(device_address):
            print(f"Device {device_address} is responding")
            
            # Get device info
            info = controller.get_device_info(device_address)
            print("Device Information:")
            for key, value in info.items():
                print(f"  {key}: {value}")
        else:
            print(f"Device {device_address} not responding")
            
    except Exception as e:
        print(f"Error: {e}")
        print("(This is expected if no serial port is connected)")
    finally:
        controller.disconnect()
    
    print()


def example_packet_creation():
    """Example: Create and inspect ccTalk packets"""
    print("Example 3: Packet Creation and Inspection")
    print("-" * 50)
    
    # Create a simple poll packet
    packet = CCTalkProtocol.create_simple_poll(
        destination=CCTalkAddress.COIN_ACCEPTOR,
        source=CCTalkAddress.HOST
    )
    
    print("Simple Poll Packet:")
    print(f"  {packet}")
    print(f"  Hex: {packet.to_hex_string()}")
    print(f"  Bytes: {list(packet.to_bytes())}")
    print()
    
    # Create a reset device packet
    packet = CCTalkProtocol.create_reset_device(
        destination=CCTalkAddress.BILL_VALIDATOR
    )
    
    print("Reset Device Packet:")
    print(f"  {packet}")
    print(f"  Hex: {packet.to_hex_string()}")
    print()
    
    # Create a modify inhibit status packet
    packet = CCTalkProtocol.create_modify_inhibit_status(
        destination=CCTalkAddress.COIN_ACCEPTOR,
        mask1=0xFF,
        mask2=0xFF
    )
    
    print("Modify Inhibit Status Packet (enable all channels):")
    print(f"  {packet}")
    print(f"  Hex: {packet.to_hex_string()}")
    print()


def example_packet_parsing():
    """Example: Parse ccTalk packets from bytes"""
    print("Example 4: Packet Parsing")
    print("-" * 50)
    
    # Example ACK packet: Dest=1, Len=0, Src=2, Header=0, Checksum
    ack_bytes = bytes([0x01, 0x00, 0x02, 0x00, 0xFD])
    
    packet = CCTalkPacket.from_bytes(ack_bytes)
    if packet:
        print("Parsed ACK packet:")
        print(f"  {packet}")
        print(f"  Is ACK: {CCTalkProtocol.is_ack(packet)}")
    else:
        print("Failed to parse packet")
    
    print()
    
    # Example packet with data
    data_bytes = bytes([0x01, 0x03, 0x02, 0xF2, 0x31, 0x32, 0x33, 0x45])
    
    packet = CCTalkPacket.from_bytes(data_bytes)
    if packet:
        print("Parsed packet with data:")
        print(f"  {packet}")
        print(f"  Data as ASCII: {CCTalkProtocol.parse_ascii_response(packet)}")
    else:
        print("Failed to parse packet")
    
    print()


def example_monitor_callback():
    """Example: Monitor mode with custom callback"""
    print("Example 5: Bus Monitoring (with callback)")
    print("-" * 50)
    print("Note: This example shows how to set up monitoring,")
    print("but won't run without a connected serial port.")
    print()
    
    def custom_handler(packet, direction):
        """Custom packet handler"""
        print(f"[{direction}] Packet: Dest={packet.destination}, "
              f"Src={packet.source}, Header=0x{packet.header:02X}")
        
        if packet.header == CCTalkHeader.SIMPLE_POLL:
            print("  -> Simple Poll detected")
        elif CCTalkProtocol.is_ack(packet):
            print("  -> ACK response")
    
    # This is how you would set up the monitor
    # monitor = CCTalkBusMonitor('/dev/ttyUSB0', 9600, on_packet_callback=custom_handler)
    # monitor.start()
    # time.sleep(10)  # Monitor for 10 seconds
    # monitor.stop()
    
    print("Code example:")
    print("  monitor = CCTalkBusMonitor(port, baudrate, on_packet_callback=handler)")
    print("  monitor.start()")
    print("  # ... monitoring happens in background ...")
    print("  monitor.stop()")
    print()


def main():
    """Run all examples"""
    print("=" * 70)
    print("ccTalk Bus Monitor and Device Controller - Examples")
    print("=" * 70)
    print()
    
    # Examples that don't require hardware
    example_packet_creation()
    example_packet_parsing()
    example_monitor_callback()
    
    # Examples that require hardware (will show errors if not connected)
    print("\nHardware-dependent examples (will fail without connected devices):")
    print("=" * 70)
    example_device_scan()
    example_device_info()
    
    print("=" * 70)
    print("Examples complete!")
    print()
    print("To use with actual hardware:")
    print("  1. Edit this file and set the correct serial port")
    print("  2. Connect your ccTalk devices")
    print("  3. Run the examples again")


if __name__ == "__main__":
    main()
