from django.shortcuts import render
from django.utils import timezone
from django.utils.translation import gettext as _

from demo.decorators import workspace_required
from demo.periods import month_name, parse_period

from . import reports
from .models import Category, Transaction

# Kategorik paletin ilk iki rengi; gelir ve gider her ekranda aynı renkle gösterilir.
INCOME_COLOR = '#257de0'
EXPENSE_COLOR = '#f47230'


def _category_page(request, kind, active, title):
    today = timezone.localdate()
    period = parse_period(request.GET, today)
    report = reports.category_report(request.workspace, kind, period, today)
    recent = (Transaction.objects.for_workspace(request.workspace)
              .filter(category__kind=kind, date__range=(period.start, period.end))
              .select_related('category')[:12])
    return render(request, 'muhasebe/category_report.html', {
        'active': active, 'title': title, 'kind': kind, 'period': period,
        'report': report, 'recent': recent,
    })


@workspace_required
def income(request):
    return _category_page(request, Category.INCOME, 'income', _('Gelirler'))


@workspace_required
def expenses(request):
    return _category_page(request, Category.EXPENSE, 'expenses', _('Giderler'))


@workspace_required
def cash(request):
    today = timezone.localdate()
    period = parse_period(request.GET, today)
    report = reports.cashflow_report(request.workspace, period, today)
    labels = [row['label'] if period.is_yearly else str(row['bucket']) for row in report['rows']]
    tips = [row['label'] if period.is_yearly else f"{row['bucket']} {month_name(period.month)}"
            for row in report['rows']]
    flow_chart = {'type': 'bars', 'labels': labels, 'tips': tips, 'series': [
        {'name': _('Gelir'), 'color': INCOME_COLOR, 'values': [float(row['income']) for row in report['rows']]},
        {'name': _('Gider'), 'color': EXPENSE_COLOR, 'values': [float(row['expense']) for row in report['rows']]},
    ]}
    balance_chart = {'type': 'line', 'labels': labels, 'tips': tips, 'series': [
        {'name': _('Kümülatif bakiye'), 'color': INCOME_COLOR, 'values': [float(row['balance']) for row in report['rows']]},
    ]}
    return render(request, 'muhasebe/cash.html', {
        'active': 'cash', 'title': _('Günlük Kasa'), 'period': period, 'report': report,
        'flow_chart': flow_chart, 'balance_chart': balance_chart,
    })


@workspace_required
def plans(request):
    return render(request, 'muhasebe/plans.html', {
        'active': 'plans', 'title': _('Projeler'), 'board': reports.plan_board(request.workspace),
    })
