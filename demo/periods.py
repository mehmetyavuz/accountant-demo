"""Rapor dönemleri: bir ay ya da bir yılın tamamı."""
import calendar
import datetime
from dataclasses import dataclass

from django.utils import dates


def month_name(month):
    """Etkin dilde ay adı (Django'nun kendi çevirileri)."""
    return str(dates.MONTHS[month])


def month_short(month):
    return str(dates.MONTHS_3[month]).capitalize()

YEARS_BACK = 2


@dataclass(frozen=True)
class Period:
    year: int
    month: int | None  # None: yılın tamamı

    @property
    def is_yearly(self):
        return self.month is None

    @property
    def start(self):
        return datetime.date(self.year, self.month or 1, 1)

    @property
    def end(self):
        """Dönemin son günü (dahil)."""
        if self.is_yearly:
            return datetime.date(self.year, 12, 31)
        return datetime.date(self.year, self.month, calendar.monthrange(self.year, self.month)[1])

    @property
    def label(self):
        return str(self.year) if self.is_yearly else f'{month_name(self.month)} {self.year}'

    @property
    def previous(self):
        if self.is_yearly:
            return Period(self.year - 1, None)
        if self.month == 1:
            return Period(self.year - 1, 12)
        return Period(self.year, self.month - 1)

    @property
    def query(self):
        return f'yil={self.year}&ay={self.month or 0}'


def parse_period(params, today):
    """`?yil=2026&ay=6` parametrelerini doğrular; `ay=0` yılın tamamıdır.

    Geçersiz ya da aralık dışı değerler hata vermek yerine bugünün dönemine düşer;
    herkese açık bir adreste elle değiştirilen parametre 500 üretmemeli.
    """
    try:
        year = int(params.get('yil', today.year))
    except (TypeError, ValueError):
        year = today.year
    if not today.year - YEARS_BACK <= year <= today.year:
        year = today.year

    default_month = today.month if year == today.year else 12
    try:
        month = int(params.get('ay', default_month))
    except (TypeError, ValueError):
        month = default_month
    if month == 0:
        return Period(year, None)
    if not 1 <= month <= 12:
        month = default_month
    return Period(year, month)


def year_options(today):
    return [today.year - i for i in range(YEARS_BACK + 1)]
