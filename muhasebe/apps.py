from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class MuhasebeConfig(AppConfig):
    name = 'muhasebe'
    verbose_name = _('Gelir, gider ve projeler')
