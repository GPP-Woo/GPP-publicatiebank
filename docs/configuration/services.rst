.. _configuration_services:

Services
========

GPP-Publicatiebank is designed to operate in a micro-service environment, which broadly
means that it talks to other APIs to be able to function correctly - see
:ref:`installation_requirements` for some more background information and things that
need to be arranged in those external services.

The services configuration in GPP-Publicatiebank stores the connection and
authentication details for those external services.

General instructions
--------------------

To view and manage services, navigate to **Admin** > **Configuration** > **Services**.

The list shows an overview of configured services, displaying the label/name, the kind
of service and the base URL where it is hosted.

In the top right of the page, you can click the **Service toevoegen** button to add a
new service. To edit an existing service, click its label, which takes you to the
edit page.

.. _configuration_services_documents_api:

Documents API configuration
---------------------------

GPP-Publicatiebank depends on the
`Documents API <https://vng-realisatie.github.io/gemma-zaken/standaard/documenten/>`_.

What you'll need
~~~~~~~~~~~~~~~~

* The API root URL, e.g. ``https://api.example.com/documenten/api/v1/``
* API credentials: a client ID and secret
* RSIN of the organisation that will own the documents in the Documents API. Typically
  this will be the RSIN of your municipality.

Configuration in the registration component
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

1. Navigate to the **Admin** environment.
2. In the menu, navigate to **Configuration** > **Services**.
3. Click the **Add service** button in the top right of the screen.
4. Fill out the form fields:

    - ``Label``: a label so you can recognize the service in a choice list, e.g. "Documents API".
    - ``Type``: select "DRC (Informatieobjecten)"
    - ``API root URL``: enter the obtained base URL of the API, e.g.
      ``https://api.example.com/documenten/api/v1/`` from the examples in the previous
      section.
    - ``Client ID`` and ``Secret``: enter the credentials obtained from the requirements
      in the previous section.
    - ``Authorization type``: select "ZGW client_id + secret"

5. Save the changes.
6. Now, we must instruct the application to use this service. Navigate to
   **Configuration** > **General configuration**.
7. Fill out the form fields:

    - ``Documents API service``: select the service that you created in step 4.
    - ``RSIN organisation``: enter the RSIN obtained from the requirements in the
      previous section.

8. Save the changes.

.. note:: The general configuration can only be saved with the Documents API,
   :ref:`Catalogi API <configuration_services_catalogi_api>` and GPP-zoeken services
   selected. Add all three services first.

.. _configuration_services_catalogi_api:

Catalogi API configuration
--------------------------

GPP-Publicatiebank depends on the
`Catalogi API <https://vng-realisatie.github.io/gemma-zaken/standaard/catalogi/>`_ to
manage the document types of the documents.

What you'll need
~~~~~~~~~~~~~~~~

* The API root URL, e.g. ``https://api.example.com/catalogi/api/v1/``. With Open Zaak,
  this is the Catalogi API of the instance that provides the Documents API.
* API credentials: a client ID and secret. With Open Zaak, these can be the same
  credentials as for the Documents API.

Configuration in the registration component
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

1. Navigate to the **Admin** environment.
2. In the menu, navigate to **Configuration** > **Services**.
3. Click the **Add service** button in the top right of the screen.
4. Fill out the form fields:

    - ``Label``: a label so you can recognize the service in a choice list, e.g. "Catalogi API".
    - ``Type``: select "ZTC (Zaaktypen)"
    - ``API root URL``: enter the obtained base URL of the API, e.g.
      ``https://api.example.com/catalogi/api/v1/`` from the examples in the previous
      section.
    - ``Client ID`` and ``Secret``: enter the credentials obtained from the requirements
      in the previous section.
    - ``Authorization type``: select "ZGW client_id + secret"

5. Save the changes.
6. Now, we must instruct the application to use this service. Navigate to
   **Configuration** > **General configuration**.
7. Fill out the form fields:

    - ``Catalogi API service``: select the service that you created in step 4.
    - Leave ``Catalogus url`` and ``Default informatieobjecttype url`` empty: saving
      fills them in. Only if the Catalogi API already has a catalogus with domain
      ``GPP`` for the organisation RSIN, enter its URL in ``Catalogus url``. A Catalogi
      API allows one catalogus per domain and RSIN.

8. Save the changes. This creates the catalogus and the default informatieobjecttype.
   In the background, a Celery worker then gives every information category its own
   informatieobjecttype and updates the existing documents.

   If the admin shows an error instead, fix the cause and save again. Usually the
   service can't be reached, the ``catalogi.*`` scopes are missing (see
   :ref:`installation_requirements_catalogi_api`), or the catalogus from step 7 already
   exists.

9. Check the information categories: navigate to **Metadata** > **Information
   categories** and click **View API resource URLs**. Every information category should
   show the URL of its informatieobjecttype. If one has no URL, open that information
   category and save it again. Once all of them have a URL, the **Sync Document API**
   button appears, which updates the existing documents again if that was interrupted.

.. warning:: Until the Catalogi API is set up, document uploads fail.

**Using the management command**

On an installation upgraded from 2.x, you can run the ``setup_catalogi_api`` management
command instead of steps 1 to 8, in a container (or Kubernetes pod) of
GPP-publicatiebank:

.. code-block:: bash

    python src/manage.py setup_catalogi_api

If no Catalogi API service is selected yet, the command creates one from the Documents
API service, with the same credentials and ``/catalogi/api/v1/`` instead of
``/documenten/api/v1/`` in the API root. This only works if one system provides both
APIs at those paths, as Open Zaak does.

GPP-Zoeken configuration
------------------------

GPP-Publicatiebank depends on the `GPP-zoeken <https://gpp-zoeken.readthedocs.io/>`_
service to make publications available in the citizen portal. A service needs to be
configured for this. If no service is configured, indexing operations will be skipped.

What you'll need
~~~~~~~~~~~~~~~~

* The API root URL, e.g. ``https://gpp-zoeken.example.com/api/v1/``
* API credentials, typically a token: e.g. ``TtYjZpmv9uRg3BxrMQ2z5d``

Configuration in the registration component
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

1. Navigate to the **Admin** environment.
2. In the menu, navigate to **Configuration** > **Services**.
3. Click the **Add service** button in the top right of the screen.
4. Fill out the form fields:

    - ``Label``: a label so you can recognize the service in a choice list, e.g. "GPP-Zoeken  ".
    - ``Type``: select "ORC (Overige)"
    - ``API root URL``: enter the obtained base URL of the API, e.g.
      ``https://gpp-zoeken.example.com/api/v1/`` from the examples in the previous
      section.
    - ``Authorization type``: select "API key"
    - ``Header key`` enter ``Authorization``
    - ``Header value``: enter ``Token <token value>``, for example
      ``Token TtYjZpmv9uRg3BxrMQ2z5d``.

5. Save the changes.
6. Now, we must instruct the application to use this service. Navigate to
   **Configuration** > **General configuration**.
7. Fill out the form fields and find:

    - ``GPP Search service``: select the service that you created in step 4.

8. Save the changes.
