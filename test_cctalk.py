#!/usr/bin/env python3
"""
Unit tests for ccTalk protocol implementation

Run with: python test_cctalk.py
"""

import unittest
from cctalk_protocol import (
    CCTalkPacket, CCTalkProtocol, CCTalkAddress, CCTalkHeader
)


class TestCCTalkPacket(unittest.TestCase):
    """Test CCTalkPacket class"""
    
    def test_packet_creation(self):
        """Test creating a packet"""
        packet = CCTalkPacket(
            destination=1,
            source=2,
            header=254,
            data=[]
        )
        self.assertEqual(packet.destination, 1)
        self.assertEqual(packet.source, 2)
        self.assertEqual(packet.header, 254)
        self.assertEqual(packet.length, 0)
    
    def test_checksum_calculation(self):
        """Test checksum calculation"""
        # Simple poll packet: Dest=2, Len=0, Src=1, Header=254
        # Checksum = 256 - (2 + 0 + 1 + 254) mod 256 = 256 - 257 mod 256 = 256 - 1 = 255 (0xFF)
        packet = CCTalkPacket(
            destination=2,
            source=1,
            header=254,
            data=[]
        )
        self.assertEqual(packet.calculate_checksum(), 0xFF)
    
    def test_packet_to_bytes(self):
        """Test converting packet to bytes"""
        packet = CCTalkPacket(
            destination=2,
            source=1,
            header=254,
            data=[]
        )
        packet_bytes = packet.to_bytes()
        self.assertEqual(packet_bytes, bytes([0x02, 0x00, 0x01, 0xFE, 0xFF]))
    
    def test_packet_from_bytes_valid(self):
        """Test parsing a valid packet from bytes"""
        # ACK packet: Dest=1, Len=0, Src=2, Header=0, Checksum=0xFD
        packet_bytes = bytes([0x01, 0x00, 0x02, 0x00, 0xFD])
        packet = CCTalkPacket.from_bytes(packet_bytes)
        
        self.assertIsNotNone(packet)
        self.assertEqual(packet.destination, 1)
        self.assertEqual(packet.source, 2)
        self.assertEqual(packet.header, 0)
        self.assertEqual(packet.length, 0)
    
    def test_packet_from_bytes_with_data(self):
        """Test parsing a packet with data"""
        # Create a packet with data
        original = CCTalkPacket(
            destination=1,
            source=2,
            header=242,
            data=[0x31, 0x32, 0x33]  # ASCII "123"
        )
        packet_bytes = original.to_bytes()
        
        # Parse it back
        parsed = CCTalkPacket.from_bytes(packet_bytes)
        
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed.destination, original.destination)
        self.assertEqual(parsed.source, original.source)
        self.assertEqual(parsed.header, original.header)
        self.assertEqual(parsed.data, original.data)
    
    def test_packet_from_bytes_invalid_checksum(self):
        """Test parsing a packet with invalid checksum"""
        # ACK packet with wrong checksum
        packet_bytes = bytes([0x01, 0x00, 0x02, 0x00, 0xFF])  # Should be 0xFD
        packet = CCTalkPacket.from_bytes(packet_bytes)
        
        self.assertIsNone(packet)
    
    def test_packet_from_bytes_too_short(self):
        """Test parsing packet that's too short"""
        packet_bytes = bytes([0x01, 0x00])
        packet = CCTalkPacket.from_bytes(packet_bytes)
        
        self.assertIsNone(packet)
    
    def test_packet_roundtrip(self):
        """Test packet encoding and decoding roundtrip"""
        original = CCTalkPacket(
            destination=40,
            source=1,
            header=248,
            data=[0x01, 0x02, 0x03, 0x04]
        )
        
        # Encode and decode
        packet_bytes = original.to_bytes()
        decoded = CCTalkPacket.from_bytes(packet_bytes)
        
        self.assertIsNotNone(decoded)
        self.assertEqual(decoded.destination, original.destination)
        self.assertEqual(decoded.source, original.source)
        self.assertEqual(decoded.header, original.header)
        self.assertEqual(decoded.data, original.data)


class TestCCTalkProtocol(unittest.TestCase):
    """Test CCTalkProtocol helper class"""
    
    def test_create_simple_poll(self):
        """Test creating a simple poll packet"""
        packet = CCTalkProtocol.create_simple_poll(
            destination=2,
            source=1
        )
        
        self.assertEqual(packet.destination, 2)
        self.assertEqual(packet.source, 1)
        self.assertEqual(packet.header, CCTalkHeader.SIMPLE_POLL)
        self.assertEqual(packet.length, 0)
    
    def test_create_reset_device(self):
        """Test creating a reset device packet"""
        packet = CCTalkProtocol.create_reset_device(destination=2)
        
        self.assertEqual(packet.destination, 2)
        self.assertEqual(packet.header, CCTalkHeader.RESET_DEVICE)
        self.assertEqual(packet.length, 0)
    
    def test_create_request_status(self):
        """Test creating a request status packet"""
        packet = CCTalkProtocol.create_request_status(destination=2)
        
        self.assertEqual(packet.destination, 2)
        self.assertEqual(packet.header, CCTalkHeader.REQUEST_STATUS)
        self.assertEqual(packet.length, 0)
    
    def test_create_modify_inhibit_status(self):
        """Test creating a modify inhibit status packet"""
        packet = CCTalkProtocol.create_modify_inhibit_status(
            destination=2,
            mask1=0xFF,
            mask2=0xFF
        )
        
        self.assertEqual(packet.destination, 2)
        self.assertEqual(packet.header, CCTalkHeader.MODIFY_INHIBIT_STATUS)
        self.assertEqual(packet.data, [0xFF, 0xFF])
    
    def test_is_ack(self):
        """Test ACK detection"""
        ack_packet = CCTalkPacket(
            destination=1,
            source=2,
            header=CCTalkHeader.ACK,
            data=[]
        )
        
        non_ack_packet = CCTalkPacket(
            destination=1,
            source=2,
            header=CCTalkHeader.SIMPLE_POLL,
            data=[]
        )
        
        self.assertTrue(CCTalkProtocol.is_ack(ack_packet))
        self.assertFalse(CCTalkProtocol.is_ack(non_ack_packet))
    
    def test_is_nak(self):
        """Test NAK detection"""
        nak_packet = CCTalkPacket(
            destination=1,
            source=2,
            header=CCTalkHeader.NAK,
            data=[]
        )
        
        non_nak_packet = CCTalkPacket(
            destination=1,
            source=2,
            header=CCTalkHeader.ACK,
            data=[]
        )
        
        self.assertTrue(CCTalkProtocol.is_nak(nak_packet))
        self.assertFalse(CCTalkProtocol.is_nak(non_nak_packet))
    
    def test_parse_ascii_response(self):
        """Test parsing ASCII data from response"""
        packet = CCTalkPacket(
            destination=1,
            source=2,
            header=242,
            data=[0x41, 0x42, 0x43, 0x31, 0x32, 0x33]  # "ABC123"
        )
        
        ascii_str = CCTalkProtocol.parse_ascii_response(packet)
        self.assertEqual(ascii_str, "ABC123")
    
    def test_parse_ascii_response_empty(self):
        """Test parsing ASCII from packet with no data"""
        packet = CCTalkPacket(
            destination=1,
            source=2,
            header=0,
            data=[]
        )
        
        ascii_str = CCTalkProtocol.parse_ascii_response(packet)
        self.assertEqual(ascii_str, "")


class TestCCTalkAddresses(unittest.TestCase):
    """Test ccTalk address constants"""
    
    def test_standard_addresses(self):
        """Test standard device addresses"""
        self.assertEqual(CCTalkAddress.BROADCAST, 0)
        self.assertEqual(CCTalkAddress.HOST, 1)
        self.assertEqual(CCTalkAddress.COIN_ACCEPTOR, 2)
        self.assertEqual(CCTalkAddress.BILL_VALIDATOR, 40)
        self.assertEqual(CCTalkAddress.HOPPER, 3)


class TestCCTalkHeaders(unittest.TestCase):
    """Test ccTalk header constants"""
    
    def test_common_headers(self):
        """Test common command headers"""
        self.assertEqual(CCTalkHeader.SIMPLE_POLL, 254)
        self.assertEqual(CCTalkHeader.RESET_DEVICE, 1)
        self.assertEqual(CCTalkHeader.REQUEST_STATUS, 248)
        self.assertEqual(CCTalkHeader.ACK, 0)
        self.assertEqual(CCTalkHeader.NAK, 5)


def run_tests():
    """Run all tests"""
    print("Running ccTalk Protocol Tests")
    print("=" * 70)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestCCTalkPacket))
    suite.addTests(loader.loadTestsFromTestCase(TestCCTalkProtocol))
    suite.addTests(loader.loadTestsFromTestCase(TestCCTalkAddresses))
    suite.addTests(loader.loadTestsFromTestCase(TestCCTalkHeaders))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "=" * 70)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success: {result.wasSuccessful()}")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    exit(0 if success else 1)
