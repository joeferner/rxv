#!/usr/bin/env python

import logging
import xml.etree.ElementTree

import requests

from . import ssdp
from .rxv import RXV

__all__ = ["RXV"]

# disable default logging of warnings to stderr. If a consuming
# application sets up logging, it will work as expected.
logging.getLogger("rxv").addHandler(logging.NullHandler())


logger = logging.getLogger(__name__)


def find(timeout=1.5):
    """Find all Yamaha receivers on local network using SSDP search.

    Yamaha devices that aren't receivers (e.g. Blu-ray players), or
    whose desc.xml can't be read, are left out.
    """
    receivers = []
    for details in ssdp.discover(timeout=timeout):
        try:
            rec = RXV(**details._asdict())
        except (requests.exceptions.RequestException, xml.etree.ElementTree.ParseError):
            # RXV already logged why
            continue
        if rec.is_receiver():
            receivers.append(rec)
        else:
            logger.debug("Skipping %s at %s: not a receiver", rec.model_name, rec.ctrl_url)
    return receivers
