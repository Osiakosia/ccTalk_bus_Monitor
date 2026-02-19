# ccTalk Bus Analyzer - Troubleshooting Guide

## Problem: No Data Read from the Bus

If you're connecting to the ccTalk bus but not seeing any data, follow these steps:

### 1. Run the Diagnostic Tool

First, run the diagnostic tool to identify the issue:

```bash
python diagnose_bus.py
```

This will test:
- ✓ Serial port connectivity
- ✓ Whether any data exists on the bus
- ✓ Device discovery (polling)
- ✓ Device communication

### 2. Common Issues & Solutions

#### Issue A: Serial Port Connection Fails
**Symptoms:** "Failed to open serial port"

**Solutions:**
1. Check COM port number in `config.py` (use Device Manager to find correct port)
2. Verify USB cable is connected
3. Install/update serial drivers
4. Close other applications using the port

```python
# In config.py, update:
SERIAL_PORT = "COM4"  # Change to correct port
```

#### Issue B: No Devices Found on Bus
**Symptoms:** Diagnostic test 3 fails - "No devices found"

**Solutions:**
1. Verify devices are powered on
2. Check device addresses are set correctly (1-15 recommended)
3. Check bus wiring and cables
4. Verify termination resistors (should be 470Ω between A and B lines)

#### Issue C: Wrong Baudrate
**Symptoms:** Garbled data or no response

**Solutions:**
Most ccTalk devices use 9600 baud (default). Check device specifications:

```python
# In config.py:
BAUDRATE = 9600  # Standard ccTalk
```

### 3. Key Changes Made

The code has been updated to **actively poll devices** instead of just listening passively:

#### ccTalk_monitor.py
- Now sends POLL commands (command 254) to all devices
- Polls every 0.5 seconds by default
- Scans addresses 1-15 automatically
- Shows both sent and received frames in logs

#### ccTalk_frame_descriptor.py
- Better error checking in receive_frame()
- More detailed debug output showing what's sent/received
- Validates serial port before each operation

#### New: diagnose_bus.py
- Tests serial connectivity
- Checks if bus has any activity
- Attempts to discover devices
- Tests communication with individual devices

### 4. Running the Analyzer

#### CLI Mode (Active Polling)
```bash
python main.py --cli --duration=30
```

This will:
1. Connect to COM4 (or configured port)
2. Poll all devices every 0.5 seconds
3. Log all responses for 30 seconds
4. Show statistics and captured frames

#### GUI Mode
```bash
python main.py
```

### 5. Debug Output

When running, you should see output like:

```
Connected to COM4
Starting bus monitoring with active polling...
[DEBUG] Sending frame: DEST=1 HDR=254 LEN=0 DATA=01 00 FE C7
[DEBUG] Received frame: DEST=0 SRC=1 HDR=254 LEN=1 DATA=00
[Polled] DEST=1 | SRC=1 | CMD: POLL | LEN=1 | DATA: 00
```

If you see:
- ✓ "Sending frame" messages = Bus is transmitting commands
- ✓ "Received frame" messages = Devices are responding
- ✗ Only "Sending" but no "Received" = Devices not responding

### 6. Detailed Debugging

To enable more detailed output, modify `ccTalk_monitor.py`:

```python
# Reduce poll interval for more frequent polling
self.poll_interval = 0.1  # Poll every 0.1 seconds instead of 0.5

# Or extend the listening timeout
descriptor = CCTalkBusDescriptor(
    port=SERIAL_PORT,
    baudrate=BAUDRATE,
    timeout=2.0  # Increase timeout
)
```

### 7. Hardware Checklist

Before running the analyzer:

- [ ] USB adapter connected to computer
- [ ] ccTalk cable connected to device
- [ ] Device powered on
- [ ] Correct COM port configured
- [ ] Correct baudrate (usually 9600)
- [ ] Bus termination resistors installed (if multi-device setup)
- [ ] No other applications using the COM port

### 8. Device Configuration

If using multiple devices, ensure:
- Each device has a unique address (1-15)
- No address conflicts
- All devices responding to POLL command
- Check device manual for address configuration

### 9. Getting Logs

Logs are saved to `logs/ccTalk_analysis.log` by default. Check this file for all activity:

```bash
# View logs in real-time (Windows)
type logs\ccTalk_analysis.log
```

### 10. Contact Support

If issues persist:
1. Run `diagnose_bus.py` and save output
2. Check `logs/ccTalk_analysis.log`
3. Verify hardware connections
4. Check device datasheets for command compatibility

