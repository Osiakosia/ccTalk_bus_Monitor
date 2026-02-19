"""
ccTalk Bus Monitor and Device Controller - Main CLI Interface

This is the main command-line interface for the ccTalk bus monitor
and device controller application.
"""

import sys
import time
import argparse
from datetime import datetime
from bus_monitor import CCTalkBusMonitor
from device_controller import CCTalkController
from cctalk_protocol import CCTalkPacket, CCTalkAddress, CCTalkHeader


def monitor_mode(port: str, baudrate: int, log_file: str = None):
    """
    Run in monitor mode - passively listen to bus traffic
    
    Args:
        port: Serial port name
        baudrate: Baud rate
        log_file: Optional log file path
    """
    print("=" * 80)
    print("ccTalk Bus Monitor - Monitor Mode")
    print("=" * 80)
    print(f"Port: {port}")
    print(f"Baud Rate: {baudrate}")
    if log_file:
        print(f"Log File: {log_file}")
    print("=" * 80)
    print()
    
    # Open log file if specified
    log_handle = None
    if log_file:
        try:
            log_handle = open(log_file, 'w')
            log_handle.write(f"ccTalk Bus Monitor Log - Started {datetime.now()}\n")
            log_handle.write("=" * 80 + "\n\n")
        except IOError as e:
            print(f"Warning: Could not open log file: {e}")
    
    def packet_handler(packet: CCTalkPacket, direction: str):
        """Handle received packets"""
        timestamp = datetime.now()
        formatted = CCTalkBusMonitor.format_packet(packet, timestamp, direction)
        print(formatted)
        
        if log_handle:
            log_handle.write(formatted + "\n")
            log_handle.flush()
    
    monitor = CCTalkBusMonitor(port, baudrate, on_packet_callback=packet_handler)
    
    try:
        monitor.start()
        print("Monitoring bus traffic... Press Ctrl+C to stop\n")
        
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nStopping monitor...")
    finally:
        monitor.stop()
        if log_handle:
            log_handle.close()
        print("Monitor stopped")


def controller_mode(port: str, baudrate: int):
    """
    Run in controller mode - interactive device control
    
    Args:
        port: Serial port name
        baudrate: Baud rate
    """
    print("=" * 80)
    print("ccTalk Bus Monitor - Controller Mode")
    print("=" * 80)
    print(f"Port: {port}")
    print(f"Baud Rate: {baudrate}")
    print("=" * 80)
    print()
    
    controller = CCTalkController(port, baudrate)
    
    try:
        controller.connect()
        print("Connected. Type 'help' for available commands.\n")
        
        while True:
            try:
                command = input("ccTalk> ").strip().lower()
                
                if not command:
                    continue
                
                if command == 'help' or command == '?':
                    print_help()
                
                elif command == 'quit' or command == 'exit':
                    break
                
                elif command == 'scan':
                    devices = controller.scan_devices()
                    print(f"\nFound {len(devices)} device(s): {devices}")
                
                elif command.startswith('poll '):
                    try:
                        addr = int(command.split()[1])
                        result = controller.poll_device(addr)
                        print(f"Poll device {addr}: {'ACK' if result else 'No response'}")
                    except (ValueError, IndexError):
                        print("Usage: poll <device_address>")
                
                elif command.startswith('reset '):
                    try:
                        addr = int(command.split()[1])
                        result = controller.reset_device(addr)
                        print(f"Reset device {addr}: {'ACK' if result else 'No response'}")
                    except (ValueError, IndexError):
                        print("Usage: reset <device_address>")
                
                elif command.startswith('info '):
                    try:
                        addr = int(command.split()[1])
                        print(f"Getting info for device {addr}...")
                        info = controller.get_device_info(addr)
                        if info:
                            print("Device Information:")
                            for key, value in info.items():
                                print(f"  {key}: {value}")
                        else:
                            print("No response from device")
                    except (ValueError, IndexError):
                        print("Usage: info <device_address>")
                
                elif command.startswith('status '):
                    try:
                        addr = int(command.split()[1])
                        status = controller.request_status(addr)
                        if status:
                            print(f"Status: {' '.join(f'{b:02X}' for b in status)}")
                        else:
                            print("No response from device")
                    except (ValueError, IndexError):
                        print("Usage: status <device_address>")
                
                elif command.startswith('inhibit '):
                    try:
                        parts = command.split()
                        addr = int(parts[1])
                        mask1 = int(parts[2], 16) if len(parts) > 2 else 0xFF
                        mask2 = int(parts[3], 16) if len(parts) > 3 else 0xFF
                        result = controller.set_inhibit_status(addr, mask1, mask2)
                        print(f"Set inhibit status: {'ACK' if result else 'No response'}")
                    except (ValueError, IndexError):
                        print("Usage: inhibit <device_address> [mask1_hex] [mask2_hex]")
                        print("Example: inhibit 2 FF FF  (enable all channels)")
                
                else:
                    print(f"Unknown command: {command}")
                    print("Type 'help' for available commands.")
                
                print()
                
            except KeyboardInterrupt:
                print()
                break
            except Exception as e:
                print(f"Error: {e}\n")
    
    finally:
        controller.disconnect()


def print_help():
    """Print help information"""
    print("\nAvailable commands:")
    print("  help, ?                    - Show this help message")
    print("  quit, exit                 - Exit the program")
    print("  scan                       - Scan for devices on the bus")
    print("  poll <addr>                - Poll a device")
    print("  reset <addr>               - Reset a device")
    print("  info <addr>                - Get device information")
    print("  status <addr>              - Get device status")
    print("  inhibit <addr> [m1] [m2]   - Set inhibit status (hex masks)")
    print("\nExamples:")
    print("  scan")
    print("  poll 2")
    print("  info 2")
    print("  inhibit 2 FF FF")
    print()


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='ccTalk Bus Monitor and Device Controller',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Monitor mode - passively listen to bus traffic
  python cctalk_main.py monitor /dev/ttyUSB0
  python cctalk_main.py monitor COM3 --baudrate 9600 --log traffic.log
  
  # Controller mode - interactive device control
  python cctalk_main.py controller /dev/ttyUSB0
  python cctalk_main.py controller COM3 --baudrate 9600
        """
    )
    
    parser.add_argument(
        'mode',
        choices=['monitor', 'controller'],
        help='Operation mode: monitor (passive listening) or controller (device control)'
    )
    
    parser.add_argument(
        'port',
        help='Serial port name (e.g., COM1, /dev/ttyUSB0)'
    )
    
    parser.add_argument(
        '-b', '--baudrate',
        type=int,
        default=9600,
        help='Baud rate (default: 9600)'
    )
    
    parser.add_argument(
        '-l', '--log',
        help='Log file path (monitor mode only)'
    )
    
    parser.add_argument(
        '-v', '--version',
        action='version',
        version='ccTalk Bus Monitor v1.0.0'
    )
    
    args = parser.parse_args()
    
    try:
        if args.mode == 'monitor':
            monitor_mode(args.port, args.baudrate, args.log)
        elif args.mode == 'controller':
            controller_mode(args.port, args.baudrate)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
