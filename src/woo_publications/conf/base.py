# ruff: noqa: F405
from django.core import validators
from django.utils.translation import gettext_lazy as _

import django_stubs_ext
import structlog
from celery.schedules import crontab
from open_api_framework.conf.base import *  # noqa
from upgrade_check import UpgradeCheck, VersionRange

from woo_publications.logging.processors import drop_user_agent_in_dev

from .utils import config, throttle_rate

django_stubs_ext.monkeypatch()


TIME_ZONE = "Europe/Amsterdam"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

INSTALLED_APPS = INSTALLED_APPS + [
    # External applications.
    "django_structlog",
    "capture_tag",
    "hijack",
    "hijack.contrib.admin",
    "maykin_common",
    "timeline_logger",
    "treebeard",
    "drf_polymorphic",
    # Project applications.
    "woo_publications.accounts",
    "woo_publications.api",
    "woo_publications.config",
    "woo_publications.logging",
    "woo_publications.metadata",
    "woo_publications.publications",
    "woo_publications.utils",
]

MIDDLEWARE = MIDDLEWARE + [
    "hijack.middleware.HijackUserMiddleware",
    # NOTE: affects *all* requests, not just API calls. We can't subclass (yet) either
    # to modify the behaviour, since drf-spectacular has a bug in its `issubclass`
    # check, which is unreleased at the time of writing:
    # https://github.com/tfranzel/drf-spectacular/commit/71c7a04ee8921c01babb11fbe2938397a372dac7
    "djangorestframework_camel_case.middleware.CamelCaseMiddleWare",
]

#
# LOGGING
#
MIDDLEWARE.insert(
    MIDDLEWARE.index("django.contrib.auth.middleware.AuthenticationMiddleware") + 1,
    "django_structlog.middlewares.RequestMiddleware",
)

# Override/fix the default -> TODO: check if there's an open-api-framework update
# available
LOG_LEVEL = config(  # pyright: ignore[reportCallIssue]
    "LOG_LEVEL",
    default="INFO",
    help_text=(
        "Control the verbosity of logging output. "
        "Available values are ``CRITICAL``, ``ERROR``, ``WARNING``, ``INFO`` "
        "and ``DEBUG``."
    ),
)
# TODO - open-api-framework reads the LOG_REQUEST envvar (!)
LOG_OUTGOING_REQUESTS = LOG_REQUESTS

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        # structlog - foreign_pre_chain handles logs coming from stdlib logging module,
        # while the `structlog.configure` call handles everything coming from structlog.
        # They are mutually exclusive.
        "json": {
            "()": structlog.stdlib.ProcessorFormatter,
            "processor": structlog.processors.JSONRenderer(),
            "foreign_pre_chain": [
                structlog.contextvars.merge_contextvars,
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.ExtraAdder(),
                drop_user_agent_in_dev,
                structlog.stdlib.PositionalArgumentsFormatter(),
            ],
        },
        "plain_console": {
            "()": structlog.stdlib.ProcessorFormatter,
            "processor": structlog.dev.ConsoleRenderer(),
            "foreign_pre_chain": [
                structlog.contextvars.merge_contextvars,
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.ExtraAdder(),
                drop_user_agent_in_dev,
                structlog.stdlib.PositionalArgumentsFormatter(),
            ],
        },
        # legacy
        "outgoing_requests": {"()": HttpFormatter},
    },
    "filters": {},
    "handlers": {
        "null": {  # used by the ``mute_logging`` util
            "level": "DEBUG",
            "class": "logging.NullHandler",
        },
        "console": {
            "level": "DEBUG",
            "class": "logging.StreamHandler",
            "formatter": config("LOG_FORMAT_CONSOLE", default="json"),
        },
        # replaces the "django" and "project" handlers - in containerized applications
        # the best practices is to log to stdout (use the console handler).
        "json_file": {
            "level": "DEBUG",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": LOGGING_DIR / "application.jsonl",
            "formatter": "json",
            "maxBytes": 1024 * 1024 * 10,  # 10 MB
            "backupCount": 10,
        },
        "log_outgoing_requests": {
            "level": "DEBUG",
            "class": "logging.StreamHandler",
            # TODO: use nicer formatter, OIP has something?
            "formatter": "outgoing_requests",
        },
        "save_outgoing_requests": {
            "level": "DEBUG",
            "class": "log_outgoing_requests.handlers.DatabaseOutgoingRequestsHandler",
        },
    },
    "loggers": {
        "woo_publications": {
            "handlers": ["json_file"] if not LOG_STDOUT else ["console"],
            "level": LOG_LEVEL,
            "propagate": True,
        },
        "django.request": {
            "handlers": ["json_file"] if not LOG_STDOUT else ["console"],
            "level": "ERROR",
            "propagate": False,
        },
        # suppress django.server request logs because those are already emitted by
        # django-structlog middleware
        "django.server": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
        "django.template": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": True,
        },
        "mozilla_django_oidc": {
            "handlers": ["json_file"] if not LOG_STDOUT else ["console"],
            "level": LOG_LEVEL,
        },
        "log_outgoing_requests": {
            "handlers": (
                ["log_outgoing_requests", "save_outgoing_requests"]
                if LOG_OUTGOING_REQUESTS
                else []
            ),
            "level": "DEBUG",
            "propagate": True,
        },
        "django_structlog": {
            "handlers": ["json_file"] if not LOG_STDOUT else ["console"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
    },
}

structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.filter_by_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        drop_user_agent_in_dev,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        # structlog.processors.ExceptionPrettyPrinter(),
        structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
    ],
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

#
# SECURITY settings
#

CSRF_FAILURE_VIEW = "maykin_common.views.csrf_failure"

#
# Custom settings
#
PROJECT_NAME = _("GPP Publications")
ENABLE_ADMIN_NAV_SIDEBAR = config("ENABLE_ADMIN_NAV_SIDEBAR", default=False)

# Displaying environment information
ENVIRONMENT_LABEL = config(  # pyright: ignore[reportCallIssue]
    "ENVIRONMENT_LABEL",
    default=ENVIRONMENT,
    help_text=(
        "Label shown in the admin to identify the environment. "
        "Defaults to the value of ``ENVIRONMENT``."
    ),
    auto_display_default=False,
)
ENVIRONMENT_BACKGROUND_COLOR = config("ENVIRONMENT_BACKGROUND_COLOR", default="orange")
ENVIRONMENT_FOREGROUND_COLOR = config("ENVIRONMENT_FOREGROUND_COLOR", default="black")
SHOW_ENVIRONMENT = config("SHOW_ENVIRONMENT", default=True)

# This setting is used by the csrf_failure view (accounts app).
# You can specify any path that should match the request.path
# Note: the LOGIN_URL Django setting is not used because you could have
# multiple login urls defined.
LOGIN_URLS = [reverse_lazy("admin:login")]

# Default (connection timeout, read timeout) for the requests library (in seconds)
REQUESTS_DEFAULT_TIMEOUT = (10, 30)

DOCUMENTS_API_SLOW_OPERATIONS_TIMEOUT = config(  # pyright: ignore[reportCallIssue]
    "DOCUMENTS_API_SLOW_OPERATIONS_TIMEOUT",
    default=5 * 60,
    help_text=(
        "Read timeout (in seconds) for Documents API calls whose duration scales "
        "with document size and storage speed: uploading a file part, and unlocking "
        "a document (which merges the uploaded parts server-side). A higher timeout "
        "configured on the Documents API service itself takes precedence."
    ),
)

# The Identifier of `inspanningsverplichting` from the gov origins list for the
# Information Categories.
INSPANNINGSVERPLICHTING_IDENTIFIER = (
    "https://identifier.overheid.nl/tooi/def/thes/kern/c_816e508d"
)

# Image field validator settings
ALLOWED_IMG_EXTENSIONS = config(  # pyright: ignore[reportCallIssue]
    "ALLOWED_IMG_EXTENSIONS",
    default=[
        "jpg",
        "jpeg",
        "png",
        "gif",
        "webp",
    ],
    help_text="The allowed image extensions that we support.",
    group="Image upload settings",
)
assert set(ALLOWED_IMG_EXTENSIONS) <= set(
    validators.get_available_image_extensions()
), "img file type not supported"

MAX_IMG_SIZE = config(  # pyright: ignore[reportCallIssue]
    "MAX_IMG_SIZE",
    default=1_000_000,
    help_text="The maximum size of images in bytes.",
    group="Image upload settings",
)
MAX_IMG_HEIGHT = config(  # pyright: ignore[reportCallIssue]
    "MAX_IMG_HEIGHT",
    default=600,
    help_text="The maximum image height of images in pixels.",
    group="Image upload settings",
)
MAX_IMG_WIDTH = config(  # pyright: ignore[reportCallIssue]
    "MAX_IMG_WIDTH",
    default=600,
    help_text="The maximum image width of images in pixels.",
    group="Image upload settings",
)

STRIP_METADATA_HTML_MAX_FILE_SIZE: int = config(  # pyright: ignore[reportCallIssue]
    "STRIP_METADATA_HTML_MAX_FILE_SIZE",
    default=1024 * 1024 * 5,  # 5MB
    help_text=(
        "The maximum file size (5MB by default) in bytes for HTML files. Adapt "
        "this value based on the memory limits of your celery workers. For practical "
        "reasons, you can assume that a given file size will consume about 10x as "
        "much memory (1MB file -> uses 10MB)."
    ),
    group="Metadata stripping settings",
)

##############################
#                            #
# 3RD PARTY LIBRARY SETTINGS #
#                            #
##############################

#
# Django-Admin-Index
#
ADMIN_INDEX_SHOW_REMAINING_APPS = False
ADMIN_INDEX_SHOW_REMAINING_APPS_TO_SUPERUSERS = True
ADMIN_INDEX_DISPLAY_DROP_DOWN_MENU_CONDITION_FUNCTION = (
    "maykin_common.django_two_factor_auth.should_display_dropdown_menu"
)

#
# DJANGO-AXES
#
# The number of login attempts allowed before a record is created for the
# failed logins. Default: 3
AXES_FAILURE_LIMIT = 10
# If set, defines a period of inactivity after which old failed login attempts
# will be forgotten. Can be set to a python timedelta object or an integer. If
# an integer, will be interpreted as a number of hours. Default: None
AXES_COOLOFF_TIME = 1

#
# MAYKIN-2FA
#
# It uses django-two-factor-auth under the hood so you can configure
# those settings too.
#
# we run the admin site monkeypatch instead.
# Relying Party name for WebAuthn (hardware tokens)
TWO_FACTOR_WEBAUTHN_RP_NAME = f"WOO Publications ({ENVIRONMENT})"


#
# DJANGO-HIJACK
#
HIJACK_PERMISSION_CHECK = "maykin_2fa.hijack.superusers_only_and_is_verified"
HIJACK_INSERT_BEFORE = (
    '<div class="content">'  # note that this only applies to the admin
)

# Subpath (optional)
# This environment variable can be configured during deployment.
SUBPATH = (
    f"/{_subpath.strip('/')}" if (_subpath := config("SUBPATH", default="")) else ""
)

#
# DJANGO REST FRAMEWORK
#

REUSE_API_THROTTLE_RATE = config(  # pyright: ignore[reportCallIssue]
    "REUSE_API_THROTTLE_RATE",
    default="200/hour",
    group="Reuse API",
    help_text=(
        "Maximum number of requests per API key to the reuse API, "
        "as ``<number>/<second|minute|hour|day>``."
    ),
    cast=throttle_rate,
)
REUSE_API_ANON_THROTTLE_RATE = config(  # pyright: ignore[reportCallIssue]
    "REUSE_API_ANON_THROTTLE_RATE",
    default="30/hour",
    group="Reuse API",
    help_text=(
        "Maximum number of anonymous requests per client IP to the reuse API, "
        "as ``<number>/<second|minute|hour|day>``. The client IP is derived "
        "using ``NUM_PROXIES``."
    ),
    cast=throttle_rate,
)

REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "woo_publications.api.drf_spectacular.openapi.AutoSchema",
    "DEFAULT_RENDERER_CLASSES": (
        "djangorestframework_camel_case.render.CamelCaseJSONRenderer",
    ),
    "DEFAULT_PARSER_CLASSES": (
        "djangorestframework_camel_case.parser.CamelCaseJSONParser",
    ),
    # there is no authentication of 'end-users', only authorization (via JWT)
    # of applications
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "woo_publications.api.authorization.TokenAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "woo_publications.api.permissions.ApplicationTokenAuthPermission",
        "woo_publications.api.permissions.AuditHeaderPermission",
    ),
    "DEFAULT_VERSIONING_CLASS": "rest_framework.versioning.URLPathVersioning",
    "DEFAULT_FILTER_BACKENDS": ("django_filters.rest_framework.DjangoFilterBackend",),
    #
    # Versioning
    # NOT to be confused with API_VERSION - it's the major version part.
    "DEFAULT_VERSION": "v1",
    "ALLOWED_VERSIONS": ("v1", "v2", "v3"),
    "VERSION_PARAM": "version",
    #
    # Exception handling
    "EXCEPTION_HANDLER": "woo_publications.api.views.exception_handler",
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
    # Throttling
    "DEFAULT_THROTTLE_RATES": {
        "anon": REUSE_API_ANON_THROTTLE_RATE,
        "reuse": REUSE_API_THROTTLE_RATE,
    },
    "NUM_PROXIES": NUM_PROXIES,
}

API_VERSION = "3.0.0"
REUSE_API_VERSION = "1.0.0"

API_DEFAULT_VERSION = "v3"
REUSE_API_DEFAULT_VERSION = "v1"

SPECTACULAR_SETTINGS = {
    "REDOC_DIST": "SIDECAR",
    "POSTPROCESSING_HOOKS": [
        "drf_spectacular.hooks.postprocess_schema_enums",
        "drf_spectacular.contrib.djangorestframework_camel_case.camelize_serializer_fields",
        "maykin_common.drf_spectacular.hooks.remove_invalid_url_defaults",
        "woo_publications.api.drf_spectacular.hooks.automatic_tag_inclusion",
    ],
    "SERVE_INCLUDE_SCHEMA": False,
    "CAMELIZE_NAMES": True,
    "SCHEMA_PATH_PREFIX": r"/v[0-9]+",
    "SCHEMA_PATH_PREFIX_TRIM": True,
    "TOS": None,
    "CONTACT": {
        "url": "https://github.com/GPP-Woo/GPP-publicatiebank",
        "email": "support@maykinmedia.nl",
    },
    "LICENSE": {
        "name": "EUPL",
        "url": "https://github.com/GPP-Woo/GPP-publicatiebank/blob/main/LICENSE.md",
    },
    "EXTERNAL_DOCS": {
        "description": "Functional and technical documentation",
        "url": "https://gpp-publicatiebank.readthedocs.io/",
    },
}

#
# DJANGO-SENDFILE2
#
SENDFILE_BACKEND = config("SENDFILE_BACKEND", default="django_sendfile.backends.nginx")
SENDFILE_ROOT = PRIVATE_MEDIA_ROOT
SENDFILE_URL = PRIVATE_MEDIA_URL

#
# CELERY - async task queue
#
# CELERY_BROKER_URL  defined in open-api-framework
# CELERY_RESULT_BACKEND  defined in open-api-framework

# Add (by default) 1 (soft), 5 (hard) minute timeouts to all Celery tasks.
CELERY_TASK_TIME_LIMIT = config("CELERY_TASK_HARD_TIME_LIMIT", default=5 * 60)  # hard
CELERY_TASK_SOFT_TIME_LIMIT = config(
    "CELERY_TASK_SOFT_TIME_LIMIT", default=1 * 60
)  # soft

# https://docs.celeryproject.org/en/stable/userguide/periodic-tasks.html#crontab-schedules
CELERY_BEAT_SCHEDULE = {
    "revoke-inzage-procedure-publications": {
        "task": "woo_publications.publications.tasks.revoke_inzage_procedure_publications",  # noqa: E501
        "schedule": crontab(minute=1, hour=0),
    },
}

# Only ACK when the task has been executed. This prevents tasks from getting lost, with
# the drawback that tasks should be idempotent (if they execute partially, the mutations
# executed will be executed again!)
CELERY_TASK_ACKS_LATE = True

# ensure that no tasks are scheduled to a worker that may be running a very long-running
# operation, leading to idle workers and backed-up workers. The `-O fair` option
# *should* have the same effect...
CELERY_WORKER_PREFETCH_MULTIPLIER = 1

#
# DJANGO-UPGRADE-CHECK
#
UPGRADE_CHECK_PATHS = {
    "1.2.0": UpgradeCheck(VersionRange(minimum="1.0.0")),
}

#
# DJANGO-STRUCTLOG
#
DJANGO_STRUCTLOG_IP_LOGGING_ENABLED = False
DJANGO_STRUCTLOG_CELERY_ENABLED = True
