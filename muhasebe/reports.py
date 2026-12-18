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

from demo.periods import month_name
from Personel.models import Avans

from .models import Category, Plan, Transaction

ZERO = Decimal('0')


def _bucket_sums(workspace, kind, period):
    """{(kova, kategori_id): tutar}. Kova: aylık raporda gün, yıllık raporda ay numarası."""
    sums = defaultdict(lambda: ZERO)
    date_range = (period.start, period.end)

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


def _period_total(workspace, kind, period):
    return sum(_bucket_sums(workspace, kind, period).values(), ZERO)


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


def _change_pct(current, previous):
    if not previous:
        return None
    return round(float((current - previous) / previous * 100), 1)


def _bucket_label(period, bucket):
    if period.is_yearly:
        return month_name(bucket)
    return datetime.date(period.year, period.month, bucket)


def category_report(workspace, kind, period):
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
    previous = _comparable_previous(workspace, period)
    previous_total = _period_total(workspace, kind, previous) if previous else None

    return {
        'categories': categories,
        'rows': rows,
        'breakdown': breakdown,
        'ranked': ranked,
        'top': ranked[0] if ranked and ranked[0]['total'] else None,
        'total': total,
        'previous_total': previous_total,
        'change_pct': _change_pct(total, previous_total) if previous else None,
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
    previous = _comparable_previous(workspace, period)
    previous_net = None
    if previous:
        previous_net = (_period_total(workspace, Category.INCOME, previous)
                        - _period_total(workspace, Category.EXPENSE, previous))
    net = total_income - total_expense
    return {
        'rows': rows,
        'income': total_income,
        'expense': total_expense,
        'net': net,
        'margin_pct': round(float(net / total_income * 100), 1) if total_income else None,
        'previous_net': previous_net,
        'change_pct': _change_pct(net, previous_net) if previous_net and previous_net > 0 else None,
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
