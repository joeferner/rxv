import unittest
import xml.etree.ElementTree

import requests_mock

import rxv

FAKE_IP = "10.0.0.0"
DESC_XML = "http://%s/YamahaRemoteControl/desc.xml" % FAKE_IP
CTRL_URL = "http://%s/YamahaRemoteControl/ctrl" % FAKE_IP


def sample_content(name):
    with open("tests/samples/%s" % name, encoding="utf-8") as f:
        return f.read()


class TestRXV(unittest.TestCase):
    @requests_mock.mock()
    def test_basic_object(self, m):
        m.get(DESC_XML, text=sample_content("rx-v675-desc.xml"))
        rec = rxv.RXV(CTRL_URL)
        self.assertEqual(rec.unit_desc_url, "http://%s/YamahaRemoteControl/desc.xml" % FAKE_IP)


class TestWithoutSsdp(unittest.TestCase):
    @requests_mock.mock()
    def test_model_name(self, m):
        m.get(DESC_XML, text=sample_content("rx-v675-desc.xml"))
        self.assertEqual(rxv.RXV(CTRL_URL).model_name, "RX-V675")
        self.assertEqual(rxv.RXV(CTRL_URL, "RX-V673").model_name, "RX-V673")

    @requests_mock.mock()
    def test_friendly_name(self, m):
        m.get(DESC_XML, text=sample_content("rx-v675-desc.xml"))
        m.post(
            CTRL_URL,
            text='<YAMAHA_AV rsp="GET" RC="0"><System><Misc>'
            "<Network><Network_Name>Living Room</Network_Name>"
            "</Network></Misc></System></YAMAHA_AV>",
        )
        rec = rxv.RXV(CTRL_URL)
        self.assertEqual(rec.friendly_name, "Living Room")
        self.assertIn("<Network_Name>GetParam</Network_Name>", m.last_request.text)
        self.assertNotIn("Main_Zone", m.last_request.text)
        # cached: no second request
        self.assertEqual(rec.friendly_name, "Living Room")
        self.assertEqual(m.call_count, 2)

    @requests_mock.mock()
    def test_friendly_name_given(self, m):
        m.get(DESC_XML, text=sample_content("rx-v675-desc.xml"))
        rec = rxv.RXV(CTRL_URL, friendly_name="Den")
        self.assertEqual(rec.friendly_name, "Den")
        self.assertEqual(m.call_count, 1)

    @requests_mock.mock()
    def test_friendly_name_blank(self, m):
        m.get(DESC_XML, text=sample_content("rx-v675-desc.xml"))
        m.post(
            CTRL_URL,
            text='<YAMAHA_AV rsp="GET" RC="0"><System><Misc>'
            "<Network><Network_Name></Network_Name>"
            "</Network></Misc></System></YAMAHA_AV>",
        )
        rec = rxv.RXV(CTRL_URL)
        self.assertIsNone(rec.friendly_name)
        self.assertIsNone(rec.friendly_name)
        self.assertEqual(m.call_count, 2)

    @requests_mock.mock()
    def test_friendly_name_error(self, m):
        m.get(DESC_XML, text=sample_content("rx-v675-desc.xml"))
        m.post(CTRL_URL, text='<YAMAHA_AV rsp="GET" RC="2"></YAMAHA_AV>')
        rec = rxv.RXV(CTRL_URL)
        self.assertIsNone(rec.friendly_name)
        self.assertIsNone(rec.friendly_name)
        self.assertEqual(m.call_count, 2)

    @requests_mock.mock()
    def test_not_in_desc(self, m):
        # neither Unit_Name nor Network_Name: nothing to read
        m.get(DESC_XML, text='<Unit_Description Version="1.2"></Unit_Description>')
        rec = rxv.RXV(CTRL_URL)
        self.assertIsNone(rec.model_name)
        self.assertIsNone(rec.friendly_name)
        self.assertEqual(m.call_count, 1)


class TestSystemId(unittest.TestCase):
    def _system_id(self, m, response):
        """Return system_id twice; assert one request was sent."""
        m.get(DESC_XML, text=sample_content("rx-v675-desc.xml"))
        m.post(CTRL_URL, text=response)
        rec = rxv.RXV(CTRL_URL)
        first = rec.system_id
        self.assertEqual(m.call_count, 2)
        self.assertIn("<System><Config>GetParam</Config></System>", m.last_request.text)
        self.assertNotIn("Main_Zone", m.last_request.text)
        # cached: no second request
        self.assertEqual(rec.system_id, first)
        self.assertEqual(m.call_count, 2)
        return first

    @requests_mock.mock()
    def test_system_id(self, m):
        self.assertEqual(
            self._system_id(m, sample_content("htr-4065-system-config-resp.xml")), "0A1B2C3D"
        )

    @requests_mock.mock()
    def test_system_id_padded(self, m):
        self.assertEqual(
            self._system_id(
                m,
                '<YAMAHA_AV rsp="GET" RC="0"><System><Config>'
                "<System_ID> 0A1B2C3D </System_ID>"
                "</Config></System></YAMAHA_AV>",
            ),
            "0A1B2C3D",
        )

    @requests_mock.mock()
    def test_system_id_missing(self, m):
        self.assertIsNone(
            self._system_id(
                m,
                '<YAMAHA_AV rsp="GET" RC="0"><System><Config>'
                "<Model_Name>RX-V675</Model_Name>"
                "</Config></System></YAMAHA_AV>",
            )
        )

    @requests_mock.mock()
    def test_system_id_blank(self, m):
        self.assertIsNone(
            self._system_id(
                m,
                '<YAMAHA_AV rsp="GET" RC="0"><System><Config>'
                "<System_ID>   </System_ID>"
                "</Config></System></YAMAHA_AV>",
            )
        )

    @requests_mock.mock()
    def test_system_id_unsupported(self, m):
        self.assertIsNone(self._system_id(m, '<YAMAHA_AV rsp="GET" RC="2"></YAMAHA_AV>'))

    @requests_mock.mock()
    def test_system_id_empty_response(self, m):
        # some receivers answer unknown requests with an empty body
        self.assertIsNone(self._system_id(m, ""))


class TestFirmwareVersion(unittest.TestCase):
    def _receiver(self, m, response):
        m.get(DESC_XML, text=sample_content("rx-v675-desc.xml"))
        m.post(CTRL_URL, text=response)
        return rxv.RXV(CTRL_URL)

    @requests_mock.mock()
    def test_firmware_version(self, m):
        rec = self._receiver(m, sample_content("htr-4065-system-config-resp.xml"))
        self.assertEqual(rec.firmware_version, "1.23/1.04")
        self.assertIn("<System><Config>GetParam</Config></System>", m.last_request.text)

    @requests_mock.mock()
    def test_one_request_for_system_id_and_firmware_version(self, m):
        rec = self._receiver(m, sample_content("htr-4065-system-config-resp.xml"))
        self.assertEqual(rec.firmware_version, "1.23/1.04")
        self.assertEqual(rec.system_id, "0A1B2C3D")
        self.assertEqual(rec.firmware_version, "1.23/1.04")
        # desc.xml + one System Config request
        self.assertEqual(m.call_count, 2)

    @requests_mock.mock()
    def test_firmware_version_missing(self, m):
        rec = self._receiver(
            m,
            '<YAMAHA_AV rsp="GET" RC="0"><System><Config>'
            "<System_ID>0A1B2C3D</System_ID>"
            "</Config></System></YAMAHA_AV>",
        )
        self.assertIsNone(rec.firmware_version)
        self.assertEqual(rec.system_id, "0A1B2C3D")

    @requests_mock.mock()
    def test_firmware_version_unsupported(self, m):
        rec = self._receiver(m, '<YAMAHA_AV rsp="GET" RC="2"></YAMAHA_AV>')
        self.assertIsNone(rec.firmware_version)
        self.assertIsNone(rec.system_id)
        self.assertEqual(m.call_count, 2)

    @requests_mock.mock()
    def test_firmware_version_empty_response(self, m):
        self.assertIsNone(self._receiver(m, "").firmware_version)


class TestDesc(unittest.TestCase):
    @requests_mock.mock()
    def test_discover_zones(self, m):
        m.get(DESC_XML, text=sample_content("rx-v675-desc.xml"))
        rec = rxv.RXV(CTRL_URL)
        zones = rec.zone_controllers()
        self.assertEqual(len(zones), 2, zones)
        self.assertEqual(zones[0].zone, "Main_Zone")
        self.assertEqual(zones[1].zone, "Zone_2")


class TestMenuCursor(unittest.TestCase):
    def _input_sel(self, input_sel):
        return "".join(
            [
                '<YAMAHA_AV rsp="GET" RC="0"><Main_Zone><Input><Input_Sel>',
                input_sel,
                "</Input_Sel></Input></Main_Zone></YAMAHA_AV>",
            ]
        )

    @requests_mock.mock()
    def test_net_radio(self, m):
        m.get(DESC_XML, text=sample_content("rx-v675-desc.xml"))
        m.post(CTRL_URL, text=sample_content("rx-v675-inputs-resp.xml"))
        rec = rxv.RXV(CTRL_URL)

        rec.input = "NET RADIO"
        m.post(CTRL_URL, text=self._input_sel("NET RADIO"))

        rec.menu_up()
        self.assertIn(f">{rxv.rxv.CURSOR_UP}<", m.last_request.text)
        self.assertIn("<List_Control>", m.last_request.text)

        rec.menu_down()
        self.assertIn(f">{rxv.rxv.CURSOR_DOWN}<", m.last_request.text)
        self.assertIn("<List_Control>", m.last_request.text)

        rec.menu_sel()
        self.assertIn(f">{rxv.rxv.CURSOR_SEL}<", m.last_request.text)
        self.assertIn("<List_Control>", m.last_request.text)

        rec.menu_return()
        self.assertIn(f">{rxv.rxv.CURSOR_RETURN}<", m.last_request.text)
        self.assertIn("<List_Control>", m.last_request.text)

        rec.menu_return_to_home()
        self.assertIn(f">{rxv.rxv.CURSOR_RETURN_TO_HOME}<", m.last_request.text)
        self.assertIn("<List_Control>", m.last_request.text)

        with self.assertRaises(rxv.exceptions.MenuActionUnavailable):
            rec.menu_left()
        with self.assertRaises(rxv.exceptions.MenuActionUnavailable):
            rec.menu_right()
        with self.assertRaises(rxv.exceptions.MenuActionUnavailable):
            rec.menu_on_screen()
        with self.assertRaises(rxv.exceptions.MenuActionUnavailable):
            rec.menu_top_menu()
        with self.assertRaises(rxv.exceptions.MenuActionUnavailable):
            rec.menu_menu()
        with self.assertRaises(rxv.exceptions.MenuActionUnavailable):
            rec.menu_option()
        with self.assertRaises(rxv.exceptions.MenuActionUnavailable):
            rec.menu_display()

    @requests_mock.mock()
    def test_tuner(self, m):
        m.get(DESC_XML, text=sample_content("rx-v675-desc.xml"))
        m.post(CTRL_URL, text=sample_content("rx-v675-inputs-resp.xml"))
        rec = rxv.RXV(CTRL_URL)

        rec.input = "TUNER"
        m.post(CTRL_URL, text=self._input_sel("TUNER"))
        with self.assertRaises(rxv.exceptions.MenuUnavailable):
            rec.menu_up()

    @requests_mock.mock()
    def test_hdmi(self, m):
        m.get(DESC_XML, text=sample_content("rx-v675-desc.xml"))
        m.post(CTRL_URL, text=sample_content("rx-v675-inputs-resp.xml"))
        rec = rxv.RXV(CTRL_URL)

        rec.input = "HDMI1"
        m.post(CTRL_URL, text=self._input_sel("HDMI1"))

        rec.menu_up()
        self.assertIn(f">{rxv.rxv.CURSOR_UP}<", m.last_request.text)
        self.assertIn("<Cursor_Control>", m.last_request.text)

        rec.menu_down()
        self.assertIn(f">{rxv.rxv.CURSOR_DOWN}<", m.last_request.text)
        self.assertIn("<Cursor_Control>", m.last_request.text)

        rec.menu_left()
        self.assertIn(f">{rxv.rxv.CURSOR_LEFT}<", m.last_request.text)
        self.assertIn("<Cursor_Control>", m.last_request.text)

        rec.menu_right()
        self.assertIn(f">{rxv.rxv.CURSOR_RIGHT}<", m.last_request.text)
        self.assertIn("<Cursor_Control>", m.last_request.text)

        rec.menu_sel()
        self.assertIn(f">{rxv.rxv.CURSOR_SEL}<", m.last_request.text)
        self.assertIn("<Cursor_Control>", m.last_request.text)

        rec.menu_return()
        self.assertIn(f">{rxv.rxv.CURSOR_RETURN}<", m.last_request.text)
        self.assertIn("<Cursor_Control>", m.last_request.text)

        rec.menu_return_to_home()
        self.assertIn(f">{rxv.rxv.CURSOR_RETURN_TO_HOME}<", m.last_request.text)
        self.assertIn("<Cursor_Control>", m.last_request.text)

        rec.menu_on_screen()
        self.assertIn(f">{rxv.rxv.CURSOR_ON_SCREEN}<", m.last_request.text)
        self.assertIn("<Cursor_Control>", m.last_request.text)

        rec.menu_top_menu()
        self.assertIn(f">{rxv.rxv.CURSOR_TOP_MENU}<", m.last_request.text)
        self.assertIn("<Cursor_Control>", m.last_request.text)

        rec.menu_menu()
        self.assertIn(f">{rxv.rxv.CURSOR_MENU}<", m.last_request.text)
        self.assertIn("<Cursor_Control>", m.last_request.text)

        rec.menu_option()
        self.assertIn(f">{rxv.rxv.CURSOR_OPTION}<", m.last_request.text)
        self.assertIn("<Cursor_Control>", m.last_request.text)

        rec.menu_display()
        self.assertIn(f">{rxv.rxv.CURSOR_DISPLAY}<", m.last_request.text)
        self.assertIn("<Cursor_Control>", m.last_request.text)


class TestEmptyResponse(unittest.TestCase):
    """wuub/rxv#25: e.g. mute on an RX-V2060's Zone_4, which has no volume."""

    def _receiver(self, m, response):
        m.get(DESC_XML, text=sample_content("rx-v675-desc.xml"))
        m.post(CTRL_URL, text=response)
        return rxv.RXV(CTRL_URL)

    @requests_mock.mock()
    def test_empty_response(self, m):
        rec = self._receiver(m, "")
        with self.assertLogs("rxv", level="ERROR") as logs:
            with self.assertRaises(rxv.exceptions.EmptyResponseException):
                rec.mute  # noqa: B018
        self.assertEqual(len(logs.records), 1)
        self.assertIn("empty response", logs.output[0])

    @requests_mock.mock()
    def test_whitespace_response(self, m):
        with self.assertRaises(rxv.exceptions.EmptyResponseException):
            self._receiver(m, "\r\n").mute  # noqa: B018

    @requests_mock.mock()
    def test_still_caught_as_before(self, m):
        """Callers catching ParseError (what was raised before) still work,
        and so do callers catching ResponseException."""
        rec = self._receiver(m, "")
        with self.assertRaises(xml.etree.ElementTree.ParseError):
            rec.mute  # noqa: B018
        with self.assertRaises(rxv.exceptions.ResponseException):
            rec.mute  # noqa: B018

    @requests_mock.mock()
    def test_invalid_xml_unchanged(self, m):
        rec = self._receiver(m, "<YAMAHA_AV")
        with self.assertRaises(xml.etree.ElementTree.ParseError) as cm:
            rec.mute  # noqa: B018
        self.assertNotIsInstance(cm.exception, rxv.exceptions.ResponseException)
