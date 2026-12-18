"""Türkçe kaynak metinlerin İngilizce karşılıkları.

Çevirileri güncellemek için:
    python manage.py makemessages -l en -i .venv --no-location
    python tools/translations_en.py     # locale/en/.../django.po dosyasını doldurur ve .mo üretir
Çevirisi eksik metin kalırsa betik hata verir.
"""
import pathlib
import sys

import polib

EN = {
    # Kabuk ve karşılama
    'Ön Muhasebe Demo': 'Bookkeeping Demo',
    'Ön Muhasebe': 'Bookkeeping',
    'Ön Muhasebe · Veri Girişi': 'Bookkeeping · Data entry',
    'Kayıtlar': 'Records',
    'Demo çalışma alanları': 'Demo workspaces',
    'Raporlar': 'Reports',
    'Dil': 'Language',
    'Günlük Kasa': 'Daily Cash',
    'Gelirler': 'Income',
    'Giderler': 'Expenses',
    'Bordro': 'Payroll',
    'Projeler': 'Projects',
    'Veri girişi': 'Data entry',
    'Demoyu sıfırla': 'Reset demo',
    'Demoyu başlat': 'Start demo',
    'Çıkış yap ve verimi sil': 'Sign out and delete my data',
    'Bu veriler yalnızca size ait. %(n)s dakika işlem yapılmazsa silinir.':
        'This data is yours alone. It is deleted after %(n)s minutes of inactivity.',
    'Yıl': 'Year',
    'Dönem': 'Period',
    'Yılın tamamı': 'Whole year',
    'Göster': 'Show',
    'Demo verisi başlangıç haline döndürüldü.': 'The demo data was restored to its starting state.',
    'Örnek veriler başka bir dilde üretilmişti. Kategori adlarını ve açıklamaları bu dilde görmek için demoyu '
    'sıfırlayın; yaptığınız değişiklikler silinir.':
        'The sample data was generated in another language. Reset the demo to see category names and '
        'descriptions in this language; your changes will be lost.',
    'Küçük işletmeler için gelir-gider, kasa, bordro ve proje takibi. Django ile yazılmış, herkesin kendi '
    'verisiyle deneyebildiği demo.':
        'Income and expenses, cash, payroll and project tracking for small businesses. A Django demo '
        'everyone can try with their own data.',
    'Küçük bir işletmenin gelir-gider, günlük kasa, bordro ve proje takibi. Tek tıkla, 12 aylık örnek veriyle '
    'dolu, yalnızca size ait bir çalışma alanı açılır.':
        "A small business's income and expenses, daily cash, payroll and project tracking. One click opens "
        'a workspace of your own, filled with 12 months of sample data.',
    'Kayıt gerekmez.': 'No sign-up.',
    'Parola ya da e-posta istenmez.': 'No password or e-mail is asked for.',
    'Veriniz yalıtılmıştır.': 'Your data is isolated.',
    'Eklediğiniz, değiştirdiğiniz ya da sildiğiniz hiçbir şeyi başka ziyaretçi görmez.':
        'Nothing you add, change or delete is visible to any other visitor.',
    'Kalıcı değildir.': 'Nothing is kept.',
    'Çıkış yaptığınızda ya da %(n)s dakika işlem yapmadığınızda veriniz silinir.':
        'Your data is deleted when you sign out or after %(n)s minutes of inactivity.',
    'Bütün isimler, firmalar ve tutarlar kurgusaldır.': 'All names, companies and amounts are fictional.',

    # Kasa
    'Gelir': 'Income',
    'Gider': 'Expense',
    'Net': 'Net',
    'Kâr marjı': 'Profit margin',
    'net / gelir': 'net / income',
    'Gelir ve gider': 'Income and expenses',
    'Döneme göre gelir ve gider; değerler aşağıdaki tabloda': 'Income and expenses over the period; values are in the table below',
    'Kümülatif bakiye': 'Running balance',
    'Dönem içi kümülatif bakiye; değerler aşağıdaki tabloda': 'Running balance over the period; values are in the table below',
    'Aylık özet': 'Monthly summary',
    'Günlük özet': 'Daily summary',
    'Ay': 'Month',
    'Tarih': 'Date',
    'Bakiye': 'Balance',
    'Toplam': 'Total',
    'Bu dönem henüz başlamadı.': 'This period has not started yet.',
    'önceki döneme göre': 'vs. previous period',
    'önceki dönem verisi yok': 'no data for the previous period',
    'geçen ayın aynı günlerine göre': 'vs. same days last month',
    'geçen yılın aynı dönemine göre': 'vs. same period last year',

    # Gelir / gider
    'Toplam gelir': 'Total income',
    'Toplam gider': 'Total expenses',
    'Önceki dönem': 'Previous period',
    'En büyük kategori': 'Largest category',
    'Kategori dağılımı': 'By category',
    'Bu dönemde kayıt yok.': 'No entries in this period.',
    'Son kayıtlar': 'Recent entries',
    'Kayıt ekle': 'Add entry',
    'Ay × kategori': 'Month × category',
    'Gün × kategori': 'Day × category',
    'Hücre ne kadar koyuysa tutar o kadar büyük.': 'The darker the cell, the larger the amount.',
    'Pay': 'Share',

    # Projeler
    'Açık işlerin tutarı': 'Open pipeline',
    'teslim edilmemiş projeler': 'projects not yet delivered',
    'Teslim edilen': 'Delivered',
    'Proje sayısı': 'Projects',
    'Proje ekle': 'Add project',
    'Teslim': 'Delivered',
    'Başlangıç': 'Started',
    'Teklif': 'Offer',
    'Görüşme': 'Meeting',
    'Bu aşamada proje yok.': 'No projects at this stage.',
    'Ön görüşme': 'First meeting',
    'Teklif verildi': 'Offer sent',
    'Devam ediyor': 'In progress',
    'Teslim edildi': 'Delivered',

    # Bordro
    'Hak edilen toplam': 'Total earned',
    'maaş + mesai + prim − kesinti': 'salary + overtime + bonus − deductions',
    'Verilen avans': 'Advances paid',
    'Ödenecek net': 'Net payable',
    'Aylara göre ödenecek net': 'Net payable by month',
    'Aylara göre ödenecek net tutar; değerler aşağıdaki tabloda': 'Net payable by month; values are in the table below',
    'Maaş': 'Salary',
    'Kesinti': 'Deductions',
    'Mesai': 'Overtime',
    'Prim': 'Bonus',
    'Hak edilen': 'Earned',
    'Ödenecek': 'Payable',
    'Personel bazında': 'By employee',
    'Personel sayısı': 'Headcount',
    'Giriş-çıkış ekle': 'Add attendance',
    'Avans ekle': 'Add advance',
    'Çalışma': 'Attendance',
    'Fazla mesai': 'Overtime',
    'Mesai ücreti': 'Overtime pay',
    'Takip edilmiyor': 'Not tracked',
    'saat': 'hours',
    'gün': 'days',
    'sa': 'h',
    '%(n)s gün yok': '%(n)s absent',
    '%(n)s sa': '%(n)s h',
    '%(n)s dk': '%(n)s min',
    'Bu dönemde bordroya giren personel yok.': 'No employees on the payroll in this period.',
    'Hafta içi 8, cumartesi 5 saat beklenir. Fazla mesai yüzde 50 zamlı ödenir; gelinmeyen gün ve eksik süre '
    'maaştan düşülür. İçinde bulunulan ayda yalnızca bugüne kadarki günler hesaba katılır.':
        'Eight hours are expected on weekdays and five on Saturdays. Overtime is paid at time and a half; '
        'absent days and short hours are deducted from salary. In the current month only the days up to today count.',

    # Modeller ve admin
    'Personel ve bordro': 'Employees and payroll',
    'Gelir, gider ve projeler': 'Income, expenses and projects',
    'İsim': 'Name',
    'Aylık maaş': 'Monthly salary',
    'Yönetici': 'Manager',
    'Yöneticiler için giriş-çıkış takibi yapılmaz.': 'Attendance is not tracked for managers.',
    'İlk gün': 'First day',
    'Son gün': 'Last day',
    'Personel': 'Employee',
    'Personeller': 'Employees',
    'Tutar': 'Amount',
    'Bankadan ödendi': 'Paid by bank transfer',
    'Açıklama': 'Description',
    'Avans': 'Advance',
    'Avanslar': 'Advances',
    'Performans primi': 'Performance bonus',
    'Performans primleri': 'Performance bonuses',
    'Gün': 'Day',
    'Giriş saati': 'Clock-in',
    'Çıkış saati': 'Clock-out',
    'Giriş-çıkış kaydı': 'Attendance record',
    'Giriş-çıkış kayıtları': 'Attendance records',
    'Tür': 'Type',
    'Aşamalar': 'Stages',
    'Projenin aşaması, doldurulan en ileri tarihe göre belirlenir.': "A project's stage follows the latest date that is filled in.",
    'Aşama': 'Stage',
    'Ad': 'Name',
    'Renk': 'Colour',
    'Renk #rrggbb biçiminde olmalı.': 'Colour must be in #rrggbb form.',
    'Grafiklerde kullanılır (#rrggbb).': 'Used in charts (#rrggbb).',
    'Sıra': 'Order',
    'Sistem kategorisi': 'System category',
    'Kategori': 'Category',
    'Kategoriler': 'Categories',
    'Gelir / gider kaydı': 'Income / expense entry',
    'Gelir / gider kayıtları': 'Income / expense entries',
    'Firma': 'Company',
    'Şehir': 'City',
    'Ön görüşme tarihi': 'First meeting date',
    'Teklif tarihi': 'Offer date',
    'İşi alma tarihi': 'Start date',
    'Teslim tarihi': 'Delivery date',
    'KDV dahil toplam tutar': 'Total incl. VAT',
    'Yetkili kişi': 'Contact person',
    'Değerlendirme': 'Notes',

    # Örnek veri
    'Kira': 'Rent',
    'Faturalar': 'Utilities',
    'Maaşlar': 'Salaries',
    'Vergi & SGK': 'Taxes & Social Security',
    'Ulaşım & Yakıt': 'Transport & Fuel',
    'Pazarlama': 'Marketing',
    'Ofis & Sarf': 'Office & Supplies',
    'Personel Avansı': 'Staff Advances',
    'Diğer': 'Other',
    'Ürün Satışı': 'Product Sales',
    'Hizmet': 'Services',
    'Servis & Bakım': 'Repair & Maintenance',
    'Proje': 'Projects',
    'Showroom tabela ve iç mekân yönlendirme': 'Showroom signage and indoor wayfinding',
    'Depo barkod altyapısı kurulumu': 'Warehouse barcode infrastructure',
    'Resepsiyon ve kat bilgilendirme ekranları': 'Reception and floor information screens',
    'Kasa ve stok yazılımı yenileme': 'Point-of-sale and stock software upgrade',
    'Üretim hattı etiketleme sistemi': 'Production line labelling system',
    '24 derslik projeksiyon kurulumu': 'Projector installation for 24 classrooms',
    'Menü panoları ve cephe tabelası': 'Menu boards and storefront sign',
    'Servis randevu ekranları': 'Service appointment screens',
    'Şantiye yönlendirme ve iş güvenliği levhaları': 'Site wayfinding and safety signs',
    'Mağaza içi raf etiketleri': 'In-store shelf labels',
    'Hasta çağrı sistemi': 'Patient call system',
    'Üyelik kartı ve turnike entegrasyonu': 'Membership card and turnstile integration',
    'Hafta sonu teslimatı': 'Weekend delivery',
    'Ofis ve atölye kirası': 'Office and workshop rent',
    'Elektrik faturası': 'Electricity bill',
    'Su faturası': 'Water bill',
    'Doğal gaz faturası': 'Gas bill',
    'İnternet ve telefon': 'Internet and phone',
    'Maaş ödemeleri': 'Salary payments',
    'SGK primleri': 'Social security contributions',
    'KDV': 'VAT',
    'Muhtasar': 'Withholding tax',
    'Yakıt': 'Fuel',
    'Otoyol ve köprü': 'Tolls',
    'Kargo': 'Courier',
    'Nakliye': 'Freight',
    'Dijital reklam': 'Online advertising',
    'Broşür baskısı': 'Brochure printing',
    'Fuar katılımı': 'Trade fair',
    'Sosyal medya ajansı': 'Social media agency',
    'Kırtasiye': 'Stationery',
    'Temizlik malzemesi': 'Cleaning supplies',
    'Mutfak alışverişi': 'Kitchen supplies',
    'Toner ve kâğıt': 'Toner and paper',
    'Küçük demirbaş': 'Small equipment',
    'Banka masrafı': 'Bank charges',
    'Mali müşavir': 'Accountant fee',
    'Sigorta taksiti': 'Insurance instalment',
    'Aidat': 'Membership dues',
    'Perakende satış': 'Retail sale',
    'Kurulum ve danışmanlık': 'Installation and consulting',
    'Teknik servis': 'Technical service',
    'Proje hakediş ödemesi': 'Project milestone payment',
    'Hurda ve ikinci el satışı': 'Scrap and second-hand sale',
    'Satış hedefi': 'Sales target',
    'Proje teslimi': 'Project delivery',
    'Müşteri memnuniyeti': 'Customer satisfaction',
    'Zamanında teslim edildi.': 'Delivered on time.',
}


def main():
    root = pathlib.Path(__file__).resolve().parent.parent
    path = root / 'locale' / 'en' / 'LC_MESSAGES' / 'django.po'
    po = polib.pofile(str(path))
    missing = []
    for entry in po:
        if entry.obsolete:
            continue
        if entry.msgid in EN:
            entry.msgstr = EN[entry.msgid]
            entry.flags = [flag for flag in entry.flags if flag != 'fuzzy']
        else:
            missing.append(entry.msgid)
    unused = sorted(set(EN) - {entry.msgid for entry in po})
    po.metadata_is_fuzzy = False
    po.metadata.update({'Language': 'en', 'Content-Type': 'text/plain; charset=UTF-8',
                        'Plural-Forms': 'nplurals=2; plural=(n != 1);'})
    po.save(str(path))
    po.save_as_mofile(str(path.with_suffix('.mo')))
    print(f'{len(po) - len(missing)} / {len(po)} metin çevrildi.')
    if unused:
        print('Artık kullanılmayan çeviriler:', *unused, sep='\n  ')
    if missing:
        print('Çevirisi eksik metinler:', *missing, sep='\n  ')
        sys.exit(1)


if __name__ == '__main__':
    main()
