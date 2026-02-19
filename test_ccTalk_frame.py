#!/usr/bin/env python3
"""Tests for ccTalk frame parsing, serialization, and checksum calculation."""

from ccTalk_frame_descriptor import CCTalkFrame


def test_frame_parsing_with_source():
    """Test that from_bytes correctly parses all fields including source."""
    # Create a test frame with known values
    # Format: [Dest, Len, Source, Header, Data..., Checksum]
    # Example: Dest=2, Len=2, Source=1, Header=254, Data=[0x10, 0x20]
    
    # First calculate what checksum should be
    # checksum = (256 - ((2 + 2 + 1 + 254 + 0x10 + 0x20) % 256)) % 256
    # = (256 - (307 % 256)) % 256 = (256 - 51) % 256 = 205
    raw_bytes = bytes([2, 2, 1, 254, 0x10, 0x20, 205])
    
    frame = CCTalkFrame.from_bytes(raw_bytes)
    
    assert frame is not None, "Frame parsing should succeed"
    assert frame.destination == 2, f"Expected destination=2, got {frame.destination}"
    assert frame.length == 2, f"Expected length=2, got {frame.length}"
    assert frame.source == 1, f"Expected source=1, got {frame.source}"
    assert frame.header == 254, f"Expected header=254, got {frame.header}"
    assert frame.data == [0x10, 0x20], f"Expected data=[16, 32], got {frame.data}"
    assert frame.checksum == 205, f"Expected checksum=205, got {frame.checksum}"
    print("✓ test_frame_parsing_with_source passed")


def test_frame_parsing_minimal():
    """Test parsing a minimal frame (no data bytes)."""
    # Format: [Dest, Len, Source, Header, Checksum]
    # Example: Dest=1, Len=0, Source=2, Header=1
    # checksum = (256 - ((1 + 0 + 2 + 1) % 256)) % 256 = (256 - 4) % 256 = 252
    raw_bytes = bytes([1, 0, 2, 1, 252])
    
    frame = CCTalkFrame.from_bytes(raw_bytes)
    
    assert frame is not None, "Minimal frame parsing should succeed"
    assert frame.destination == 1
    assert frame.length == 0
    assert frame.source == 2
    assert frame.header == 1
    assert frame.data == []
    assert frame.checksum == 252
    print("✓ test_frame_parsing_minimal passed")


def test_checksum_calculation_includes_source():
    """Test that checksum calculation includes the source byte."""
    frame = CCTalkFrame(
        destination=2,
        source=1,
        length=2,
        header=254,
        data=[0x10, 0x20],
        checksum=0
    )
    
    calculated_checksum = frame.calculate_checksum()
    # Expected: (256 - ((2 + 2 + 1 + 254 + 16 + 32) % 256)) % 256
    # = (256 - (307 % 256)) % 256 = (256 - 51) % 256 = 205
    # Wait, let me recalculate: 2 + 2 + 1 + 254 + 16 + 32 = 307
    # 307 % 256 = 51
    # (256 - 51) % 256 = 205
    
    assert calculated_checksum == 205, f"Expected checksum=205, got {calculated_checksum}"
    print("✓ test_checksum_calculation_includes_source passed")


def test_to_bytes_includes_source():
    """Test that to_bytes serializes frame with source byte in correct position."""
    frame = CCTalkFrame(
        destination=2,
        source=1,
        length=2,
        header=254,
        data=[0x10, 0x20],
        checksum=0  # Will be recalculated
    )
    
    serialized = frame.to_bytes()
    
    # Expected format: [Dest, Len, Source, Header, Data..., Checksum]
    assert len(serialized) == 7, f"Expected 7 bytes, got {len(serialized)}"
    assert serialized[0] == 2, "Byte 0 should be destination"
    assert serialized[1] == 2, "Byte 1 should be length"
    assert serialized[2] == 1, "Byte 2 should be source"
    assert serialized[3] == 254, "Byte 3 should be header"
    assert serialized[4] == 0x10, "Byte 4 should be first data byte"
    assert serialized[5] == 0x20, "Byte 5 should be second data byte"
    # Checksum should be at byte 6
    expected_checksum = (256 - ((2 + 2 + 1 + 254 + 0x10 + 0x20) % 256)) % 256
    assert serialized[6] == expected_checksum, f"Byte 6 should be checksum={expected_checksum}"
    print("✓ test_to_bytes_includes_source passed")


def test_roundtrip_serialization():
    """Test that a frame can be serialized and then parsed back to the same values."""
    original = CCTalkFrame(
        destination=10,
        source=5,
        length=3,
        header=128,
        data=[1, 2, 3],
        checksum=0
    )
    
    serialized = original.to_bytes()
    parsed = CCTalkFrame.from_bytes(serialized)
    
    assert parsed is not None, "Parsed frame should not be None"
    assert parsed.destination == original.destination
    assert parsed.source == original.source
    assert parsed.length == original.length
    assert parsed.header == original.header
    assert parsed.data == original.data
    # Checksum should match after recalculation
    assert parsed.calculate_checksum() == original.calculate_checksum()
    print("✓ test_roundtrip_serialization passed")


def test_invalid_checksum_rejected():
    """Test that frames with invalid checksums are rejected."""
    # Create a frame with an intentionally wrong checksum
    # Correct checksum would be 252, use 100 instead
    raw_bytes = bytes([1, 0, 2, 1, 100])  # Wrong checksum
    
    frame = CCTalkFrame.from_bytes(raw_bytes)
    
    assert frame is None, "Frame with invalid checksum should be rejected"
    print("✓ test_invalid_checksum_rejected passed")


def test_short_frame_rejected():
    """Test that frames shorter than minimum length are rejected."""
    # Minimum frame is 5 bytes: [Dest, Len, Source, Header, Checksum]
    raw_bytes = bytes([1, 0, 2])  # Only 3 bytes
    
    frame = CCTalkFrame.from_bytes(raw_bytes)
    
    assert frame is None, "Short frame should be rejected"
    print("✓ test_short_frame_rejected passed")


if __name__ == "__main__":
    print("Running ccTalk frame parser tests...\n")
    
    try:
        test_frame_parsing_with_source()
        test_frame_parsing_minimal()
        test_checksum_calculation_includes_source()
        test_to_bytes_includes_source()
        test_roundtrip_serialization()
        test_invalid_checksum_rejected()
        test_short_frame_rejected()
        print("\n✅ All tests passed!")
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        exit(1)
