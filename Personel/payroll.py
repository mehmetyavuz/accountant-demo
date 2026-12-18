"""Bordro hesabı.

Kurallar:
  * Pazar dışındaki her gün iş günüdür. Hafta içi 8, cumartesi 5 saat çalışılır;
    kayıtlı süreden 1 saat öğle arası düşülür.
  * Günlük ücret = aylık maaş / aydaki iş günü sayısı.
  * Gelinmeyen her iş günü için bir günlük ücret kesilir.
  * Günlük süreyi aşan dakikalar %50 zamlı ödenir; eksik kalan dakikalar zamsız kesilir.
    Pazar günü çalışılan sürenin tamamı fazla mesaidir.
  * Performans primi, gelinmeyen günlerle orantılı olarak azalır.
  * Yöneticiler için giriş-çıkış takibi yapılmaz; maaşları tam hesaplanır.
  * İçinde bulunulan ayda yalnızca bugüne kadarki iş günleri beklenir; henüz
    gelmemiş günler devamsızlık sayılmaz.

Fonksiyonlar veritabanından bağımsızdır (`compute_row`) ya da veriyi tek seferde
yükleyip bellekte gruplar (`monthly_payroll`, `yearly_payroll`).
"""
import datetime
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from demo.periods import Period, month_name

from .models import Avans, GirisCikis, Performans, Personel

WEEKDAY_MINUTES = 8 * 60
SATURDAY_MINUTES = 5 * 60
LUNCH_MINUTES = 60
OVERTIME_MULTIPLIER = Decimal('1.5')
ZERO = Decimal('0')
CENT = Decimal('0.01')


def money(value):
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def expected_minutes_for(day):
    weekday = day.weekday()
    if weekday == 6:
        return 0
    return SATURDAY_MINUTES if weekday == 5 else WEEKDAY_MINUTES


def working_days(start, end):
    """[start, end] aralığındaki pazar dışı günler."""
    days = []
    day = start
    while day <= end:
        if day.weekday() != 6:
            days.append(day)
        day += datetime.timedelta(days=1)
    return days


def worked_minutes(giris, cikis):
    span = (cikis.hour * 60 + cikis.minute) - (giris.hour * 60 + giris.minute)
    return max(span - LUNCH_MINUTES, 0)


def compute_row(person, period, today, attendance=(), advances=(), bonuses=()):
    """Tek bir personelin bir aylık bordro satırı.

    attendance: (gun, giris_saati, cikis_saati) üçlüleri
    advances:   (tutar, bankadan_mi) ikilileri
    bonuses:    tutarlar
    """
    month_days = working_days(period.start, period.end)
    # Beklenen aralık: ayın, personelin çalışma süresinin ve bugünün kesişimi.
    window_start = max(period.start, person.start_date)
    window_end = min(period.end, today, person.end_date or period.end)
    expected_days = working_days(window_start, window_end) if window_start <= window_end else []

    salary = Decimal(person.salary)
    advance_bank = sum((Decimal(a) for a, bank in advances if bank), ZERO)
    advance_cash = sum((Decimal(a) for a, bank in advances if not bank), ZERO)
    bonus = sum((Decimal(b) for b in bonuses), ZERO)

    row = {
        'person': person,
        'name': person.name,
        'is_manager': person.is_manager,
        'salary': money(salary),
        'expected_days': len(expected_days),
        'expected_minutes': sum(expected_minutes_for(d) for d in expected_days),
        'worked_days': 0,
        'worked_minutes': 0,
        'overtime_minutes': 0,
        'short_minutes': 0,
        'sunday_days': 0,
        'absent_days': 0,
        'absence_deduction': ZERO,
        'short_deduction': ZERO,
        'overtime_pay': ZERO,
        'bonus': money(bonus),
        'advance_bank': money(advance_bank),
        'advance_cash': money(advance_cash),
    }

    if person.is_manager:
        gross = salary + bonus
    else:
        for gun, giris, cikis in attendance:
            minutes = worked_minutes(giris, cikis)
            expected = expected_minutes_for(gun)
            row['worked_minutes'] += minutes
            if gun.weekday() == 6:
                row['sunday_days'] += 1
            else:
                row['worked_days'] += 1
            diff = minutes - expected
            if diff > 0:
                row['overtime_minutes'] += diff
            else:
                row['short_minutes'] += -diff

        row['absent_days'] = max(len(expected_days) - row['worked_days'], 0)
        daily = salary / len(month_days)
        per_minute = daily / WEEKDAY_MINUTES

        absence_deduction = daily * row['absent_days']
        short_deduction = per_minute * row['short_minutes']
        overtime_pay = per_minute * OVERTIME_MULTIPLIER * row['overtime_minutes']
        if bonus > 0:
            bonus -= bonus / len(month_days) * row['absent_days']

        gross = salary - absence_deduction - short_deduction + overtime_pay + bonus
        row.update(
            absence_deduction=money(absence_deduction),
            short_deduction=money(short_deduction),
            overtime_pay=money(overtime_pay),
            bonus=money(bonus),
        )

    row['gross'] = money(gross)
    row['advances'] = money(advance_bank + advance_cash)
    row['payable'] = money(gross - advance_bank - advance_cash)
    row['deductions'] = money(row['absence_deduction'] + row['short_deduction'])
    expected_minutes = row['expected_minutes']
    row['hours_pct'] = round(row['worked_minutes'] * 100 / expected_minutes) if expected_minutes else 0
    return row


TOTAL_KEYS = ('salary', 'absence_deduction', 'short_deduction', 'deductions', 'overtime_pay', 'bonus',
              'gross', 'advance_bank', 'advance_cash', 'advances', 'payable')


def _totals(rows):
    return {key: money(sum((row[key] for row in rows), ZERO)) for key in TOTAL_KEYS}


def _load(workspace, start, end):
    """Aralıktaki bordro girdilerini üç sorguda yükler ve (personel, yıl, ay) bazında gruplar."""
    attendance, advances, bonuses = defaultdict(list), defaultdict(list), defaultdict(list)
    for pid, gun, giris, cikis in (GirisCikis.objects.for_workspace(workspace)
                                   .filter(gun__range=(start, end))
                                   .values_list('personel_id', 'gun', 'giris_saati', 'cikis_saati')):
        attendance[pid, gun.year, gun.month].append((gun, giris, cikis))
    for pid, tarih, tutar, bank in (Avans.objects.for_workspace(workspace)
                                    .filter(tarih__range=(start, end))
                                    .values_list('personel_id', 'tarih', 'avans', 'bankadan_mi')):
        advances[pid, tarih.year, tarih.month].append((tutar, bank))
    for pid, tarih, tutar in (Performans.objects.for_workspace(workspace)
                              .filter(tarih__range=(start, end))
                              .values_list('personel_id', 'tarih', 'performans')):
        bonuses[pid, tarih.year, tarih.month].append(tutar)
    return attendance, advances, bonuses


def _month_rows(people, period, today, data):
    if period.start > today:
        return []
    attendance, advances, bonuses = data
    rows = []
    for person in people:
        if person.start_date > period.end or (person.end_date and person.end_date < period.start):
            continue
        key = (person.pk, period.year, period.month)
        rows.append(compute_row(person, period, today, attendance[key], advances[key], bonuses[key]))
    return rows


def monthly_payroll(workspace, period, today):
    people = list(Personel.objects.for_workspace(workspace))
    rows = _month_rows(people, period, today, _load(workspace, period.start, period.end))
    return {'rows': rows, 'totals': _totals(rows)}


def yearly_payroll(workspace, year, today):
    people = list(Personel.objects.for_workspace(workspace))
    data = _load(workspace, datetime.date(year, 1, 1), datetime.date(year, 12, 31))
    rows = []
    for month in range(1, 13):
        month_rows = _month_rows(people, Period(year, month), today, data)
        totals = _totals(month_rows)
        totals.update(label=month_name(month), month=month, headcount=len(month_rows))
        rows.append(totals)
    return {'rows': rows, 'totals': _totals(rows)}
