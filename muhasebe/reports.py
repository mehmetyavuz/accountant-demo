"""Gelir, gider ve kasa raporları.

Bütün raporlar `Transaction` satırlarından sorgu anında türetilir; ara tablo ya da
sinyal yoktur. Personel avansları ayrı bir kayıt gerektirmeden "sistem" kategorisi
altında gider olarak görünür.
"""
import datetime
from collections import defaultdict
from decimal import Decimal

from django.db.models import Min, Sum
from django.db.models.functions import TruncMonth
from django.utils.translation import gettext as _

from demo.periods import month_name, month_short
from Personel.models import Avans

from .models import Category, Plan, Transaction

ZERO = Decimal('0')


def _bucket_sums(workspace, kind, period, date_range=None):
    """{(kova, kategori_id): tutar}. Kova: aylık raporda gün, yıllık raporda ay numarası.

    `date_range` verilirse dönemin yalnızca o aralığı toplanır.
    """
    sums = defaultdict(lambda: ZERO)
    date_range = date_range or (period.start, period.end)

    transactions = Transaction.objects.for_workspace(workspace).filter(category__kind=kind, date__range=date_range)
    if period.is_yearly:
        grouped = transactions.annotate(b=TruncMonth('date')).values_list('b', 'category_id').annotate(t=Sum('amount'))
    else:
        grouped = transactions.values_list('date', 'category_id').annotate(t=Sum('amount'))
    for bucket, category_id, total in grouped:
        sums[bucket.month if period.is_yearly else bucket.day, category_id] += total

    if kind == Category.EXPENSE:
        system = Category.objects.for_workspace(workspace).filter(kind=kind, is_system=True).first()
        if system:
            advances = Avans.objects.for_workspace(workspace).filter(tarih__range=date_range)
            for tarih, total in advances.values_list('tarih').annotate(t=Sum('avans')):
                sums[tarih.month if period.is_yearly else tarih.day, system.pk] += total
    return sums


def _period_total(workspace, kind, period, date_range=None):
    return sum(_bucket_sums(workspace, kind, period, date_range).values(), ZERO)


def _comparable_previous(workspace, period):
    """Karşılaştırma için önceki dönem; o dönemin tamamı kayıtlarla kapsanmıyorsa None.

    Kayıtlar dönemin ortasında başlıyorsa (ör. ilk kaydı Aralık'ta olan bir yıl),
    tam bir dönemi birkaç günlük ya da tek aylık veriyle kıyaslamak yanıltıcı bir
    yüzde üretir; bu durumda karşılaştırma hiç gösterilmez.
    """
    firsts = [
        Transaction.objects.for_workspace(workspace).aggregate(d=Min('date'))['d'],
        Avans.objects.for_workspace(workspace).aggregate(d=Min('tarih'))['d'],
    ]
    first = min((d for d in firsts if d), default=None)
    previous = period.previous
    if first is None or previous.start < first.replace(day=1):
        return None
    return previous


def _same_point_in(previous, period, today):
    """Önceki dönemde, bugünün içinde bulunulan dönemdeki yerine karşılık gelen gün."""
    if period.is_yearly:
        try:
            return today.replace(year=previous.year)
        except ValueError:  # 29 Şubat
            return datetime.date(previous.year, 2, 28)
    return min(previous.start + datetime.timedelta(days=today.day - 1), previous.end)


def _comparison(workspace, period, today):
    """Değişim yüzdesinin hangi iki aralık arasında hesaplanacağı; kıyas yoksa None.

    Dönem henüz sürüyorsa (bugün dönemin içindeyse), ayın ilk 18 gününü geçen ayın
    tamamıyla kıyaslamak yapay bir düşüş gösterir. Bu durumda iki taraf da aynı
    uzunlukta tutulur: 1-18 Aralık, 1-18 Kasım ile; yılbaşından bugüne, geçen yılın
    aynı aralığıyla kıyaslanır.
    """
    previous = _comparable_previous(workspace, period)
    if previous is None:
        return None
    if today is None or not period.start <= today < period.end:
        return {'current': (period.start, period.end), 'previous': (previous.start, previous.end),
                'label': previous.label, 'basis': None}

    until = _same_point_in(previous, period, today)
    if period.is_yearly:
        label = f'1 {month_short(1)} – {until.day} {month_short(until.month)} {previous.year}'
        basis = _('geçen yılın aynı dönemine göre')
    else:
        label = f'1–{until.day} {month_name(previous.month)} {previous.year}'
        basis = _('geçen ayın aynı günlerine göre')
    return {'current': (period.start, today), 'previous': (previous.start, until),
            'label': label, 'basis': basis}


def _change_pct(current, previous):
    if not previous:
        return None
    return round(float((current - previous) / previous * 100), 1)


def _bucket_label(period, bucket):
    if period.is_yearly:
        return month_name(bucket)
    return datetime.date(period.year, period.month, bucket)


def category_report(workspace, kind, period, today=None):
    """Kategori kırılımlı gelir ya da gider raporu (gün × kategori veya ay × kategori)."""
    categories = list(Category.objects.for_workspace(workspace).filter(kind=kind))
    sums = _bucket_sums(workspace, kind, period)

    buckets = range(1, 13) if period.is_yearly else sorted({bucket for bucket, _ in sums})
    max_cell = max(sums.values(), default=ZERO)
    rows, column_totals = [], defaultdict(lambda: ZERO)
    for bucket in buckets:
        cells, row_total = [], ZERO
        for category in categories:
            amount = sums.get((bucket, category.pk), ZERO)
            cells.append({
                'amount': amount,
                # Isı haritası gölgesi: en büyük hücreye göre 0-1 arası yoğunluk.
                'intensity': round(float(amount / max_cell), 3) if max_cell else 0,
            })
            column_totals[category.pk] += amount
            row_total += amount
        rows.append({'bucket': bucket, 'label': _bucket_label(period, bucket), 'cells': cells, 'total': row_total})

    total = sum(column_totals.values(), ZERO)
    breakdown = [{
        'category': category,
        'total': column_totals[category.pk],
        'pct': round(float(column_totals[category.pk] / total * 100), 1) if total else 0,
    } for category in categories]
    ranked = sorted(breakdown, key=lambda item: item['total'], reverse=True)
    comparison = _comparison(workspace, period, today)
    previous_total = change_pct = None
    if comparison:
        previous_total = _period_total(workspace, kind, period, comparison['previous'])
        change_pct = _change_pct(_period_total(workspace, kind, period, comparison['current']), previous_total)

    return {
        'categories': categories,
        'rows': rows,
        'breakdown': breakdown,
        'ranked': ranked,
        'top': ranked[0] if ranked and ranked[0]['total'] else None,
        'total': total,
        'previous_total': previous_total,
        'previous_label': comparison['label'] if comparison else period.previous.label,
        'change_pct': change_pct,
        'change_basis': comparison['basis'] if comparison else None,
    }


def cashflow_report(workspace, period, today):
    """Günlük kasa: gelir - gider ve dönem içi kümülatif bakiye."""
    income = defaultdict(lambda: ZERO)
    expense = defaultdict(lambda: ZERO)
    for (bucket, _), amount in _bucket_sums(workspace, Category.INCOME, period).items():
        income[bucket] += amount
    for (bucket, _), amount in _bucket_sums(workspace, Category.EXPENSE, period).items():
        expense[bucket] += amount

    if period.is_yearly:
        last = 12 if period.year < today.year else today.month
    elif (period.year, period.month) == (today.year, today.month):
        last = today.day
    elif period.start > today:
        last = 0
    else:
        last = period.end.day

    rows, balance = [], ZERO
    for bucket in range(1, last + 1):
        net = income[bucket] - expense[bucket]
        balance += net
        rows.append({
            'bucket': bucket,
            'label': _bucket_label(period, bucket),
            'income': income[bucket],
            'expense': expense[bucket],
            'net': net,
            'balance': balance,
            'empty': not income[bucket] and not expense[bucket],
        })

    total_income = sum(income.values(), ZERO)
    total_expense = sum(expense.values(), ZERO)
    net = total_income - total_expense
    comparison = _comparison(workspace, period, today)
    previous_net = change_pct = None
    if comparison:
        def net_of(date_range):
            return (_period_total(workspace, Category.INCOME, period, date_range)
                    - _period_total(workspace, Category.EXPENSE, period, date_range))
        previous_net = net_of(comparison['previous'])
        if previous_net > 0:
            change_pct = _change_pct(net_of(comparison['current']), previous_net)
    return {
        'rows': rows,
        'income': total_income,
        'expense': total_expense,
        'net': net,
        'margin_pct': round(float(net / total_income * 100), 1) if total_income else None,
        'previous_net': previous_net,
        'change_pct': change_pct,
        'change_basis': comparison['basis'] if comparison else None,
    }


def plan_board(workspace):
    """Projeleri dört aşamalı panoya dağıtır."""
    columns = {key: {'key': key, 'label': label, 'plans': [], 'total': ZERO} for key, label in Plan.STAGES}
    for plan in Plan.objects.for_workspace(workspace).order_by('-date_first_meeting', '-id'):
        column = columns[plan.stage]
        column['plans'].append(plan)
        column['total'] += plan.total_price
    board = list(columns.values())
    return {
        'columns': board,
        'count': sum(len(c['plans']) for c in board),
        'pipeline': sum((c['total'] for c in board if c['key'] != Plan.DELIVERED), ZERO),
        'delivered': columns[Plan.DELIVERED]['total'],
    }
