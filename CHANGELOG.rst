Changelog
=========

Fixes for issues and pull requests in the original repository are linked as
``wuub/rxv#N``; bare ``#N`` numbers are pull requests in this fork.


0.8.0 (2026-12-08)
------------------

First release of the fork, published as ``yamaha-rxv``. The package is still
``rxv``.

Added
~~~~~

* ``RXV`` objects created from a control URL alone read the model, friendly
  name and ``system_id`` from the receiver (wuub/rxv#96, by @cmuellner; #3).
* ``firmware_version``, read from the receiver's System Config (#16).
* ``RXV.is_receiver()`` (#17).
* ``EmptyResponseException``, raised when the receiver answers with an empty
  body. It's a ``ResponseException`` and a ``ParseError``, so code that
  caught either still works (wuub/rxv#25; #18).

Fixed
~~~~~

* ``find()`` returns only receivers. Blu-ray players and other Yamaha
  devices are left out, and so are devices whose description can't be read
  (wuub/rxv#20; #17).
* SSDP discovery skips devices whose description can't be fetched or parsed
  instead of failing (wuub/rxv#93; #9), and devices without the control API,
  such as the CRX-N560 (wuub/rxv#40; #12).
* Setting ``scene`` works under ``python -O`` (wuub/rxv#90; #11).
* ``outputs`` skips HDMI outputs the receiver refuses to report, e.g. on the
  RX-V679 (wuub/rxv#45; #13).
* Menus work on receivers without ``Menu_Status`` or the ``Return`` cursor,
  such as the RX-A2010 (wuub/rxv#81; #14).
* ``menu_status()`` and ``menu_jump_line()`` raise ``MenuUnavailable`` on
  inputs without a menu list, such as HDMI (#15).

Changed
~~~~~~~

* Requires Python 3.10 or newer; tested on 3.10 to 3.14 (#2).
* Dropped the dependency on the old ``mock`` package (wuub/rxv#95, by
  @a-detiste; #3).
* Packaging moved to ``pyproject.toml``, with ``uv`` for development and
  ``ruff`` for linting (#1, #4, #5).
* Releases are published from GitHub Actions with PyPI trusted publishing
  (#10).


0.7.0 (2021-10-10)
------------------

Last release of `wuub/rxv <https://github.com/wuub/rxv>`_, published as
``rxv``.
