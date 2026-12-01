import unittest
from unittest import mock

import requests_mock

import rxv

FAKE_IP = "10.0.0.0"
DESC_XML = "http://%s/YamahaRemoteControl/desc.xml" % FAKE_IP
CTRL_URL = "http://%s/YamahaRemoteControl/ctrl" % FAKE_IP


def sample_content(name):
    with open("tests/samples/%s" % name, encoding="utf-8") as f:
        return f.read()


class TestMenuWithoutReturn(unittest.TestCase):
    """RX-A2010-style NET RADIO menus (wuub/rxv#81)."""

    # The RX-A2010's List_Info reply has no Menu_Status.
    LIST_INFO = (
        '<YAMAHA_AV rsp="GET" RC="0"><NET_RADIO><List_Info>'
        "<Menu_Layer>2</Menu_Layer><Menu_Name>Radiobrowser</Menu_Name>"
        "<Current_List>"
        "<Line_1><Txt>Genres</Txt><Attribute>Container</Attribute></Line_1>"
        "<Line_2><Txt>Countries</Txt><Attribute>Container</Attribute></Line_2>"
        "<Line_3><Txt></Txt><Attribute>Unselectable</Attribute></Line_3>"
        "</Current_List>"
        "<Cursor_Position><Current_Line>1</Current_Line><Max_Line>2</Max_Line>"
        "</Cursor_Position></List_Info></NET_RADIO></YAMAHA_AV>"
    )

    def _receiver(self, m):
        m.get(DESC_XML, text=sample_content("rx-v675-desc.xml"))

        def ctrl(request, context):
            if "<List_Info>" in request.text:
                return self.LIST_INFO
            if "<Input_Sel_Item>" in request.text:
                return sample_content("rx-v675-inputs-resp.xml")
            return (
                '<YAMAHA_AV rsp="GET" RC="0"><Main_Zone><Input><Input_Sel>'
                "NET RADIO</Input_Sel></Input></Main_Zone></YAMAHA_AV>"
            )

        m.post(CTRL_URL, text=ctrl)
        return rxv.RXV(CTRL_URL)

    @requests_mock.mock()
    def test_menu_status_without_menu_status(self, m):
        status = self._receiver(m).menu_status()
        self.assertEqual(
            status,
            rxv.rxv.MenuStatus(
                ready=True,
                layer=2,
                name="Radiobrowser",
                current_line=1,
                max_line=2,
                current_list={"Line_1": "Genres", "Line_2": "Countries"},
            ),
        )

    @requests_mock.mock()
    def test_menu_return_uses_back(self, m):
        rec = self._receiver(m)
        a2010_actions = frozenset({"Up", "Down", "Back", "Sel", "Back to Home"})
        with mock.patch.object(rxv.RXV, "supported_cursor_actions", return_value=a2010_actions):
            rec.menu_return()
        self.assertIn(">Back<", m.last_request.text)

    @requests_mock.mock()
    def test_menu_return_prefers_return(self, m):
        rec = self._receiver(m)
        rec.menu_return()
        self.assertIn(f">{rxv.rxv.CURSOR_RETURN}<", m.last_request.text)


class TestMenuOnHdmi(unittest.TestCase):
    """HDMI inputs have cursor commands (CEC) but no menu list."""

    def _receiver(self, m, input_sel):
        m.get(DESC_XML, text=sample_content("rx-v675-desc.xml"))

        def ctrl(request, context):
            if "<Input_Sel_Item>" in request.text:
                return sample_content("rx-v675-inputs-resp.xml")
            if "<Input_Sel>" in request.text:
                return (
                    '<YAMAHA_AV rsp="GET" RC="0"><Main_Zone><Input><Input_Sel>'
                    f"{input_sel}</Input_Sel></Input></Main_Zone></YAMAHA_AV>"
                )
            if "<List_Info>" in request.text or "<Jump_Line>" in request.text:
                # What the RX-V677 does when asked for a list it doesn't have
                return ""
            return '<YAMAHA_AV rsp="PUT" RC="0"></YAMAHA_AV>'

        m.post(CTRL_URL, text=ctrl)
        return rxv.RXV(CTRL_URL)

    @requests_mock.mock()
    def test_menu_status_unavailable(self, m):
        rec = self._receiver(m, "HDMI1")
        with self.assertRaises(rxv.exceptions.MenuUnavailable):
            rec.menu_status()
        self.assertNotIn("<List_Info>", m.last_request.text)

    @requests_mock.mock()
    def test_menu_jump_line_unavailable(self, m):
        rec = self._receiver(m, "HDMI1")
        with self.assertRaises(rxv.exceptions.MenuUnavailable):
            rec.menu_jump_line(1)
        self.assertNotIn("<Jump_Line>", m.last_request.text)

    @requests_mock.mock()
    def test_cursor_still_works(self, m):
        rec = self._receiver(m, "HDMI1")
        rec.menu_up()
        self.assertIn("<Cursor_Control><Cursor>Up</Cursor></Cursor_Control>", m.last_request.text)
