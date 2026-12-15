.. SPDX-FileCopyrightText: 2026 - GitHub user: fredericks1982
.. SPDX-License-Identifier: Apache-2.0

API Reference
=============

.. note::
    This page is dynamically created using the
    `sphinx.ext.autodoc <https://www.sphinx-doc.org/en/master/usage/extensions/autodoc.html>`_
    extension.


CAME Domotic API
----------------

.. automodule:: aiocamedomotic.came_domotic_api
   :members:


Entity models
-------------

.. automodule:: aiocamedomotic.models
   :members:


Constants
---------

.. automodule:: aiocamedomotic.const
   :members: AckErrorCode, CAME_MAC_PREFIXES, DeviceType, TEMPERATURE_INVALID_RAW,
      UpdateIndicator


Utilities
---------

.. autofunction:: aiocamedomotic.utils.async_is_came_endpoint

.. autofunction:: aiocamedomotic.utils.raw_temperature_to_celsius

.. automodule:: aiocamedomotic.anonymizer
   :members: TRAFFIC_LOGGER


Errors
------

.. automodule:: aiocamedomotic.errors
   :members:


Auth module
-----------

.. automodule:: aiocamedomotic.auth
   :members:
..    :undoc-members:
..    :show-inheritance:
