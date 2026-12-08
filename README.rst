rxv
===
.. image:: https://badge.fury.io/py/yamaha-rxv.svg
    :target: https://pypi.org/project/yamaha-rxv/


Automation Library for Yamaha receivers


A maintained fork
=================

This is a fork of `wuub/rxv <https://github.com/wuub/rxv>`_, published on
PyPI as ``yamaha-rxv``. The original hasn't had a release since 0.7.0
(October 2021), and attempts to reach its maintainer about taking it over
(`wuub/rxv#84 <https://github.com/wuub/rxv/issues/84>`_) got no reply.
Home Assistant's ``yamaha`` integration depends on it, so this fork carries
on: it merges fixes for open upstream issues and pull requests, each linked
as ``wuub/rxv#N`` in the changelog and the commits.

The package is still ``rxv``, so ``import rxv`` works unchanged; only the
name you install changes. Don't install ``rxv`` and ``yamaha-rxv`` side by
side. If the ``rxv`` name on PyPI is handed over, releases will move back
to it.

See the `changelog <https://github.com/joeferner/rxv/blob/main/CHANGELOG.rst>`_
for what changed since 0.7.0.


Installation
============

Use pip::

  $ pip install yamaha-rxv


Usage
=====

The easiest way to start using is to let SSDP find all available receivers.
In most cases **rxv** module will manage to obtain locations of local compatible devices::

  >>> import rxv
  >>> receivers = rxv.find()
  >>> print(receivers)
  [<RXV model_name="RX-V473" ctrl_url="http://192.168.1.116:80/YamahaRemoteControl/ctrl" at 0x2c1c1d0>]
  >>> rx = receivers[0]
  >>> rx.on = True
  >>> rx.volume
  -51.0
  >>> rx.inputs()
  {'AUDIO': None,
  'HDMI1': None,
  'HDMI2': None,
  (...)
  'iPod (USB)': 'iPod_USB'}
  >>> rx.input
  "NET RADIO"
  >>> rx.input = "HDMI1"
  >>> rx.input
  "HDMI1"
  >>> rx.is_playback_supported()
  False
  >>> rx.input = "AirPlay"
  >>> rx.is_playback_supported()
  True
  >>> from rxv import PlaybackSupport
  >>> (rx.get_playback_support() & PlaybackSupport.PLAY) != 0
  True
  >>> rx.play()
  >>> rx.next()
  >>> rx.outputs
  {'hdmi2': 'off', 'hdmi1': 'on'}
  >>> rx.enable_output('hdmi2', True)
  >>> rx.enable_output('hdmi1', False)
  >>> rx.outputs
  {'hdmi2': 'on', 'hdmi1': 'off'}


`ctrl_url` can also be given directly, e.g. when the address of the receiver
is known or SSDP is not available on the network. `model_name` and
`friendly_name` are read from the receiver unless they are given::

  >>> rx = rxv.RXV("http://192.168.1.116:80/YamahaRemoteControl/ctrl", "RX-V473")

Only discovery sets `serial_number`. A stable ID of the unit can be read from
the receiver in both cases (`None` if it reports none)::

  >>> rx.system_id
  '0A1B2C3D'


License
=======

BSD


Maintainer
==========

* `@joeferner <https://github.com/joeferner>`_ (this fork)


Authors
=======

* `@jnnt <https://github.com/jnnt>`_
* `@wuub <https://github.com/wuub>`_

Contributors
============

* `@briancline <https://github.com/briancline>`_
* `@rthill <https://github.com/rthill>`_
* `@jtai <https://github.com/jtai>`_
* `@ahocquet <https://github.com/ahocquet>`_
* `@Raynes <https://github.com/Raynes>`_
* `@sdague <https://github.com/sdague>`_
* `@postlund <https://github.com/postlund>`_
* `@HerrHofrat <https://github.com/HerrHofrat>`_
* `@mischuh <https://github.com/mischuh>`_
* `@a-detiste <https://github.com/a-detiste>`_
* `@cmuellner <https://github.com/cmuellner>`_


Development
===========

Uses `uv <https://docs.astral.sh/uv/>`_, which the dev container in
``.devcontainer`` sets up::

  $ uv sync
  $ uv run pytest
  $ uv run ruff check
  $ uv run ruff format
  $ uv run check-manifest


Users
=====

* `Home Assistant <https://github.com/home-assistant/home-assistant/>`_
* `rxvc <https://github.com/Raynes/rxvc>`_
