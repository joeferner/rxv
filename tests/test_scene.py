import subprocess
import sys
import unittest

SCENE_SETTER_UNDER_O = """
import requests_mock
import rxv

desc_xml = "http://10.0.0.0/YamahaRemoteControl/desc.xml"
ctrl_url = "http://10.0.0.0/YamahaRemoteControl/ctrl"
with open("tests/samples/rx-v675-desc.xml", encoding="utf-8") as f:
    desc = f.read()
config = (
    '<YAMAHA_AV rsp="GET" RC="0"><Main_Zone><Config><Name><Scene>'
    "<Scene_1>BD/DVD</Scene_1><Scene_2>TV</Scene_2>"
    "</Scene></Name></Config></Main_Zone></YAMAHA_AV>"
)
with requests_mock.Mocker() as m:
    m.get(desc_xml, text=desc)
    m.post(ctrl_url, text=config)
    rxv.RXV(ctrl_url).scene = "TV"
    assert "<Scene_Sel>Scene 2</Scene_Sel>" in m.last_request.text, m.last_request.text
"""


class TestScene(unittest.TestCase):
    def test_setter_without_asserts(self):
        """The scene setter must not depend on its assert running
        (wuub/rxv#90)."""
        subprocess.run([sys.executable, "-O", "-c", SCENE_SETTER_UNDER_O], check=True)
