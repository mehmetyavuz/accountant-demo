"""Demo verisi üreteci.

Her çalışma alanı aynı sabit tohumla, bugüne göre konumlanmış 12 aylık bir veri
seti alır. Veriyi bir şablondan kopyalamak yerine üretmek, kimlik eşleme adımını
ortadan kaldırır ve tarihlerin her girişte güncel olmasını sağlar.

Bütün isimler ve firmalar kurgusaldır.

Kategori adları ve açıklamalar, demonun başlatıldığı dilde üretilir: metinler
burada `_()` ile yalnızca işaretlenir, `seed_workspace` içinde çevrilir.
"""
import calendar
import datetime
import math
import random
from decimal import Decimal

from django.utils import translation
from django.utils.translation import gettext
from django.utils.translation import gettext_noop as _

from muhasebe.models import Category, Plan, Transaction
from Personel.models import Avans, GirisCikis, Performans, Personel

SEED = 20260101
MONTHS_BACK = 12

EXPENSE_CATEGORIES = [
    # (anahtar, ad, renk, sistem mi)
    # Renkler sabit sirali, renk korlugune gore dogrulanmis bir kategorik paletten gelir;
    # "Diger" notr gridir.
    ('rent', _('Kira'), '#257de0', False),
    ('utilities', _('Faturalar'), '#f47230', False),
    ('salaries', _('Maaşlar'), '#00b894', False),
    ('tax', _('Vergi & SGK'), '#f2a600', False),
    ('transport', _('Ulaşım & Yakıt'), '#ee7fac', False),
    ('marketing', _('Pazarlama'), '#008a17', False),
    ('office', _('Ofis & Sarf'), '#6a4ce2', False),
    ('advances', _('Personel Avansı'), '#ec4647', True),
    ('other', _('Diğer'), '#8a8f98', False),
]
INCOME_CATEGORIES = [
    ('product', _('Ürün Satışı'), '#257de0', False),
    ('service', _('Hizmet'), '#f47230', False),
    ('repair', _('Servis & Bakım'), '#00b894', False),
    ('project', _('Proje'), '#f2a600', False),
    ('other', _('Diğer'), '#8a8f98', False),
]

STAFF = [
    # (isim, maaş, yönetici mi, kaç ay önce başladı)
    ('Ayşe Demir', 140000, True, 60),
    ('Mert Kaya', 62000, False, 40),
    ('Zeynep Arslan', 55000, False, 22),
    ('Can Yıldız', 48000, False, 5),
]

PLANS = [
    # (firma, şehir, yetkili, açıklama, tutar, aşama)
    ('Atlas Mobilya', 'Bursa', 'Kerem Aksoy', _('Showroom tabela ve iç mekân yönlendirme'), 185000, 'delivered'),
    ('Poyraz Lojistik', 'İzmir', 'Selin Öztürk', _('Depo barkod altyapısı kurulumu'), 420000, 'delivered'),
    ('Mavi Kıyı Otel', 'Antalya', 'Burak Şahin', _('Resepsiyon ve kat bilgilendirme ekranları'), 310000, 'delivered'),
    ('Güneş Eczanesi', 'Ankara', 'Elif Koç', _('Kasa ve stok yazılımı yenileme'), 96000, 'active'),
    ('Dere Tekstil', 'Denizli', 'Hakan Polat', _('Üretim hattı etiketleme sistemi'), 540000, 'active'),
    ('Çınar Koleji', 'İstanbul', 'Deniz Aydın', _('24 derslik projeksiyon kurulumu'), 275000, 'active'),
    ('Bahar Kafe', 'Eskişehir', 'Ece Güler', _('Menü panoları ve cephe tabelası'), 68000, 'offer'),
    ('Yıldız Otomotiv', 'Kocaeli', 'Onur Çelik', _('Servis randevu ekranları'), 150000, 'offer'),
    ('Tuna İnşaat', 'İstanbul', 'Gökhan Erdem', _('Şantiye yönlendirme ve iş güvenliği levhaları'), 230000, 'offer'),
    ('Lale Kırtasiye', 'Konya', 'Aslı Turan', _('Mağaza içi raf etiketleri'), 42000, 'meeting'),
    ('Ege Sağlık Polikliniği', 'İzmir', 'Dr. Cem Yavaş', _('Hasta çağrı sistemi'), 198000, 'meeting'),
    ('Sarp Spor Salonu', 'Trabzon', 'Tolga Bulut', _('Üyelik kartı ve turnike entegrasyonu'), 124000, 'meeting'),
]


def _month_start(day, months_back):
    index = day.year * 12 + day.month - 1 - months_back
    return datetime.date(index // 12, index % 12 + 1, 1)


def _months(start, today):
    current = start
    while current <= today:
        yield current
        current = _month_start(current, -1)


def _round(value, step=50):
    return Decimal(int(round(value / step) * step))


def seed_workspace(workspace, today=None, language=None):
    language = language or translation.get_language() or 'tr'
    with translation.override(language):
        _seed(workspace, today or datetime.date.today())
    if workspace.language != language:
        workspace.language = language
        workspace.save(update_fields=['language'])


def _seed(workspace, today):
    rng = random.Random(SEED)
    start = _month_start(today, MONTHS_BACK)

    def make_categories(kind, definitions):
        created = Category.objects.bulk_create([
            Category(workspace=workspace, kind=kind, name=gettext(name), color=color, order=order, is_system=is_system)
            for order, (_key, name, color, is_system) in enumerate(definitions)
        ])
        return {definition[0]: category for definition, category in zip(definitions, created)}

    expense = make_categories(Category.EXPENSE, EXPENSE_CATEGORIES)
    income = make_categories(Category.INCOME, INCOME_CATEGORIES)

    people = Personel.objects.bulk_create([
        Personel(workspace=workspace, name=name, salary=salary, is_manager=is_manager,
                 start_date=_month_start(today, months_ago))
        for name, salary, is_manager, months_ago in STAFF
    ])
    staff = [p for p in people if not p.is_manager]

    # --- Giriş-çıkış -------------------------------------------------------
    attendance = []
    for person in staff:
        day = max(start, person.start_date)
        while day <= today:
            weekday = day.weekday()
            if weekday == 6:
                if rng.random() < 0.02:
                    attendance.append(GirisCikis(workspace=workspace, personel=person, gun=day,
                                                 giris_saati=datetime.time(10, 0), cikis_saati=datetime.time(15, 0),
                                                 aciklama=gettext('Hafta sonu teslimatı')))
            elif rng.random() > 0.03:
                arrive = 9 * 60 + rng.choice([-10, -5, 0, 0, 0, 0, 5, 10])
                leave = (15 if weekday == 5 else 18) * 60
                roll = rng.random()
                if roll < 0.12:
                    leave += rng.choice([30, 45, 60, 90, 120])
                elif roll < 0.20:
                    leave -= rng.choice([15, 30, 45, 60])
                attendance.append(GirisCikis(workspace=workspace, personel=person, gun=day,
                                             giris_saati=datetime.time(arrive // 60, arrive % 60),
                                             cikis_saati=datetime.time(leave // 60, leave % 60)))
            day += datetime.timedelta(days=1)
    GirisCikis.objects.bulk_create(attendance)

    # --- Aylık kalemler ----------------------------------------------------
    transactions, advances, bonuses = [], [], []

    def add(category, day, amount, description):
        if start <= day <= today:
            transactions.append(Transaction(workspace=workspace, category=category, date=day,
                                            amount=Decimal(amount), description=gettext(description)))

    previous_advances = Decimal(0)
    for index, month in enumerate(_months(start, today)):
        def on(day_of_month, month=month):
            return month.replace(day=day_of_month)

        # Mevsimsellik: yaz aylarında satışlar artar, kışın ısınma gideri yükselir.
        season = 1 + 0.15 * math.sin((month.month - 4) / 12 * 2 * math.pi)
        winter = 1 + 0.9 * math.cos((month.month - 1) / 12 * 2 * math.pi)
        noise = rng.uniform(0.88, 1.12)

        add(expense['rent'], on(1), 85000, _('Ofis ve atölye kirası'))
        add(expense['utilities'], on(12), _round(11000 * rng.uniform(0.85, 1.25)), _('Elektrik faturası'))
        add(expense['utilities'], on(15), _round(2100 * rng.uniform(0.8, 1.3)), _('Su faturası'))
        add(expense['utilities'], on(18), _round(1500 + 8000 * max(winter - 0.6, 0)), _('Doğal gaz faturası'))
        add(expense['utilities'], on(20), 1850, _('İnternet ve telefon'))

        active = [p for p in people if p.start_date <= month]
        if index:
            payroll = sum((p.salary for p in active), Decimal(0)) - previous_advances
            add(expense['salaries'], on(5), payroll, _('Maaş ödemeleri'))
        add(expense['tax'], on(26), _round(21000 * len(active) * rng.uniform(0.97, 1.03)), _('SGK primleri'))
        add(expense['tax'], on(26), _round(70000 * noise * season), _('KDV'))
        add(expense['tax'], on(26), _round(24000 * rng.uniform(0.9, 1.1)), _('Muhtasar'))

        for _n in range(rng.randint(6, 10)):
            label = rng.choice([_('Yakıt'), _('Yakıt'), _('Otoyol ve köprü'), _('Kargo'), _('Nakliye')])
            add(expense['transport'], on(rng.randint(1, 28)), _round(rng.uniform(900, 4200)), label)
        for _n in range(rng.randint(2, 4)):
            label = rng.choice([_('Dijital reklam'), _('Broşür baskısı'), _('Fuar katılımı'), _('Sosyal medya ajansı')])
            add(expense['marketing'], on(rng.randint(1, 28)), _round(rng.uniform(5000, 22000), 500), label)
        for _n in range(rng.randint(5, 9)):
            label = rng.choice([_('Kırtasiye'), _('Temizlik malzemesi'), _('Mutfak alışverişi'), _('Toner ve kâğıt'),
                                _('Küçük demirbaş')])
            add(expense['office'], on(rng.randint(1, 28)), _round(rng.uniform(400, 5500)), label)
        for _n in range(rng.randint(1, 3)):
            label = rng.choice([_('Banka masrafı'), _('Mali müşavir'), _('Sigorta taksiti'), _('Aidat')])
            add(expense['other'], on(rng.randint(1, 28)), _round(rng.uniform(900, 7500)), label)

        # Gelirler: pazar hariç her gün.
        for day_of_month in range(1, calendar.monthrange(month.year, month.month)[1] + 1):
            day = on(day_of_month)
            if day.weekday() == 6:
                continue
            for _n in range(rng.randint(1, 2)):
                add(income['product'], day, _round(rng.uniform(5000, 24000) * season * noise), _('Perakende satış'))
            if rng.random() < 0.40:
                add(income['service'], day, _round(rng.uniform(6000, 22000) * noise), _('Kurulum ve danışmanlık'))
            if rng.random() < 0.50:
                add(income['repair'], day, _round(rng.uniform(1500, 7500)), _('Teknik servis'))
        for _n in range(rng.randint(0, 2)):
            add(income['project'], on(rng.randint(3, 27)), _round(rng.uniform(70000, 190000) * noise, 1000),
                _('Proje hakediş ödemesi'))
        if rng.random() < 0.3:
            add(income['other'], on(rng.randint(1, 28)), _round(rng.uniform(2000, 9000)), _('Hurda ve ikinci el satışı'))

        # Avans ve primler.
        previous_advances = Decimal(0)
        for person in active:
            if person.is_manager:
                chance, low, high = 0.25, 15000, 30000
            else:
                chance, low, high = 0.60, 3000, 12000
            if rng.random() < chance:
                day = on(rng.randint(10, 20))
                amount = _round(rng.uniform(low, high), 500)
                if day <= today:
                    advances.append(Avans(workspace=workspace, personel=person, tarih=day, avans=amount,
                                          bankadan_mi=rng.random() < 0.7))
                    previous_advances += amount
            if not person.is_manager and rng.random() < 0.35:
                day = on(rng.randint(20, 27))
                if day <= today:
                    bonuses.append(Performans(workspace=workspace, personel=person, tarih=day,
                                              performans=_round(rng.uniform(2000, 8000), 500),
                                              aciklama=gettext(rng.choice([_('Satış hedefi'), _('Proje teslimi'), _('Müşteri memnuniyeti')]))))

    Transaction.objects.bulk_create(transactions)
    Avans.objects.bulk_create(advances)
    Performans.objects.bulk_create(bonuses)

    # --- Projeler ----------------------------------------------------------
    plans = []
    for offset, (company, city, person, description, price, stage) in enumerate(PLANS):
        meeting = today - datetime.timedelta(days=260 - offset * 21)
        plan = Plan(workspace=workspace, company=company, city=city, authorized_person=person,
                    description=gettext(description), total_price=price, date_first_meeting=meeting)
        if stage in ('offer', 'active', 'delivered'):
            plan.date_offering = meeting + datetime.timedelta(days=9)
        if stage in ('active', 'delivered'):
            plan.date_start = meeting + datetime.timedelta(days=24)
        if stage == 'delivered':
            plan.date_submit = meeting + datetime.timedelta(days=75)
            plan.notes = gettext('Zamanında teslim edildi.')
        plans.append(plan)
    Plan.objects.bulk_create(plans)
