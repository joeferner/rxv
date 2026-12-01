import unittest

import requests_mock

import rxv

FAKE_IP = "10.0.0.0"
DESC_XML = "http://%s/YamahaRemoteControl/desc.xml" % FAKE_IP
CTRL_URL = "http://%s/YamahaRemoteControl/ctrl" % FAKE_IP


def sample_content(name):
    with open("tests/samples/%s" % name, encoding="utf-8") as f:
        return f.read()


class TestOutputs(unittest.TestCase):
    @staticmethod
    def _hdmi_out(request, context):
        """OUT_1 is On; OUT_2 is refused with RC=2, as on the RX-V679."""
        if "<OUT_1>" in request.text:
            return (
                '<YAMAHA_AV rsp="GET" RC="0"><System><Sound_Video><HDMI><Output>'
                "<OUT_1>On</OUT_1></Output></HDMI></Sound_Video></System></YAMAHA_AV>"
            )
        return (
            '<YAMAHA_AV rsp="GET" RC="2"><System><Sound_Video><HDMI><Output>'
            "<OUT_2></OUT_2></Output></HDMI></Sound_Video></System></YAMAHA_AV>"
        )

    @requests_mock.mock()
    def test_skips_outputs_the_receiver_refuses(self, m):
        """wuub/rxv#45"""
        m.get(DESC_XML, text=sample_content("rx-v775-desc.xml"))
        m.post(CTRL_URL, text=self._hdmi_out)
        self.assertEqual(rxv.RXV(CTRL_URL).outputs, {"hdmi1": "on"})
