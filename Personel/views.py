from django.shortcuts import render
from django.utils import timezone
from django.utils.translation import gettext as _

from demo.decorators import workspace_required
from demo.periods import month_short, parse_period

from . import payroll


@workspace_required
def payroll_view(request):
    today = timezone.localdate()
    period = parse_period(request.GET, today)
    if period.is_yearly:
        report = payroll.yearly_payroll(request.workspace, period.year, today)
        chart = {'type': 'bars', 'labels': [month_short(row['month']) for row in report['rows']],
                 'tips': [row['label'] for row in report['rows']],
                 'series': [{'name': _('Ödenecek net'), 'color': '#257de0',
                             'values': [float(row['payable']) for row in report['rows']]}]}
    else:
        report = payroll.monthly_payroll(request.workspace, period, today)
        chart = None
    return render(request, 'Personel/payroll.html', {
        'active': 'payroll', 'title': _('Bordro'), 'period': period, 'report': report, 'chart': chart,
    })
