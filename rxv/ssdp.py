#!/usr/bin/env python

import re
import socket
import xml
from collections import namedtuple

import requests
from defusedxml import ElementTree as cElementTree

try:
    from urllib.parse import urljoin
except ImportError:
    from urlparse import urljoin


SSDP_ADDR = "239.255.255.250"
SSDP_PORT = 1900
SSDP_MSEARCH_QUERY = (
    "M-SEARCH * HTTP/1.1\r\n"
    "MX: 1\r\n"
    "HOST: 239.255.255.250:1900\r\n"
    'MAN: "ssdp:discover"\r\n'
    "ST: upnp:rootdevice\r\n\r\n"
)

URL_BASE_QUERY = "*/{urn:schemas-yamaha-com:device-1-0}X_URLBase"
CONTROL_URL_QUERY = "***/{urn:schemas-yamaha-com:device-1-0}X_controlURL"
UNITDESC_URL_QUERY = "***/{urn:schemas-yamaha-com:device-1-0}X_unitDescURL"
MODEL_NAME_QUERY = (
    "{urn:schemas-upnp-org:device-1-0}device/{urn:schemas-upnp-org:device-1-0}modelName"
)
FRIENDLY_NAME_QUERY = (
    "{urn:schemas-upnp-org:device-1-0}device/{urn:schemas-upnp-org:device-1-0}friendlyName"
)
SERIAL_NUMBER_QUERY = (
    "{urn:schemas-upnp-org:device-1-0}device/{urn:schemas-upnp-org:device-1-0}serialNumber"
)

# Seconds to wait for each device's description XML.
DESC_TIMEOUT = 5

RxvDetails = namedtuple(
    "RxvDetails", "ctrl_url unit_desc_url, model_name friendly_name serial_number"
)


def discover(timeout=1.5):
    """Crude SSDP discovery. Returns a list of RxvDetails objects
    with data about Yamaha Receivers in local network"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
    sock.sendto(SSDP_MSEARCH_QUERY.encode("utf-8"), (SSDP_ADDR, SSDP_PORT))
    sock.settimeout(timeout)

    responses = []
    try:
        while True:
            responses.append(sock.recv(10240))
    except TimeoutError:
        pass

    results = []
    for res in responses:
        m = re.search(r"LOCATION:(.+)", res.decode("utf-8", errors="replace"), re.IGNORECASE)
        if not m:
            continue
        url = m.group(1).strip()
        res = rxv_details(url)
        if res:
            results.append(res)

    return results


def rxv_details(location, timeout=DESC_TIMEOUT):
    """Looks under given UPNP url, and checks if Yamaha amplituner lives there
    returns RxvDetails if yes, None otherwise.

    Any device on the network can answer the SSDP search, so a location
    that can't be fetched or parsed (bad URL, connection refused, timeout,
    not XML) means "not a receiver", not an error."""
    try:
        res = cElementTree.XML(requests.get(location, timeout=timeout).content)
    except (requests.exceptions.RequestException, xml.etree.ElementTree.ParseError):
        return None
    url_base = res.findtext(URL_BASE_QUERY)
    ctrl_url_local = res.findtext(CONTROL_URL_QUERY)
    unit_desc_url_local = res.findtext(UNITDESC_URL_QUERY)
    # Some Yamaha devices (e.g. the CRX-N560, wuub/rxv#40) have an
    # X_URLBase but not this control API; they aren't receivers rxv can use.
    if not (url_base and ctrl_url_local and unit_desc_url_local):
        return None
    ctrl_url = urljoin(url_base, ctrl_url_local)
    unit_desc_url = urljoin(url_base, unit_desc_url_local)
    # Optional: None if the device doesn't report them.
    model_name = res.findtext(MODEL_NAME_QUERY)
    friendly_name = res.findtext(FRIENDLY_NAME_QUERY)
    serial_number = res.findtext(SERIAL_NUMBER_QUERY)

    return RxvDetails(ctrl_url, unit_desc_url, model_name, friendly_name, serial_number)


if __name__ == "__main__":
    print(discover())
