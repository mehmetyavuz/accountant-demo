import datetime

from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.db.models import Sum
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from muhasebe.models import Category, Plan, Transaction
from Personel.models import Avans, GirisCikis, Performans, Personel

from . import services
from .models import Workspace
from .periods import Period, parse_period
from .templatetags import fmt

User = get_user_model()
TODAY = datetime.date(2026, 6, 10)
REPORT_URLS = ['kasa', 'gelirler', 'giderler', 'bordro', 'projeler']


def rows_in(workspace):
    return {model.__name__: model.objects.filter(workspace=workspace).count() for model in services.BUSINESS_MODELS}


class PeriodTests(SimpleTestCase):
    def test_defaults_to_current_month(self):
        self.assertEqual(parse_period({}, TODAY), Period(2026, 6))

    def test_zero_month_means_whole_year(self):
        period = parse_period({'yil': '2025', 'ay': '0'}, TODAY)
        self.assertTrue(period.is_yearly)
        self.assertEqual((period.start, period.end), (datetime.date(2025, 1, 1), datetime.date(2025, 12, 31)))

    def test_garbage_falls_back_instead_of_raising(self):
        for params in [{'ay': '13'}, {'ay': 'abc'}, {'ay': '-1'}, {'yil': 'x'}, {'yil': '1800'}, {'yil': '9999'},
                       {'yil': '', 'ay': ''}]:
            self.assertEqual(parse_period(params, TODAY), Period(2026, 6), params)

    def test_past_year_defaults_to_december(self):
        self.assertEqual(parse_period({'yil': '2025'}, TODAY), Period(2025, 12))

    def test_previous_wraps_over_new_year(self):
        self.assertEqual(Period(2026, 1).previous, Period(2025, 12))
        self.assertEqual(Period(2026, None).previous, Period(2025, None))

    def test_month_end(self):
        self.assertEqual(Period(2024, 2).end, datetime.date(2024, 2, 29))


class FormatTests(SimpleTestCase):
    def test_money(self):
        self.assertEqual(fmt.tl(1234567.5), '1.234.568 ₺')
        self.assertEqual(fmt.tl2(-1234.5), '−1.234,50 ₺')
        self.assertEqual(fmt.tl(0), '0 ₺')
        self.assertEqual(fmt.amount(0), '')

    def test_durations(self):
        self.assertEqual(fmt.hm(135), '2 sa 15 dk')
        self.assertEqual(fmt.hm(60), '1 sa')
        self.assertEqual(fmt.hm(0), '–')
        self.assertEqual(fmt.hours(450), '7,5')


class SeedTests(TestCase):
    def test_same_day_produces_identical_data(self):
        first = services.create_workspace(today=TODAY)
        second = services.create_workspace(today=TODAY)
        self.assertEqual(rows_in(first), rows_in(second))
        totals = [Transaction.objects.filter(workspace=ws).aggregate(t=Sum('amount'))['t'] for ws in (first, second)]
        self.assertEqual(totals[0], totals[1])

    def test_shape(self):
        workspace = services.create_workspace(today=TODAY)
        counts = rows_in(workspace)
        self.assertEqual(counts['Personel'], 4)
        self.assertEqual(counts['Category'], 14)
        self.assertEqual(counts['Plan'], 12)
        self.assertLess(sum(counts.values()), 4000)
        self.assertEqual(Category.objects.filter(workspace=workspace, is_system=True).count(), 1)

    def test_nothing_is_dated_in_the_future(self):
        workspace = services.create_workspace(today=TODAY)
        self.assertFalse(Transaction.objects.filter(workspace=workspace, date__gt=TODAY).exists())
        self.assertFalse(GirisCikis.objects.filter(workspace=workspace, gun__gt=TODAY).exists())
        self.assertFalse(Avans.objects.filter(workspace=workspace, tarih__gt=TODAY).exists())
        self.assertFalse(Performans.objects.filter(workspace=workspace, tarih__gt=TODAY).exists())
        self.assertTrue(Transaction.objects.filter(workspace=workspace, date__month=6, date__year=2026).exists())


class LifecycleTests(TestCase):
    def start(self, client=None):
        client = client or self.client
        response = client.post(reverse('demo-start'))
        self.assertRedirects(response, reverse('kasa'), fetch_redirect_response=False)
        return Workspace.objects.get(user_id=client.session['_auth_user_id'])

    def test_landing_is_public_and_reports_are_not(self):
        self.assertEqual(self.client.get('/').status_code, 200)
        for name in REPORT_URLS:
            self.assertRedirects(self.client.get(reverse(name)), '/', fetch_redirect_response=False)
        for name in ['demo-reset']:
            self.assertRedirects(self.client.post(reverse(name)), '/', fetch_redirect_response=False)

    def test_start_requires_post(self):
        self.assertEqual(self.client.get(reverse('demo-start')).status_code, 405)
        self.assertEqual(Workspace.objects.count(), 0)

    def test_start_creates_a_restricted_user_with_seeded_data(self):
        workspace = self.start()
        user = workspace.user
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.has_usable_password())
        self.assertTrue(user.has_perm('muhasebe.change_transaction'))
        self.assertFalse(user.has_perm('auth.change_user'))
        self.assertFalse(user.has_perm('auth.add_user'))
        self.assertFalse(user.has_perm('demo.change_workspace'))
        self.assertGreater(rows_in(workspace)['Transaction'], 500)

    def test_starting_twice_keeps_the_same_workspace(self):
        first = self.start()
        self.client.post(reverse('demo-start'))
        self.assertEqual(Workspace.objects.count(), 1)
        self.assertEqual(Workspace.objects.get(), first)

    def test_every_report_renders(self):
        self.start()
        for name in REPORT_URLS:
            for query in ['', '?ay=0', '?yil=2025&ay=3', '?ay=13', '?ay=abc&yil=x', '?yil=1800&ay=0']:
                with self.subTest(page=name, query=query):
                    self.assertEqual(self.client.get(reverse(name) + query).status_code, 200)
        self.assertRedirects(self.client.get('/'), reverse('kasa'), fetch_redirect_response=False)

    def test_reports_render_for_an_empty_workspace(self):
        workspace = self.start()
        for model in services.BUSINESS_MODELS:
            model.objects.filter(workspace=workspace).delete()
        for name in REPORT_URLS:
            for query in ['', '?ay=0']:
                with self.subTest(page=name, query=query):
                    self.assertEqual(self.client.get(reverse(name) + query).status_code, 200)

    def test_logout_deletes_everything(self):
        workspace = self.start()
        user_id = workspace.user_id
        self.assertRedirects(self.client.post(reverse('demo-end')), '/', fetch_redirect_response=False)
        self.assertFalse(User.objects.filter(pk=user_id).exists())
        self.assertFalse(Workspace.objects.exists())
        for model in services.BUSINESS_MODELS:
            self.assertFalse(model.objects.exists(), model.__name__)
        self.assertRedirects(self.client.get(reverse('kasa')), '/', fetch_redirect_response=False)

    def test_logout_leaves_other_visitors_alone(self):
        mine = self.start()
        other_client = self.client_class()
        theirs = self.start(other_client)
        before = rows_in(theirs)
        self.client.post(reverse('demo-end'))
        self.assertFalse(Workspace.objects.filter(pk=mine.pk).exists())
        self.assertEqual(rows_in(theirs), before)
        self.assertEqual(other_client.get(reverse('kasa')).status_code, 200)

    def test_reset_restores_seed_data(self):
        workspace = self.start()
        before = rows_in(workspace)
        Transaction.objects.filter(workspace=workspace).delete()
        Personel.objects.filter(workspace=workspace).update(name='Değişti')
        self.assertRedirects(self.client.post(reverse('demo-reset')), reverse('kasa'), fetch_redirect_response=False)
        self.assertEqual(rows_in(workspace), before)
        self.assertFalse(Personel.objects.filter(workspace=workspace, name='Değişti').exists())
        self.assertEqual(Workspace.objects.get(), workspace)

    def test_idle_workspaces_are_removed(self):
        stale = services.create_workspace()
        fresh = services.create_workspace()
        Workspace.objects.filter(pk=stale.pk).update(last_seen_at=timezone.now() - datetime.timedelta(minutes=61))
        self.assertEqual(services.cleanup_expired(), 1)
        self.assertEqual(list(Workspace.objects.all()), [fresh])
        self.assertFalse(User.objects.filter(pk=stale.user_id).exists())
        self.assertFalse(Transaction.objects.filter(workspace_id=stale.pk).exists())

    def test_starting_a_demo_sweeps_idle_workspaces(self):
        stale = services.create_workspace()
        Workspace.objects.filter(pk=stale.pk).update(last_seen_at=timezone.now() - datetime.timedelta(hours=3))
        self.start()
        self.assertFalse(Workspace.objects.filter(pk=stale.pk).exists())

    def test_expired_sessions_are_swept(self):
        self.start()
        Session.objects.update(expire_date=timezone.now() - datetime.timedelta(days=1))
        services.cleanup_expired()
        self.assertFalse(Session.objects.exists())

    @override_settings(DEMO_MAX_WORKSPACES=2)
    def test_capacity_evicts_the_least_recently_seen(self):
        oldest = services.create_workspace()
        newer = services.create_workspace()
        Workspace.objects.filter(pk=oldest.pk).update(last_seen_at=timezone.now() - datetime.timedelta(minutes=30))
        mine = self.start()
        self.assertEqual(set(Workspace.objects.all()), {newer, mine})

    def test_activity_refreshes_last_seen(self):
        workspace = self.start()
        old = timezone.now() - datetime.timedelta(minutes=30)
        Workspace.objects.filter(pk=workspace.pk).update(last_seen_at=old)
        self.client.get(reverse('kasa'))
        workspace.refresh_from_db()
        self.assertGreater(workspace.last_seen_at, old + datetime.timedelta(minutes=29))

    def test_deleted_workspace_logs_the_visitor_out(self):
        workspace = self.start()
        workspace.user.delete()
        self.assertRedirects(self.client.get(reverse('kasa')), '/', fetch_redirect_response=False)


class AdminIsolationTests(TestCase):
    """A ziyaretçisi, B'nin hiçbir kaydını admin üzerinden göremez ve değiştiremez."""

    MODELS = [Category, Transaction, Plan, Personel, Avans, Performans, GirisCikis]

    def setUp(self):
        self.client.post(reverse('demo-start'))
        self.mine = Workspace.objects.get(user_id=self.client.session['_auth_user_id'])
        self.theirs = services.create_workspace()
        # Üreteç herkese aynı veriyi verir; sızıntıyı görebilmek için B'ninkileri işaretle.
        Personel.objects.filter(workspace=self.theirs).update(name='YABANCI PERSONEL')
        Category.objects.filter(workspace=self.theirs).update(name='YABANCI KATEGORI')
        Plan.objects.filter(workspace=self.theirs).update(company='YABANCI FIRMA')
        Transaction.objects.filter(workspace=self.theirs).update(description='YABANCI KAYIT')

    def admin_url(self, model, action, *args):
        return reverse(f'admin:{model._meta.app_label}_{model._meta.model_name}_{action}', args=args)

    def test_changelists_show_only_own_rows(self):
        for model in self.MODELS:
            with self.subTest(model=model.__name__):
                response = self.client.get(self.admin_url(model, 'changelist'))
                self.assertEqual(response.status_code, 200)
                queryset = response.context['cl'].queryset
                self.assertEqual(queryset.count(), model.objects.filter(workspace=self.mine).count())
                self.assertFalse(queryset.exclude(workspace=self.mine).exists())
                self.assertNotContains(response, 'YABANCI')

    def test_search_does_not_reach_other_workspaces(self):
        response = self.client.get(self.admin_url(Transaction, 'changelist') + '?q=YABANCI')
        self.assertEqual(response.context['cl'].queryset.count(), 0)
        response = self.client.get(self.admin_url(Personel, 'changelist') + '?q=YABANCI')
        self.assertEqual(response.context['cl'].queryset.count(), 0)

    def test_foreign_objects_cannot_be_opened_changed_or_deleted(self):
        for model in self.MODELS:
            foreign = model.objects.filter(workspace=self.theirs).first()
            before = model.objects.filter(workspace=self.theirs).count()
            for action in ['change', 'delete', 'history']:
                with self.subTest(model=model.__name__, action=action):
                    url = self.admin_url(model, action, foreign.pk)
                    self.assertNotEqual(self.client.get(url).status_code, 200)
                    self.assertNotEqual(self.client.post(url, {'post': 'yes'}).status_code, 200)
            self.assertEqual(model.objects.filter(workspace=self.theirs).count(), before)

    def test_bulk_delete_cannot_touch_foreign_rows(self):
        foreign = Plan.objects.filter(workspace=self.theirs).first()
        self.client.post(self.admin_url(Plan, 'changelist'),
                         {'action': 'delete_selected', '_selected_action': [foreign.pk], 'post': 'yes'})
        self.assertTrue(Plan.objects.filter(pk=foreign.pk).exists())

    def test_foreign_key_choices_are_scoped(self):
        cases = [(Transaction, 'category', Category), (Avans, 'personel', Personel),
                 (Performans, 'personel', Personel), (GirisCikis, 'personel', Personel)]
        for model, field, related in cases:
            with self.subTest(model=model.__name__):
                response = self.client.get(self.admin_url(model, 'add'))
                choices = response.context['adminform'].form.fields[field].queryset
                self.assertTrue(choices.exists())
                self.assertFalse(choices.exclude(workspace=self.mine).exists())
                self.assertNotContains(response, 'YABANCI')

    def test_new_rows_belong_to_the_visitor(self):
        category = Category.objects.filter(workspace=self.mine, is_system=False).first()
        response = self.client.post(self.admin_url(Transaction, 'add'), {
            'date': '2026-06-01', 'category': category.pk, 'amount': '123.45', 'description': 'Benim kaydım'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Transaction.objects.get(description='Benim kaydım').workspace, self.mine)

    def test_posting_a_foreign_category_is_rejected(self):
        foreign = Category.objects.filter(workspace=self.theirs, is_system=False).first()
        response = self.client.post(self.admin_url(Transaction, 'add'), {
            'date': '2026-06-01', 'category': foreign.pk, 'amount': '1', 'description': 'Sızıntı'})
        self.assertEqual(response.status_code, 200)  # form hatasıyla yeniden gösterilir
        self.assertFalse(Transaction.objects.filter(description='Sızıntı').exists())

    def test_system_category_cannot_be_deleted_or_used_for_entries(self):
        system = Category.objects.get(workspace=self.mine, is_system=True)
        self.assertEqual(self.client.post(self.admin_url(Category, 'delete', system.pk), {'post': 'yes'}).status_code, 403)
        self.assertTrue(Category.objects.filter(pk=system.pk).exists())
        response = self.client.get(self.admin_url(Transaction, 'add'))
        self.assertNotIn(system, response.context['adminform'].form.fields['category'].queryset)

    def test_category_in_use_cannot_be_deleted(self):
        category = Transaction.objects.filter(workspace=self.mine).first().category
        self.client.post(self.admin_url(Category, 'delete', category.pk), {'post': 'yes'})
        self.assertTrue(Category.objects.filter(pk=category.pk).exists())

    def test_reports_do_not_leak(self):
        for name in REPORT_URLS:
            for query in ['', '?ay=0']:
                with self.subTest(page=name, query=query):
                    self.assertNotContains(self.client.get(reverse(name) + query), 'YABANCI')

    def test_user_management_is_not_exposed(self):
        index = self.client.get(reverse('admin:index'))
        self.assertEqual(index.status_code, 200)
        self.assertNotContains(index, '/admin/auth/')
        self.assertEqual(self.client.get('/admin/auth/user/').status_code, 404)
        self.assertEqual(self.client.get('/admin/demo/workspace/').status_code, 404)

    def test_password_change_is_disabled(self):
        response = self.client.post(reverse('admin:password_change'),
                                    {'old_password': 'x', 'new_password1': 'Yeni-parola-123', 'new_password2': 'Yeni-parola-123'})
        self.assertRedirects(response, reverse('admin:index'), fetch_redirect_response=False)
        self.assertFalse(self.mine.user.__class__.objects.get(pk=self.mine.user_id).has_usable_password())

    def test_admin_has_no_login_form(self):
        anonymous = self.client_class()
        self.assertRedirects(anonymous.get(reverse('admin:login')), '/', fetch_redirect_response=False)
        response = anonymous.get(reverse('admin:index'))
        self.assertEqual(response.status_code, 302)

    def test_admin_logout_ends_the_demo(self):
        self.client.post(reverse('admin:logout'))
        self.assertFalse(Workspace.objects.filter(pk=self.mine.pk).exists())
        self.assertTrue(Workspace.objects.filter(pk=self.theirs.pk).exists())

    def test_staff_without_workspace_has_no_admin_access(self):
        User.objects.create_user('personel', password='Gizli-parola-123', is_staff=True, is_superuser=True)
        outsider = self.client_class()
        outsider.login(username='personel', password='Gizli-parola-123')
        self.assertEqual(outsider.get(reverse('admin:index')).status_code, 302)
        self.assertRedirects(outsider.get(reverse('kasa')), '/', fetch_redirect_response=False)


class LanguageTests(TestCase):
    def english(self):
        return self.client_class(HTTP_ACCEPT_LANGUAGE='en-US,en;q=0.9')

    def test_turkish_is_the_default(self):
        response = self.client.get('/')
        self.assertContains(response, 'Demoyu başlat')
        self.assertContains(response, '<html lang="tr">')

    def test_browser_language_selects_english(self):
        response = self.english().get('/')
        self.assertContains(response, 'Start demo')
        self.assertContains(response, '<html lang="en">')
        self.assertNotContains(response, 'Demoyu başlat')

    def test_unsupported_language_falls_back_to_turkish(self):
        response = self.client_class(HTTP_ACCEPT_LANGUAGE='de-DE,de;q=0.9').get('/')
        self.assertContains(response, 'Demoyu başlat')

    def test_switcher_overrides_browser_language(self):
        client = self.english()
        response = client.post(reverse('set_language'), {'language': 'tr', 'next': '/'})
        self.assertRedirects(response, '/', fetch_redirect_response=False)
        self.assertContains(client.get('/'), 'Demoyu başlat')

    def test_sample_data_follows_the_language_at_start(self):
        client = self.english()
        client.post(reverse('demo-start'))
        workspace = Workspace.objects.get()
        self.assertEqual(workspace.language, 'en')
        names = set(Category.objects.filter(workspace=workspace).values_list('name', flat=True))
        self.assertIn('Rent', names)
        self.assertNotIn('Kira', names)
        self.assertTrue(Transaction.objects.filter(workspace=workspace, description='Retail sale').exists())

    def test_every_report_renders_in_english_without_turkish_labels(self):
        client = self.english()
        client.post(reverse('demo-start'))
        for name in REPORT_URLS:
            for query in ['', '?ay=0']:
                with self.subTest(page=name, query=query):
                    response = client.get(reverse(name) + query)
                    self.assertEqual(response.status_code, 200)
                    for turkish in ['Günlük Kasa', 'Giderler', 'Toplam', 'Demoyu sıfırla', 'Aralık', 'Kira']:
                        self.assertNotContains(response, turkish)
        self.assertContains(client.get(reverse('kasa')), 'Daily Cash')
        self.assertContains(client.get(reverse('admin:index')), 'Income / expense entries')

    def test_language_does_not_change_the_numbers(self):
        turkish = services.create_workspace(today=TODAY, language='tr')
        english = services.create_workspace(today=TODAY, language='en')
        self.assertEqual(rows_in(turkish), rows_in(english))
        totals = [Transaction.objects.filter(workspace=ws).aggregate(t=Sum('amount'))['t'] for ws in (turkish, english)]
        self.assertEqual(totals[0], totals[1])

    def test_switching_language_offers_a_reset_and_reset_regenerates(self):
        self.client.post(reverse('demo-start'))
        self.assertNotContains(self.client.get(reverse('kasa')), 'flash-action')
        self.client.post(reverse('set_language'), {'language': 'en', 'next': '/kasa'})
        self.assertContains(self.client.get(reverse('kasa')), 'flash-action')
        self.client.post(reverse('demo-reset'))
        workspace = Workspace.objects.get()
        self.assertEqual(workspace.language, 'en')
        self.assertTrue(Category.objects.filter(workspace=workspace, name='Rent').exists())
        self.assertNotContains(self.client.get(reverse('kasa')), 'flash-action')

    def test_number_format_follows_language(self):
        from django.utils import translation
        with translation.override('en'):
            self.assertEqual(fmt.tl(1234567.5), '₺1,234,568')
            self.assertEqual(fmt.tl2(-1234.5), '−₺1,234.50')
            self.assertEqual(fmt.pct(12.34), '12.3%')
            self.assertEqual(fmt.hm(135), '2 h 15 min')
            self.assertEqual(fmt.hours(450), '7.5')
        with translation.override('tr'):
            self.assertEqual(fmt.tl(1234567.5), '1.234.568 ₺')
            self.assertEqual(fmt.pct(12.34), '%12,3')
