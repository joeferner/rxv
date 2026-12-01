import glob
import os
import unittest
from unittest import mock

import requests
import requests_mock

import rxv
from rxv import ssdp


def sample_content(name):
    with open("tests/samples/%s" % name, encoding="utf-8") as f:
        return f.read()


def details(host):
    return ssdp.RxvDetails(
        ctrl_url="http://%s:80/YamahaRemoteControl/ctrl" % host,
        unit_desc_url="http://%s:80/YamahaRemoteControl/desc.xml" % host,
        model_name=None,
        friendly_name=None,
        serial_number=host,
    )


RECEIVER = details("10.0.0.1")
BD_PLAYER = details("10.0.0.2")
EMPTY_DESC = details("10.0.0.3")
REFUSED = details("10.0.0.4")
NOT_XML = details("10.0.0.5")


class TestIsReceiver(unittest.TestCase):
    @requests_mock.mock()
    def test_receiver_samples(self, m):
        """Every receiver desc.xml we have lists Main_Zone input selection."""
        samples = [
            os.path.basename(f)
            for f in glob.glob("tests/samples/*-desc.xml")
            if not os.path.basename(f).startswith(("bd-", "rx-v677-ssdp-"))
        ]
        self.assertGreater(len(samples), 5)
        for sample in samples:
            with self.subTest(sample=sample):
                m.get(RECEIVER.unit_desc_url, text=sample_content(sample))
                self.assertTrue(rxv.RXV(RECEIVER.ctrl_url).is_receiver())

    @requests_mock.mock()
    def test_bd_player(self, m):
        m.get(BD_PLAYER.unit_desc_url, text=sample_content("bd-player-desc-synthetic.xml"))
        self.assertFalse(rxv.RXV(BD_PLAYER.ctrl_url).is_receiver())

    @requests_mock.mock()
    def test_empty_desc(self, m):
        m.get(EMPTY_DESC.unit_desc_url, text="")
        self.assertFalse(rxv.RXV(EMPTY_DESC.ctrl_url).is_receiver())


class TestFind(unittest.TestCase):
    @requests_mock.mock()
    def test_only_receivers(self, m):
        """wuub/rxv#20: Blu-ray players and devices whose desc.xml can't be
        read are left out, instead of returned or aborting find()."""
        m.get(RECEIVER.unit_desc_url, text=sample_content("rx-v675-desc.xml"))
        m.get(BD_PLAYER.unit_desc_url, text=sample_content("bd-player-desc-synthetic.xml"))
        m.get(EMPTY_DESC.unit_desc_url, text="")
        m.get(REFUSED.unit_desc_url, exc=requests.exceptions.ConnectionError)
        m.get(NOT_XML.unit_desc_url, text="<html>", status_code=404)
        found = [BD_PLAYER, EMPTY_DESC, REFUSED, NOT_XML, RECEIVER]
        with mock.patch.object(ssdp, "discover", return_value=found):
            receivers = rxv.find()
        self.assertEqual([r.serial_number for r in receivers], [RECEIVER.serial_number])
        self.assertEqual(receivers[0].model_name, "RX-V675")
