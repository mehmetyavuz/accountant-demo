from django.urls import include, path

from demo import views as demo_views
from demo.admin import admin_site
from muhasebe import views as finance_views
from Personel import views as personnel_views

urlpatterns = [
    path('', demo_views.landing, name='landing'),
    path('demo/baslat', demo_views.start, name='demo-start'),
    path('demo/sifirla', demo_views.reset, name='demo-reset'),
    path('demo/cikis', demo_views.end, name='demo-end'),

    path('kasa', finance_views.cash, name='kasa'),
    path('gelirler', finance_views.income, name='gelirler'),
    path('giderler', finance_views.expenses, name='giderler'),
    path('bordro', personnel_views.payroll_view, name='bordro'),
    path('projeler', finance_views.plans, name='projeler'),

    path('i18n/', include('django.conf.urls.i18n')),
    path('admin/', admin_site.urls),
]
