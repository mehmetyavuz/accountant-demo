from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from demo.models import WorkspaceModel


class Personel(WorkspaceModel):
    name = models.CharField(_('İsim'), max_length=120)
    salary = models.DecimalField(_('Aylık maaş'), max_digits=10, decimal_places=2, default=0)
    is_manager = models.BooleanField(_('Yönetici'), default=False,
                                     help_text=_('Yöneticiler için giriş-çıkış takibi yapılmaz.'))
    start_date = models.DateField(_('İlk gün'), default=timezone.localdate)
    end_date = models.DateField(_('Son gün'), null=True, blank=True)

    class Meta:
        verbose_name = _('Personel')
        verbose_name_plural = _('Personeller')
        ordering = ['is_manager', 'name']

    def __str__(self):
        return self.name


class Avans(WorkspaceModel):
    personel = models.ForeignKey(Personel, on_delete=models.CASCADE, verbose_name=_('Personel'))
    avans = models.DecimalField(_('Tutar'), max_digits=10, decimal_places=2)
    bankadan_mi = models.BooleanField(_('Bankadan ödendi'), default=True)
    tarih = models.DateField(_('Tarih'), default=timezone.localdate)
    aciklama = models.CharField(_('Açıklama'), max_length=200, blank=True)

    class Meta:
        verbose_name = _('Avans')
        verbose_name_plural = _('Avanslar')
        ordering = ['-tarih', '-id']

    def __str__(self):
        return f'{self.personel} · {self.avans}'


class Performans(WorkspaceModel):
    personel = models.ForeignKey(Personel, on_delete=models.CASCADE, verbose_name=_('Personel'))
    performans = models.DecimalField(_('Tutar'), max_digits=10, decimal_places=2)
    tarih = models.DateField(_('Tarih'), default=timezone.localdate)
    aciklama = models.CharField(_('Açıklama'), max_length=200, blank=True)

    class Meta:
        verbose_name = _('Performans primi')
        verbose_name_plural = _('Performans primleri')
        ordering = ['-tarih', '-id']

    def __str__(self):
        return f'{self.personel} · {self.performans}'


class GirisCikis(WorkspaceModel):
    personel = models.ForeignKey(Personel, on_delete=models.CASCADE, verbose_name=_('Personel'))
    gun = models.DateField(_('Gün'), default=timezone.localdate)
    giris_saati = models.TimeField(_('Giriş saati'))
    cikis_saati = models.TimeField(_('Çıkış saati'))
    aciklama = models.CharField(_('Açıklama'), max_length=200, blank=True)

    class Meta:
        verbose_name = _('Giriş-çıkış kaydı')
        verbose_name_plural = _('Giriş-çıkış kayıtları')
        ordering = ['-gun', 'personel']
        constraints = [
            models.UniqueConstraint(fields=['personel', 'gun'], name='bir_personel_gunde_tek_kayit'),
        ]

    def __str__(self):
        return f'{self.personel} · {self.gun:%d.%m.%Y}'
