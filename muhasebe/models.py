from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from demo.models import WorkspaceModel


class Category(WorkspaceModel):
    EXPENSE = 'expense'
    INCOME = 'income'
    KIND_CHOICES = [(EXPENSE, _('Gider')), (INCOME, _('Gelir'))]

    kind = models.CharField(_('Tür'), max_length=10, choices=KIND_CHOICES)
    name = models.CharField(_('Ad'), max_length=60)
    color = models.CharField(_('Renk'), max_length=7, default='#8a8f98',
                             validators=[RegexValidator(r'^#[0-9a-fA-F]{6}$', _('Renk #rrggbb biçiminde olmalı.'))],
                             help_text=_('Grafiklerde kullanılır (#rrggbb).'))
    order = models.PositiveSmallIntegerField(_('Sıra'), default=0)
    # Sistem kategorileri başka bir kaynaktan beslenir (ör. personel avansları) ve elle kayıt almaz.
    is_system = models.BooleanField(_('Sistem kategorisi'), default=False, editable=False)

    class Meta:
        verbose_name = _('Kategori')
        verbose_name_plural = _('Kategoriler')
        ordering = ['kind', 'order', 'id']

    def __str__(self):
        return self.name


class Transaction(WorkspaceModel):
    date = models.DateField(_('Tarih'), default=timezone.localdate)
    # RESTRICT: kullanılan kategori tek başına silinemez, ama çalışma alanı silinirken birlikte silinebilir.
    category = models.ForeignKey(Category, verbose_name=_('Kategori'), on_delete=models.RESTRICT,
                                 related_name='transactions')
    amount = models.DecimalField(_('Tutar'), max_digits=12, decimal_places=2)
    description = models.CharField(_('Açıklama'), max_length=200, blank=True)

    class Meta:
        verbose_name = _('Gelir / gider kaydı')
        verbose_name_plural = _('Gelir / gider kayıtları')
        ordering = ['-date', '-id']
        indexes = [models.Index(fields=['workspace', 'date'])]

    def __str__(self):
        return f'{self.date:%d.%m.%Y} · {self.category} · {self.amount}'


class Plan(WorkspaceModel):
    MEETING, OFFER, ACTIVE, DELIVERED = 'meeting', 'offer', 'active', 'delivered'
    STAGES = [
        (MEETING, _('Ön görüşme')),
        (OFFER, _('Teklif verildi')),
        (ACTIVE, _('Devam ediyor')),
        (DELIVERED, _('Teslim edildi')),
    ]

    company = models.CharField(_('Firma'), max_length=200)
    city = models.CharField(_('Şehir'), blank=True, max_length=100)
    description = models.TextField(_('Açıklama'), blank=True)
    date_first_meeting = models.DateField(_('Ön görüşme tarihi'), blank=True, null=True, default=timezone.localdate)
    date_offering = models.DateField(_('Teklif tarihi'), blank=True, null=True)
    date_start = models.DateField(_('İşi alma tarihi'), blank=True, null=True)
    date_submit = models.DateField(_('Teslim tarihi'), blank=True, null=True)
    total_price = models.DecimalField(_('KDV dahil toplam tutar'), default=0, max_digits=12, decimal_places=2)
    authorized_person = models.CharField(_('Yetkili kişi'), blank=True, max_length=200)
    notes = models.TextField(_('Değerlendirme'), blank=True)

    class Meta:
        verbose_name = _('Proje')
        verbose_name_plural = _('Projeler')
        ordering = ['-id']

    def __str__(self):
        return self.company

    @property
    def stage(self):
        """Aşama, doldurulmuş en ileri tarihten türetilir; ayrı bir alan tutulmaz."""
        if self.date_submit:
            return self.DELIVERED
        if self.date_start:
            return self.ACTIVE
        if self.date_offering:
            return self.OFFER
        return self.MEETING
