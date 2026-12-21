.. _developers_troubleshooting:

Troubleshooting
===============

Some common problems can occur during (local) development. We've summarized those here
with a description of the problem and solution.

Can't bind to port 8000 (``docker compose`` or ``runserver``)
-------------------------------------------------------------

**Likely solution**

Ensure you only bring up the Open Zaak service:

.. code-block:: bash

    docker compose up openzaak-web

**Cause**

The ``docker-compose.yml`` also includes the Woo-Publications service itself, which is
mutually exclusive with running it via ``runserver`` on the default port (8000).

You can also run ``runserver`` on a different port instead of the default.


Creating documents fails because Open Zaak can't be reached
-----------------------------------------------------------

**Likely solution**

Add ``openzaak.docker.internal`` to your ``/etc/hosts`` file - see
:ref:`install_etc_hosts`.

**Cause**

The Documents API and Catalogi API services of the docker compose setup point to
``openzaak.docker.internal``. Inside the containers this host resolves to the host
system, but ``runserver`` on the host system needs the ``/etc/hosts`` entry.
