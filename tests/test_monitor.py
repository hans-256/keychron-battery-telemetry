import unittest
from keychron_monitor import decode, is_receiver, current_state

def packet(pct=50, mv=3800, state=0):
    return b"\xa4V6B\x01" + bytes([pct]) + mv.to_bytes(2, "little") + bytes([state,4,0x60,0x09]) + bytes(20)

class MonitorTest(unittest.TestCase):
    def test_decode(self):
        self.assertEqual(decode(packet()), (50, 3800, "On battery"))
        self.assertEqual(decode(b"\0"+packet(state=1)), (50, 3800, "Charging"))
        self.assertEqual(decode(packet(100, 4100, 2)), (100, 4100, "Plugged in / Not charging"))
    def test_invalid(self):
        for p in (packet(101), packet(mv=1), packet(state=3), packet()[:-1], bytes(32),
                  packet()[:10]+b"\x61"+packet()[11:]):
            self.assertIsNone(decode(p))
    def test_filter(self):
        i=dict(vendor_id=0x3434,product_id=0xd030,usage_page=0xff60,usage=0x61)
        self.assertTrue(is_receiver(i))
        self.assertFalse(is_receiver(dict(i,usage_page=1,usage=6)))
        self.assertFalse(is_receiver(dict(i,product_id=0x0960)))
    def test_timeout(self):
        s=[(100,(50,3800,"On battery"))]
        self.assertEqual(current_state(s, False, True, 175)[1], "50")
        self.assertEqual(current_state(s, False, True, 176)[1], "")
        self.assertEqual(current_state([], True, True, 176)[0], "USB cable detected")
        self.assertEqual(current_state([], False, False, 176)[0], "Not connected")

if __name__ == "__main__":
    unittest.main()
