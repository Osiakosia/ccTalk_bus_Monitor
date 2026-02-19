# ccTalk Bus Monitor and Device Controller

A comprehensive Python implementation for monitoring ccTalk bus communication and controlling ccTalk devices. This project provides tools for passive monitoring of ccTalk traffic and active control of devices like coin acceptors, bill validators, hoppers, and other payment peripherals.

## Features

### Bus Monitor
- **Passive Monitoring**: Listen to all traffic on the ccTalk bus without interfering
- **Real-time Display**: View packets as they pass on the bus with timestamps
- **Packet Parsing**: Automatic decoding of ccTalk protocol packets
- **Logging**: Save all traffic to a log file for later analysis
- **Thread-safe**: Monitoring runs in a separate thread for non-blocking operation

### Device Controller
- **Active Communication**: Send commands and receive responses from ccTalk devices
- **Device Discovery**: Scan the bus to find all connected devices
- **High-level Commands**: Simplified API for common operations (poll, reset, status, etc.)
- **Device Information**: Query serial numbers, product codes, and other device details
- **Interactive CLI**: Command-line interface for manual device control

### Protocol Implementation
- **Complete ccTalk Protocol**: Full implementation of packet structure, checksum calculation, and encoding/decoding
- **Standard Commands**: Support for common ccTalk headers (SimplePoll, RequestStatus, Reset, etc.)
- **Extensible**: Easy to add new commands and device-specific operations
- **Validation**: Automatic checksum verification for received packets

## Installation

### Requirements
- Python 3.7 or higher
- pyserial library for serial communication

### Setup

1. Clone the repository:
```bash
git clone https://github.com/Osiakosia/ccTalk_bus_Monitor.git
cd ccTalk_bus_Monitor
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Monitor Mode

Monitor mode allows passive listening to all ccTalk bus traffic. This is useful for debugging, analyzing communication patterns, or reverse-engineering device protocols.

#### Basic monitoring:
```bash
python cctalk_main.py monitor /dev/ttyUSB0
```

#### Monitor with custom baud rate:
```bash
python cctalk_main.py monitor COM3 --baudrate 9600
```

#### Monitor and save to log file:
```bash
python cctalk_main.py monitor /dev/ttyUSB0 --log traffic.log
```

#### Example output:
```
[14:23:45.123] TX | Dst:  2 Src:  1 | Hdr:SIMPLE_POLL                   | Len:  0 | Data:[] | Chk:0xF9
[14:23:45.156] RX | Dst:  1 Src:  2 | Hdr:ACK                           | Len:  0 | Data:[] | Chk:0xFC
[14:23:46.234] TX | Dst:  2 Src:  1 | Hdr:REQUEST_STATUS                | Len:  0 | Data:[] | Chk:0x07
[14:23:46.267] RX | Dst:  1 Src:  2 | Hdr:0x00                          | Len:  2 | Data:[00 00] | Chk:0xFB
```

### Controller Mode

Controller mode provides an interactive command-line interface for actively controlling ccTalk devices.

#### Start controller:
```bash
python cctalk_main.py controller /dev/ttyUSB0
```

#### Available commands:

- **`scan`** - Scan the bus for connected devices
  ```
  ccTalk> scan
  Scanning for devices (address 2-50)...
    Device found at address 2
    Device found at address 40
  Scan complete. Found 2 device(s)
  ```

- **`poll <address>`** - Send a simple poll to a device
  ```
  ccTalk> poll 2
  Poll device 2: ACK
  ```

- **`info <address>`** - Get device information
  ```
  ccTalk> info 2
  Getting info for device 2...
  Device Information:
    serial_number: 123456789
    product_code: COIN_ACCEPTOR_V2
  ```

- **`status <address>`** - Request device status
  ```
  ccTalk> status 2
  Status: 00 00
  ```

- **`reset <address>`** - Reset a device
  ```
  ccTalk> reset 2
  Reset device 2: ACK
  ```

- **`inhibit <address> [mask1] [mask2]`** - Set inhibit status (enable/disable channels)
  ```
  ccTalk> inhibit 2 FF FF
  Set inhibit status: ACK
  ```

- **`help`** or **`?`** - Show available commands

- **`quit`** or **`exit`** - Exit the program

## Architecture

### Module Structure

```
ccTalk_bus_Monitor/
├── cctalk_protocol.py     # Core protocol implementation
├── bus_monitor.py         # Bus monitoring functionality
├── device_controller.py   # Device control functionality
├── cctalk_main.py         # Main CLI interface
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

### Core Components

#### `cctalk_protocol.py`
- **CCTalkPacket**: Dataclass representing a ccTalk packet with encoding/decoding
- **CCTalkProtocol**: Helper class for creating common command packets
- **CCTalkAddress**: Enum of standard device addresses
- **CCTalkHeader**: Enum of common command/response headers

#### `bus_monitor.py`
- **CCTalkBusMonitor**: Monitor class that captures and processes bus traffic
- Threaded operation for non-blocking monitoring
- Callback mechanism for packet processing
- Packet logging and formatting

#### `device_controller.py`
- **CCTalkController**: Controller class for active device communication
- High-level methods for common operations
- Device scanning and information retrieval
- Synchronous send/receive with timeout handling

#### `cctalk_main.py`
- Main CLI interface
- Argument parsing and mode selection
- Interactive command processor
- Integration of monitor and controller components

## ccTalk Protocol

ccTalk is a serial communication protocol commonly used in coin validators, bill acceptors, hoppers, and other payment peripherals in vending machines, gaming machines, and ticketing systems.

### Packet Format

```
[Destination] [Length] [Source] [Header] [Data...] [Checksum]
```

- **Destination**: Target device address (1 byte)
- **Length**: Number of data bytes (1 byte, 0-252)
- **Source**: Source device address (1 byte)
- **Header**: Command or response code (1 byte)
- **Data**: Variable length data (0-252 bytes)
- **Checksum**: 8-bit checksum (1 byte)

### Standard Addresses

- 0: Broadcast
- 1: Host (master/controller)
- 2: Coin acceptor
- 3: Hopper
- 40: Bill validator
- 50: Card reader

### Common Commands

- **254 (0xFE)**: Simple Poll - Check if device is present
- **1 (0x01)**: Reset Device - Reset the device
- **248 (0xF8)**: Request Status - Get device status
- **242 (0xF2)**: Request Serial Number
- **244 (0xF4)**: Request Product Code
- **231 (0xE7)**: Modify Inhibit Status - Enable/disable channels
- **0 (0x00)**: ACK - Acknowledgment response

## Use Cases

### 1. Debugging Communication Issues
Use monitor mode to observe communication between a master device and peripherals to identify protocol errors, timing issues, or incorrect commands.

### 2. Device Testing and Validation
Use controller mode to test devices independently, verify functionality, and ensure proper response to commands.

### 3. Protocol Analysis
Capture and analyze traffic to understand device-specific commands or reverse-engineer proprietary extensions to the ccTalk protocol.

### 4. Integration Development
Use as a reference implementation or starting point for integrating ccTalk support into larger applications.

### 5. Troubleshooting
Identify faulty devices, communication errors, or configuration issues in ccTalk installations.

## Hardware Setup

### Serial Connection

ccTalk uses RS-232 serial communication (9600 baud, 8 data bits, no parity, 1 stop bit by default).

**Connection options:**
- USB to RS-232 adapter (most common for modern computers)
- Built-in RS-232 port (older computers)
- USB to TTL serial adapter (for direct connection to device)

**Wiring:**
- Connect TX, RX, and GND
- For monitoring, you may need a Y-cable or serial tap to observe traffic without interrupting it

### Common Serial Port Names

- **Windows**: COM1, COM2, COM3, etc.
- **Linux**: /dev/ttyUSB0, /dev/ttyS0, etc.
- **macOS**: /dev/cu.usbserial-XXXX, /dev/tty.usbserial-XXXX

## Advanced Usage

### Using as a Python Library

You can import and use the modules in your own Python scripts:

```python
from device_controller import CCTalkController
from cctalk_protocol import CCTalkAddress

# Create controller
controller = CCTalkController('/dev/ttyUSB0', baudrate=9600)
controller.connect()

# Poll a coin acceptor
if controller.poll_device(CCTalkAddress.COIN_ACCEPTOR):
    print("Coin acceptor is responding")
    
    # Get device info
    info = controller.get_device_info(CCTalkAddress.COIN_ACCEPTOR)
    print(f"Serial: {info.get('serial_number')}")
    
    # Enable all coin channels
    controller.set_inhibit_status(CCTalkAddress.COIN_ACCEPTOR, 0xFF, 0xFF)

controller.disconnect()
```

### Custom Packet Processing

```python
from bus_monitor import CCTalkBusMonitor
from cctalk_protocol import CCTalkPacket

def my_packet_handler(packet: CCTalkPacket, direction: str):
    """Custom packet processing"""
    if packet.header == 254:  # Simple poll
        print(f"Poll detected: {direction}")
    # Add your custom logic here

monitor = CCTalkBusMonitor('/dev/ttyUSB0', on_packet_callback=my_packet_handler)
monitor.start()
# Monitor runs in background...
```

## Troubleshooting

### No devices found
- Check serial port name and permissions
- Verify baud rate settings (ccTalk standard is 9600)
- Check physical connections (TX, RX, GND)
- Ensure device is powered
- Try different device address ranges

### Checksum errors
- Check for electrical noise or poor connections
- Verify baud rate matches device configuration
- Check for correct serial port settings (8N1)

### Permission denied (Linux)
Add your user to the dialout group:
```bash
sudo usermod -a -G dialout $USER
# Log out and log back in
```

Or run with sudo (not recommended for security):
```bash
sudo python cctalk_main.py monitor /dev/ttyUSB0
```

## Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for bugs, feature requests, or documentation improvements.

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## References

- [ccTalk Protocol Specification](http://www.cctalk.org/)
- [ccTalk Wikipedia](https://en.wikipedia.org/wiki/CcTalk)

## Acknowledgments

This implementation is based on the ccTalk protocol specification and is designed to work with standard ccTalk-compliant devices.
