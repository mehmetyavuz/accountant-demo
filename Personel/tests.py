import datetime
from decimal import Decimal

from django.test import SimpleTestCase, TestCase

from demo.periods import Period
from demo.testing import make_workspace

from . import payroll
from .models import Avans, GirisCikis, Performans, Personel

# Haziran 2026: 1'i pazartesi. 30 gün, 4 pazar -> 26 iş günü (22 hafta içi + 4 cumartesi).
JUNE = Period(2026, 6)
AFTER_JUNE = datetime.date(2026, 7, 15)
T = datetime.time


def person(salary=52000, is_manager=False, start=datetime.date(2025, 1, 1), end=None):
    return Personel(name='Test', salary=Decimal(salary), is_manager=is_manager, start_date=start, end_date=end)


def full_attendance(until=30, skip=()):
    """Haziran 2026 için eksiksiz mesai: hafta içi 09-18, cumartesi 09-15."""
    rows = []
    for day in range(1, until + 1):
        date = datetime.date(2026, 6, day)
        if date.weekday() == 6 or day in skip:
            continue
        rows.append((date, T(9, 0), T(15, 0) if date.weekday() == 5 else T(18, 0)))
    return rows


class ComputeRowTests(SimpleTestCase):
    """Günlük ücret 52.000 / 26 = 2.000 ₺; dakika ücreti 2.000 / 480."""

    def row(self, attendance, today=AFTER_JUNE, **kwargs):
        who = kwargs.pop('who', None) or person()
        return payroll.compute_row(who, JUNE, today, attendance, **kwargs)

    def test_full_month_earns_exact_salary(self):
        row = self.row(full_attendance())
        self.assertEqual(row['expected_days'], 26)
        self.assertEqual(row['worked_days'], 26)
        self.assertEqual(row['expected_minutes'], 22 * 480 + 4 * 300)
        self.assertEqual(row['worked_minutes'], row['expected_minutes'])
        self.assertEqual(row['absent_days'], 0)
        self.assertEqual(row['gross'], Decimal('52000.00'))
        self.assertEqual(row['hours_pct'], 100)

    def test_absent_day_costs_one_daily_wage(self):
        row = self.row(full_attendance(skip={10}))
        self.assertEqual(row['absent_days'], 1)
        self.assertEqual(row['absence_deduction'], Decimal('2000.00'))
        self.assertEqual(row['gross'], Decimal('50000.00'))

    def test_overtime_is_paid_at_time_and_a_half(self):
        attendance = full_attendance(skip={10}) + [(datetime.date(2026, 6, 10), T(9, 0), T(20, 0))]
        row = self.row(attendance)
        self.assertEqual(row['overtime_minutes'], 120)
        self.assertEqual(row['overtime_pay'], Decimal('750.00'))  # 120 dk × 4,1667 × 1,5
        self.assertEqual(row['gross'], Decimal('52750.00'))

    def test_leaving_early_is_deducted_without_premium(self):
        attendance = full_attendance(skip={10}) + [(datetime.date(2026, 6, 10), T(9, 0), T(17, 0))]
        row = self.row(attendance)
        self.assertEqual(row['short_minutes'], 60)
        self.assertEqual(row['short_deduction'], Decimal('250.00'))
        self.assertEqual(row['gross'], Decimal('51750.00'))

    def test_sunday_work_is_all_overtime_and_not_a_working_day(self):
        attendance = full_attendance() + [(datetime.date(2026, 6, 7), T(10, 0), T(15, 0))]
        row = self.row(attendance)
        self.assertEqual(row['sunday_days'], 1)
        self.assertEqual(row['worked_days'], 26)
        self.assertEqual(row['overtime_minutes'], 240)
        self.assertEqual(row['overtime_pay'], Decimal('1500.00'))

    def test_bonus_is_prorated_by_absence(self):
        row = self.row(full_attendance(skip={10}), bonuses=[Decimal('2600')])
        self.assertEqual(row['bonus'], Decimal('2500.00'))  # 2.600 − 2.600/26 × 1
        self.assertEqual(row['gross'], Decimal('52500.00'))

    def test_advances_reduce_payable_not_gross(self):
        row = self.row(full_attendance(), advances=[(Decimal('5000'), True), (Decimal('1500'), False)])
        self.assertEqual(row['gross'], Decimal('52000.00'))
        self.assertEqual(row['advance_bank'], Decimal('5000.00'))
        self.assertEqual(row['advance_cash'], Decimal('1500.00'))
        self.assertEqual(row['payable'], Decimal('45500.00'))

    def test_manager_gets_full_salary_without_attendance(self):
        row = self.row([], who=person(salary=140000, is_manager=True), advances=[(Decimal('20000'), True)])
        self.assertEqual(row['gross'], Decimal('140000.00'))
        self.assertEqual(row['absent_days'], 0)
        self.assertEqual(row['payable'], Decimal('120000.00'))

    def test_current_month_does_not_count_future_days_as_absence(self):
        today = datetime.date(2026, 6, 10)  # çarşamba; 1-10 arası 9 iş günü
        row = self.row(full_attendance(until=10), today=today)
        self.assertEqual(row['expected_days'], 9)
        self.assertEqual(row['absent_days'], 0)
        self.assertEqual(row['gross'], Decimal('52000.00'))

    def test_days_before_start_date_are_not_expected(self):
        who = person(start=datetime.date(2026, 6, 15))
        attendance = [a for a in full_attendance() if a[0] >= who.start_date]
        row = self.row(attendance, who=who)
        self.assertEqual(row['expected_days'], 14)
        self.assertEqual(row['absent_days'], 0)

    def test_no_attendance_at_all_never_goes_below_zero_days(self):
        row = self.row([])
        self.assertEqual(row['absent_days'], 26)
        self.assertEqual(row['gross'], Decimal('0.00'))
        self.assertEqual(row['hours_pct'], 0)


class PayrollQueryTests(TestCase):
    def setUp(self):
        self.ws = make_workspace()
        self.staff = Personel.objects.create(workspace=self.ws, name='Çalışan', salary=52000,
                                             start_date=datetime.date(2025, 1, 1))
        self.manager = Personel.objects.create(workspace=self.ws, name='Yönetici', salary=100000, is_manager=True,
                                               start_date=datetime.date(2025, 1, 1))
        GirisCikis.objects.bulk_create([
            GirisCikis(workspace=self.ws, personel=self.staff, gun=gun, giris_saati=giris, cikis_saati=cikis)
            for gun, giris, cikis in full_attendance()
        ])
        Avans.objects.create(workspace=self.ws, personel=self.staff, avans=4000, tarih=datetime.date(2026, 6, 12))
        Performans.objects.create(workspace=self.ws, personel=self.staff, performans=2600,
                                  tarih=datetime.date(2026, 6, 20))

    def test_monthly_totals(self):
        report = payroll.monthly_payroll(self.ws, JUNE, AFTER_JUNE)
        self.assertEqual([row['name'] for row in report['rows']], ['Çalışan', 'Yönetici'])
        self.assertEqual(report['totals']['gross'], Decimal('154600.00'))
        self.assertEqual(report['totals']['payable'], Decimal('150600.00'))

    def test_monthly_uses_a_fixed_number_of_queries(self):
        with self.assertNumQueries(4):  # personel + giriş-çıkış + avans + prim
            payroll.monthly_payroll(self.ws, JUNE, AFTER_JUNE)

    def test_yearly_has_twelve_rows_and_skips_future_months(self):
        report = payroll.yearly_payroll(self.ws, 2026, AFTER_JUNE)
        self.assertEqual(len(report['rows']), 12)
        self.assertEqual(report['rows'][5]['gross'], Decimal('154600.00'))
        self.assertEqual(report['rows'][7]['headcount'], 0)  # ağustos henüz gelmedi
        self.assertEqual(report['rows'][7]['gross'], Decimal('0.00'))

    def test_former_employee_drops_out_after_end_date(self):
        self.staff.end_date = datetime.date(2026, 5, 31)
        self.staff.save()
        report = payroll.monthly_payroll(self.ws, JUNE, AFTER_JUNE)
        self.assertEqual([row['name'] for row in report['rows']], ['Yönetici'])

    def test_other_workspace_is_invisible(self):
        other = make_workspace()
        report = payroll.monthly_payroll(other, JUNE, AFTER_JUNE)
        self.assertEqual(report['rows'], [])
