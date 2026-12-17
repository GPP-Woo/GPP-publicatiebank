#!/bin/bash

# The documented defaults depend on the settings module (e.g. conf.dev sets
# ENVIRONMENT and reads your local.py), so always generate with the one CI uses
# to check that docs/installation/config.rst is up to date.
export DJANGO_SETTINGS_MODULE=woo_publications.conf.ci

src/manage.py generate_envvar_docs \
    --file docs/installation/config.rst \
    --exclude-group "Content Security Policy" \
    --exclude-group "Cross-Origin-Resource-Sharing" \
    --exclude-group "Celery" \
    --exclude-group "Logging"
