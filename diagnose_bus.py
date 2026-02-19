#!/usr/bin/env python3
"""
ccTalk Bus Diagnostic Tool
This script helps diagnose issues with ccTalk bus communication
"""

import serial
import time
import sys
from config import SERIAL_PORT, BAUDRATE, TIMEOUT
from ccTalk_frame_descriptor import CCTalkBusDescriptor, CCTalkFrame


def test_serial_connection(port: str, baudrate: int) -> bool:
    """Test if serial port can be opened"""
    print(f"\n1. Testing Serial Connection...")
    print(f"   Port: {port}, Baudrate: {baudrate}")

    try:
        ser = serial.Serial(
            port=port,
            baudrate=baudrate,
            timeout=0.5,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
        )
        print(f"   ✓ Serial port opened successfully")
        ser.close()
        return True
    except Exception as e:
        print(f"   ✗ Failed to open serial port: {e}")
        print(f"   Check: COM port name, USB cable connection, driver installation")
        return False


def test_data_on_bus(port: str, baudrate: int, duration: float = 5.0) -> bool:
    """Check if any data appears on the bus without polling"""
    print(f"\n2. Monitoring Bus for Unsolicited Data ({duration}s)...")
    print(f"   Listening without sending any commands...")

    try:
        ser = serial.Serial(
            port=port,
            baudrate=baudrate,
            timeout=0.1,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
        )

        start_time = time.time()
        bytes_received = 0
        frames_received = 0

        while time.time() - start_time < duration:
            data = ser.read(1)
            if data:
                bytes_received += len(data)
                print(f"      Received byte: 0x{data[0]:02X}")
            time.sleep(0.01)

        ser.close()

        if bytes_received > 0:
            print(f"   ✓ Received {bytes_received} bytes - bus is transmitting")
            return True
        else:
            print(f"   ⚠ No data received - bus might be inactive")
            return False

    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False


def test_device_polling(port: str, baudrate: int) -> bool:
    """Test polling devices on the bus"""
    print(f"\n3. Polling Devices (Addresses 1-15)...")

    descriptor = CCTalkBusDescriptor(port=port, baudrate=baudrate, timeout=1.0)

    if not descriptor.connect():
        print(f"   ✗ Failed to connect")
        return False

    devices_found = []

    try:
        for address in range(1, 16):
            print(f"   Polling address {address:2d}... ", end="", flush=True)

            # Send POLL command (254)
            frame = descriptor.poll_device(address)

            if frame:
                print(f"✓ Response received")
                devices_found.append(address)
            else:
                print(f"✗ No response")

            time.sleep(0.2)

    finally:
        descriptor.disconnect()

    if devices_found:
        print(f"\n   ✓ Found {len(devices_found)} device(s): {devices_found}")
        return True
    else:
        print(f"\n   ✗ No devices found on bus")
        print(f"   Check: Bus cables, device power, device addresses")
        return False


def test_bus_communication(port: str, baudrate: int) -> bool:
    """Test sending and receiving with a specific device"""
    print(f"\n4. Testing Device Communication...")

    descriptor = CCTalkBusDescriptor(port=port, baudrate=baudrate, timeout=1.0)

    if not descriptor.connect():
        print(f"   ✗ Failed to connect")
        return False

    try:
        print(f"   Attempting to get device ID from address 1...")
        frame = descriptor.get_device_id(1)

        if frame:
            print(f"   ✓ Received response")
            print(f"      Destination: {frame.destination}")
            print(f"      Header: {frame.header}")
            print(f"      Length: {frame.length}")
            print(f"      Data: {' '.join(f'0x{b:02X}' for b in frame.data) if frame.data else 'none'}")
            return True
        else:
            print(f"   ✗ No response from device")
            return False

    finally:
        descriptor.disconnect()


def main():
    """Run all diagnostics"""
    print("=" * 60)
    print("ccTalk Bus Diagnostic Tool")
    print("=" * 60)

    results = []

    # Test 1: Serial connection
    results.append(("Serial Connection", test_serial_connection(SERIAL_PORT, BAUDRATE)))

    if not results[0][1]:
        print("\n✗ Cannot proceed - serial port unavailable")
        sys.exit(1)

    # Test 2: Bus data
    results.append(("Unsolicited Data", test_data_on_bus(SERIAL_PORT, BAUDRATE, duration=5.0)))

    # Test 3: Device polling
    results.append(("Device Polling", test_device_polling(SERIAL_PORT, BAUDRATE)))

    # Test 4: Device communication
    results.append(("Device Communication", test_bus_communication(SERIAL_PORT, BAUDRATE)))

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{test_name:30s} {status}")

    all_passed = all(r[1] for r in results)

    if all_passed:
        print("\n✓ All tests passed!")
    else:
        print("\n⚠ Some tests failed. Check the output above for details.")
        print("\nPossible issues:")
        print("  - Wrong COM port (check Device Manager)")
        print("  - Wrong baudrate (should be 9600 for ccTalk)")
        print("  - No devices on the bus or devices not powered")
        print("  - Bus wiring issues (check cables and termination)")
        print("  - Device addresses not configured correctly")

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())

