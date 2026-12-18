from django.conf import settings
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .periods import month_name, year_options

NAV = [
    ('cash', _('Günlük Kasa'), 'kasa'),
    ('income', _('Gelirler'), 'gelirler'),
    ('expenses', _('Giderler'), 'giderler'),
    ('payroll', _('Bordro'), 'bordro'),
    ('plans', _('Projeler'), 'projeler'),
]


def shell(request):
    today = timezone.localdate()
    return {
        'nav': NAV,
        'today': today,
        'months': [(month, month_name(month)) for month in range(1, 13)],
        'year_options': year_options(today),
        'idle_minutes': settings.DEMO_IDLE_MINUTES,
    }
