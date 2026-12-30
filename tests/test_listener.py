import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
import keychron_monitor as monitor

class ListenerTest(unittest.TestCase):
    def cycle(self, error=None):
        hid = Mock()
        info = dict(vendor_id=0x3434, product_id=0xd030, usage_page=0xff60,
                    usage=0x61, path=b'link')
        hid.enumerate.side_effect = [error or [info], []]
        device = hid.device.return_value
        device.read.side_effect = [bytes.fromhex('a45636420132d80e01046009') + bytes(20), []]
        states = []
        def tick(_):
            states.append(monitor.OUT.read_text())
            if len(states) == 2:
                raise KeyboardInterrupt
        with tempfile.TemporaryDirectory() as d, patch.object(monitor, 'OUT', Path(d)/'keychron.txt'), \
             patch.object(monitor.time, 'sleep', tick), patch('builtins.print'):
            with self.assertRaises(KeyboardInterrupt):
                monitor.run(hid)
            self.assertIn('connection=Monitor stopped', monitor.OUT.read_text())
        device.write.assert_not_called()
        return states

    def test_disconnect(self):
        live, gone = self.cycle()
        self.assertIn('connection=2.4 GHz\npercent=50\nmillivolts=3800\nstatus=Charging', live)
        self.assertIn('connection=Not connected\npercent=\n', gone)

    def test_enumeration_error(self):
        self.assertIn('connection=HID error', self.cycle(OSError())[0])
