import re
import unittest
from unittest import mock

import requests
import requests_mock

from rxv import ssdp

YAMAHA_LOCATION = "http://10.0.0.0:8080/MediaRenderer/desc.xml"


def sample_content(name):
    with open("tests/samples/%s" % name, encoding="utf-8") as f:
        return f.read()


def ssdp_response(location):
    return (
        "HTTP/1.1 200 OK\r\n"
        "CACHE-CONTROL: max-age=1800\r\n"
        "LOCATION: %s\r\n"
        "ST: upnp:rootdevice\r\n\r\n" % location
    ).encode("utf-8")


def fake_socket(responses):
    """A socket whose recv() returns the given SSDP responses, then times out."""
    sock = mock.Mock()
    sock.recv.side_effect = [*responses, TimeoutError()]
    return mock.patch("socket.socket", return_value=sock)


class TestDiscover(unittest.TestCase):
    @requests_mock.mock()
    def test_finds_receiver(self, m):
        m.get(YAMAHA_LOCATION, text=sample_content("rx-v677-ssdp-desc.xml"))
        with fake_socket([ssdp_response(YAMAHA_LOCATION)]):
            results = ssdp.discover()
        self.assertEqual(
            results,
            [
                ssdp.RxvDetails(
                    ctrl_url="http://10.0.0.0:80/YamahaRemoteControl/ctrl",
                    unit_desc_url="http://10.0.0.0:80/YamahaRemoteControl/desc.xml",
                    model_name="RX-V677",
                    friendly_name="RX-V677",
                    serial_number="0123ABCD",
                )
            ],
        )

    @requests_mock.mock()
    def test_skips_devices_that_fail(self, m):
        """Other devices answering the search must not abort discovery
        (wuub/rxv#93)."""
        refused = "http://10.0.0.1:8060/"
        timed_out = "http://10.0.0.2:1400/xml/device_description.xml"
        not_xml = "http://10.0.0.3:80/desc"
        not_yamaha = "http://10.0.0.4:80/desc.xml"
        # wuub/rxv#93: a Synology router sends a LOCATION with no host
        no_host = "http://:8000/ssdp/desc-DSM-bwlan0.xml"
        m.get(refused, exc=requests.exceptions.ConnectionError)
        m.get(timed_out, exc=requests.exceptions.ReadTimeout)
        m.get(not_xml, text="<html>")
        m.get(not_yamaha, text='<root xmlns="urn:schemas-upnp-org:device-1-0"/>')
        m.get(YAMAHA_LOCATION, text=sample_content("rx-v677-ssdp-desc.xml"))
        locations = [refused, timed_out, not_xml, not_yamaha, no_host, YAMAHA_LOCATION]
        with fake_socket([ssdp_response(loc) for loc in locations]):
            results = ssdp.discover()
        self.assertEqual([r.serial_number for r in results], ["0123ABCD"])

    @requests_mock.mock()
    def test_skips_yamaha_devices_without_control_url(self, m):
        """A Yamaha device with X_URLBase but no control URL, like the
        CRX-N560, isn't a receiver (wuub/rxv#40)."""
        n560 = "http://10.0.0.5:80/desc.xml"
        desc = sample_content("rx-v677-ssdp-desc.xml")
        m.get(n560, text=re.sub(r"<yamaha:X_serviceList>.*</yamaha:X_serviceList>", "", desc))
        m.get(YAMAHA_LOCATION, text=desc)
        with fake_socket([ssdp_response(n560), ssdp_response(YAMAHA_LOCATION)]):
            results = ssdp.discover()
        self.assertEqual([r.serial_number for r in results], ["0123ABCD"])

    @requests_mock.mock()
    def test_missing_serial_number(self, m):
        desc = sample_content("rx-v677-ssdp-desc.xml")
        m.get(YAMAHA_LOCATION, text=re.sub(r"<serialNumber>.*</serialNumber>", "", desc))
        details = ssdp.rxv_details(YAMAHA_LOCATION)
        self.assertEqual(details.ctrl_url, "http://10.0.0.0:80/YamahaRemoteControl/ctrl")
        self.assertIsNone(details.serial_number)

    def test_no_responses(self):
        with fake_socket([]):
            self.assertEqual(ssdp.discover(), [])


class TestRxvDetails(unittest.TestCase):
    @requests_mock.mock()
    def test_uses_timeout(self, m):
        m.get(YAMAHA_LOCATION, text=sample_content("rx-v677-ssdp-desc.xml"))
        ssdp.rxv_details(YAMAHA_LOCATION)
        self.assertEqual(m.last_request.timeout, ssdp.DESC_TIMEOUT)
