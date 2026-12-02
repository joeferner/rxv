#!/usr/bin/env python

import xml.etree.ElementTree


class RXVException(Exception):
    pass


class ResponseException(RXVException):
    """Exception raised when yamaha receiver responded with an error code"""

    pass


ReponseException = ResponseException


class EmptyResponseException(ResponseException, xml.etree.ElementTree.ParseError):
    """The receiver answered with an empty body.

    Some receivers do this for requests they don't support, e.g. mute on
    a zone without volume (wuub/rxv#25). It's also a ParseError, which is
    what rxv raised for it before, so code catching that still works.
    """

    pass


class MenuUnavailable(RXVException):
    """Menu control unavailable for current input"""

    pass


class MenuActionUnavailable(RXVException):
    """Menu control action unavailable for current input"""

    def __init__(self, input, action):
        super().__init__(f"{input} does not support menu cursor {action}")


class PlaybackUnavailable(RXVException):
    """Raised when playback function called on unsupported source."""

    def __init__(self, source, action):
        super().__init__(f"{source} does not support {action}")


class CommandUnavailable(RXVException):
    """Raised when command is called on unsupported device."""

    def __init__(self, zone, command):
        super().__init__(f"{zone} does not support {command}")


class UnknownPort(RXVException):
    """Raised when an unknown port is found."""

    def __init__(self, port):
        super().__init__(f"port {port} is not supported")
