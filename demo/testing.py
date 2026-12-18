"""Testler için yardımcılar."""
import itertools

from django.contrib.auth import get_user_model

from .models import Workspace

_counter = itertools.count(1)


def make_workspace():
    """Veri üretmeden boş bir çalışma alanı açar."""
    user = get_user_model().objects.create(username=f'test-{next(_counter)}', is_staff=True)
    return Workspace.objects.create(user=user)
