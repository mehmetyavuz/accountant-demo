from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils.translation import get_language
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from . import services
from .decorators import workspace_required


def landing(request):
    if request.workspace is not None:
        return redirect('kasa')
    return render(request, 'landing.html')


@require_POST
def start(request):
    if request.workspace is None:
        services.start_demo(request)
    return redirect('kasa')


@require_POST
@workspace_required
def reset(request):
    services.reset_workspace(request.workspace, language=get_language())
    messages.success(request, _('Demo verisi başlangıç haline döndürüldü.'))
    return redirect('kasa')


@require_POST
def end(request):
    services.end_demo(request)
    return redirect('landing')
