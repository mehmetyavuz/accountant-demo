import datetime
from decimal import Decimal

from django.test import TestCase

from demo.periods import Period
from demo.testing import make_workspace
from Personel.models import Avans, Personel

from . import reports
from .models import Category, Plan, Transaction

D = datetime.date
JUNE = Period(2026, 6)


class ReportTestCase(TestCase):
    def setUp(self):
        self.ws = make_workspace()
        self.rent = self.category('Kira', Category.EXPENSE, 0)
        self.bills = self.category('Faturalar', Category.EXPENSE, 1)
        self.advances = self.category('Personel Avansı', Category.EXPENSE, 2, is_system=True)
        self.sales = self.category('Satış', Category.INCOME, 0)

    def category(self, name, kind, order, ws=None, **extra):
        return Category.objects.create(workspace=ws or self.ws, name=name, kind=kind, order=order, **extra)

    def entry(self, category, date, amount):
        return Transaction.objects.create(workspace=category.workspace, category=category, date=date, amount=amount)


class CategoryReportTests(ReportTestCase):
    def test_pivots_days_by_category(self):
        self.entry(self.rent, D(2026, 6, 1), 1000)
        self.entry(self.bills, D(2026, 6, 1), 200)
        self.entry(self.bills, D(2026, 6, 1), 50)   # aynı gün, aynı kategori: toplanır
        self.entry(self.bills, D(2026, 6, 15), 750)
        report = reports.category_report(self.ws, Category.EXPENSE, JUNE)

        self.assertEqual([c.name for c in report['categories']], ['Kira', 'Faturalar', 'Personel Avansı'])
        self.assertEqual([row['bucket'] for row in report['rows']], [1, 15])  # yalnızca kayıt olan günler
        self.assertEqual([cell['amount'] for cell in report['rows'][0]['cells']], [1000, 250, 0])
        self.assertEqual(report['rows'][0]['total'], 1250)
        self.assertEqual(report['total'], 2000)
        self.assertEqual([item['pct'] for item in report['breakdown']], [50.0, 50.0, 0])
        self.assertEqual(report['rows'][0]['cells'][0]['intensity'], 1)

    def test_income_and_expense_do_not_mix(self):
        self.entry(self.rent, D(2026, 6, 1), 1000)
        self.entry(self.sales, D(2026, 6, 1), 5000)
        self.assertEqual(reports.category_report(self.ws, Category.EXPENSE, JUNE)['total'], 1000)
        self.assertEqual(reports.category_report(self.ws, Category.INCOME, JUNE)['total'], 5000)

    def test_advances_appear_under_the_system_category(self):
        staff = Personel.objects.create(workspace=self.ws, name='A', salary=1)
        Avans.objects.create(workspace=self.ws, personel=staff, avans=3000, tarih=D(2026, 6, 10))
        Avans.objects.create(workspace=self.ws, personel=staff, avans=500, tarih=D(2026, 6, 10))
        report = reports.category_report(self.ws, Category.EXPENSE, JUNE)
        self.assertEqual(report['total'], 3500)
        self.assertEqual(report['top']['category'], self.advances)
        self.assertEqual(reports.category_report(self.ws, Category.INCOME, JUNE)['total'], 0)

    def test_change_against_previous_period(self):
        self.entry(self.rent, D(2026, 5, 1), 1000)
        self.entry(self.rent, D(2026, 6, 1), 1250)
        report = reports.category_report(self.ws, Category.EXPENSE, JUNE)
        self.assertEqual(report['previous_total'], 1000)
        self.assertEqual(report['change_pct'], 25.0)

    def test_yearly_report_has_twelve_month_rows(self):
        self.entry(self.rent, D(2026, 1, 31), 100)
        self.entry(self.rent, D(2026, 12, 1), 300)
        self.entry(self.rent, D(2025, 12, 31), 999)  # başka yıl
        report = reports.category_report(self.ws, Category.EXPENSE, Period(2026, None))
        self.assertEqual(len(report['rows']), 12)
        self.assertEqual(report['rows'][0]['label'], 'Ocak')
        self.assertEqual(report['rows'][0]['total'], 100)
        self.assertEqual(report['rows'][11]['total'], 300)
        self.assertEqual(report['total'], 400)

    def test_yearly_change_needs_the_whole_previous_year(self):
        # Kayıtlar Aralık 2025'te başlıyor: 2025'in yalnızca bir ayı var, kıyas yanıltıcı olur.
        self.entry(self.rent, D(2025, 12, 31), 100)
        self.entry(self.rent, D(2026, 6, 1), 1200)
        report = reports.category_report(self.ws, Category.EXPENSE, Period(2026, None))
        self.assertIsNone(report['previous_total'])
        self.assertIsNone(report['change_pct'])

        self.entry(self.rent, D(2025, 1, 15), 900)  # kayıtlar artık 2025'in başından itibaren
        report = reports.category_report(self.ws, Category.EXPENSE, Period(2026, None))
        self.assertEqual(report['previous_total'], 1000)
        self.assertEqual(report['change_pct'], 20.0)

    def test_current_month_is_compared_with_the_same_days_of_last_month(self):
        self.entry(self.rent, D(2026, 11, 5), 100)
        self.entry(self.rent, D(2026, 11, 25), 900)   # 18'inden sonra: kıyasa girmez
        self.entry(self.rent, D(2026, 12, 3), 150)
        report = reports.category_report(self.ws, Category.EXPENSE, Period(2026, 12), D(2026, 12, 18))
        self.assertEqual(report['total'], 150)
        self.assertEqual(report['previous_total'], 100)
        self.assertEqual(report['change_pct'], 50.0)
        self.assertEqual(report['previous_label'], '1–18 Kasım 2026')
        self.assertEqual(report['change_basis'], 'geçen ayın aynı günlerine göre')

    def test_finished_month_is_compared_with_the_whole_previous_month(self):
        self.entry(self.rent, D(2026, 11, 25), 1000)
        self.entry(self.rent, D(2026, 12, 3), 1500)
        for today in (D(2026, 12, 31), D(2027, 1, 5)):
            report = reports.category_report(self.ws, Category.EXPENSE, Period(2026, 12), today)
            self.assertEqual((report['previous_total'], report['change_pct']), (1000, 50.0))
            self.assertEqual(report['previous_label'], 'Kasım 2026')
            self.assertIsNone(report['change_basis'])

    def test_same_days_stop_at_the_end_of_a_shorter_month(self):
        self.entry(self.rent, D(2026, 2, 1), 100)
        self.entry(self.rent, D(2026, 2, 28), 100)
        report = reports.category_report(self.ws, Category.EXPENSE, Period(2026, 3), D(2026, 3, 30))
        self.assertEqual(report['previous_total'], 200)
        self.assertEqual(report['previous_label'], '1–28 Şubat 2026')

    def test_current_year_is_compared_with_the_same_span_of_last_year(self):
        self.entry(self.rent, D(2025, 1, 10), 1000)
        self.entry(self.rent, D(2025, 12, 20), 5000)  # 18 Aralık'tan sonra: kıyasa girmez
        self.entry(self.rent, D(2026, 6, 1), 1100)
        report = reports.category_report(self.ws, Category.EXPENSE, Period(2026, None), D(2026, 12, 18))
        self.assertEqual(report['previous_total'], 1000)
        self.assertEqual(report['change_pct'], 10.0)
        self.assertEqual(report['previous_label'], '1 Oca – 18 Ara 2025')
        self.assertEqual(report['change_basis'], 'geçen yılın aynı dönemine göre')

    def test_advances_count_towards_data_coverage(self):
        staff = Personel.objects.create(workspace=self.ws, name='A', salary=1)
        Avans.objects.create(workspace=self.ws, personel=staff, avans=500, tarih=D(2026, 5, 20))
        self.entry(self.rent, D(2026, 6, 1), 1000)
        self.assertEqual(reports.category_report(self.ws, Category.EXPENSE, JUNE)['previous_total'], 500)

    def test_empty_period_does_not_divide_by_zero(self):
        report = reports.category_report(self.ws, Category.EXPENSE, JUNE)
        self.assertEqual(report['rows'], [])
        self.assertEqual(report['total'], 0)
        self.assertIsNone(report['top'])
        self.assertIsNone(report['change_pct'])

    def test_zero_amount_rows_do_not_divide_by_zero(self):
        self.entry(self.rent, D(2026, 6, 1), 0)
        report = reports.category_report(self.ws, Category.EXPENSE, JUNE)
        self.assertEqual(report['total'], 0)
        self.assertEqual(report['rows'][0]['cells'][0]['intensity'], 0)

    def test_other_workspace_is_invisible(self):
        other = make_workspace()
        foreign = self.category('Kira', Category.EXPENSE, 0, ws=other)
        self.entry(foreign, D(2026, 6, 1), 9999)
        report = reports.category_report(self.ws, Category.EXPENSE, JUNE)
        self.assertEqual(report['total'], 0)
        self.assertNotIn(foreign, report['categories'])


class CashflowTests(ReportTestCase):
    def test_net_and_running_balance(self):
        self.entry(self.sales, D(2026, 6, 1), 5000)
        self.entry(self.rent, D(2026, 6, 1), 1000)
        self.entry(self.bills, D(2026, 6, 3), 6000)
        report = reports.cashflow_report(self.ws, JUNE, D(2026, 7, 15))
        self.assertEqual(len(report['rows']), 30)
        self.assertEqual([row['net'] for row in report['rows'][:3]], [4000, 0, -6000])
        self.assertEqual([row['balance'] for row in report['rows'][:3]], [4000, 4000, -2000])
        self.assertTrue(report['rows'][1]['empty'])
        self.assertEqual((report['income'], report['expense'], report['net']), (5000, 7000, -2000))
        self.assertEqual(report['margin_pct'], -40.0)

    def test_advances_count_as_expense(self):
        staff = Personel.objects.create(workspace=self.ws, name='A', salary=1)
        Avans.objects.create(workspace=self.ws, personel=staff, avans=3000, tarih=D(2026, 6, 2))
        report = reports.cashflow_report(self.ws, JUNE, D(2026, 7, 15))
        self.assertEqual(report['expense'], 3000)
        self.assertEqual(report['rows'][1]['expense'], 3000)

    def test_current_month_stops_at_today(self):
        report = reports.cashflow_report(self.ws, JUNE, D(2026, 6, 10))
        self.assertEqual(len(report['rows']), 10)

    def test_future_month_is_empty(self):
        report = reports.cashflow_report(self.ws, Period(2026, 8), D(2026, 6, 10))
        self.assertEqual(report['rows'], [])
        self.assertIsNone(report['margin_pct'])

    def test_yearly_change_hidden_when_previous_year_is_partial(self):
        self.entry(self.sales, D(2025, 12, 1), 1000)
        self.entry(self.sales, D(2026, 3, 1), 49000)
        report = reports.cashflow_report(self.ws, Period(2026, None), D(2026, 12, 18))
        self.assertIsNone(report['previous_net'])
        self.assertIsNone(report['change_pct'])
        # Aylık görünümde önceki ay (Aralık 2025) kayıtlarla kapsanıyor.
        self.entry(self.sales, D(2026, 1, 5), 1500)
        self.assertEqual(reports.cashflow_report(self.ws, Period(2026, 1), D(2026, 12, 18))['change_pct'], 50.0)

    def test_current_month_net_uses_the_same_days(self):
        self.entry(self.sales, D(2026, 11, 2), 1000)
        self.entry(self.sales, D(2026, 11, 28), 9000)
        self.entry(self.sales, D(2026, 12, 2), 1200)
        report = reports.cashflow_report(self.ws, Period(2026, 12), D(2026, 12, 18))
        self.assertEqual(report['previous_net'], 1000)
        self.assertEqual(report['change_pct'], 20.0)
        self.assertEqual(report['change_basis'], 'geçen ayın aynı günlerine göre')

    def test_yearly_stops_at_current_month(self):
        self.assertEqual(len(reports.cashflow_report(self.ws, Period(2026, None), D(2026, 6, 10))['rows']), 6)
        self.assertEqual(len(reports.cashflow_report(self.ws, Period(2025, None), D(2026, 6, 10))['rows']), 12)


class PlanBoardTests(ReportTestCase):
    def test_stage_follows_the_latest_filled_date(self):
        day = D(2026, 1, 1)
        cases = [({}, Plan.MEETING), ({'date_offering': day}, Plan.OFFER),
                 ({'date_offering': day, 'date_start': day}, Plan.ACTIVE),
                 ({'date_start': day, 'date_submit': day}, Plan.DELIVERED)]
        for dates, stage in cases:
            self.assertEqual(Plan(company='X', **dates).stage, stage)

    def test_board_totals(self):
        Plan.objects.create(workspace=self.ws, company='A', total_price=100)
        Plan.objects.create(workspace=self.ws, company='B', total_price=250, date_offering=D(2026, 1, 1))
        Plan.objects.create(workspace=self.ws, company='C', total_price=400, date_submit=D(2026, 2, 1))
        Plan.objects.create(workspace=make_workspace(), company='Yabancı', total_price=9999)
        board = reports.plan_board(self.ws)
        self.assertEqual([len(c['plans']) for c in board['columns']], [1, 1, 0, 1])
        self.assertEqual(board['pipeline'], Decimal('350'))
        self.assertEqual(board['delivered'], Decimal('400'))
        self.assertEqual(board['count'], 3)
