from .settings_production import *  # NOQA

DEBUG = True

ALLOWED_HOSTS += ['*']

INTERNAL_IPS = ALLOWED_HOSTS

