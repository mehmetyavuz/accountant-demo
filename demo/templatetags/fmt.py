from decimal import ROUND_HALF_UP, Decimal

from django import template
from django.utils.translation import get_language
from django.utils.translation import gettext as _

register = template.Library()


def _english():
    return (get_language() or '').startswith('en')


def _group(value, places):
    """Sayıyı etkin dile göre biçimler: tr 1.234,5 · en 1,234.5"""
    thousands, decimal = (',', '.') if _english() else ('.', ',')
    quantum = Decimal(1).scaleb(-places)
    number = Decimal(value).quantize(quantum, rounding=ROUND_HALF_UP)
    sign = '−' if number < 0 else ''
    whole, _dot, fraction = f'{abs(number):f}'.partition('.')
    groups = []
    while whole:
        groups.insert(0, whole[-3:])
        whole = whole[:-3]
    text = thousands.join(groups) or '0'
    return f'{sign}{text}{decimal}{fraction}' if places else f'{sign}{text}'


def _money(value, places):
    if value in (None, ''):
        return '–'
    text = _group(value, places)
    if _english():
        return f'−₺{text[1:]}' if text.startswith('−') else f'₺{text}'
    return f'{text} ₺'


@register.filter
def tl(value):
    """12345.6 -> tr '12.346 ₺' · en '₺12,346' (kuruşsuz)."""
    return _money(value, 0)


@register.filter
def tl2(value):
    return _money(value, 2)


@register.filter
def amount(value):
    """Tablo hücresi: sıfır tutarlar boş gösterilir."""
    if not value:
        return ''
    return _group(value, 0)


@register.filter
def hm(minutes):
    """135 -> tr '2 sa 15 dk' · en '2 h 15 min'."""
    minutes = int(minutes or 0)
    if not minutes:
        return '–'
    hours, rest = divmod(minutes, 60)
    parts = []
    if hours:
        parts.append(_('%(n)s sa') % {'n': hours})
    if rest:
        parts.append(_('%(n)s dk') % {'n': rest})
    return ' '.join(parts)


@register.filter
def hours(minutes):
    text = _group(Decimal(int(minutes or 0)) / 60, 1)
    return text[:-2] if text.endswith(('.0', ',0')) else text


@register.filter
def pct(value):
    text = _group(abs(value), 1)
    return f'{text}%' if _english() else f'%{text}'


@register.filter
def heat(intensity):
    """0-1 yoğunluğu tek renkli (mavi) bir arka plan tonuna çevirir."""
    return f'rgba(37, 125, 224, {round(float(intensity) * 0.38, 3)})' if intensity else 'transparent'
