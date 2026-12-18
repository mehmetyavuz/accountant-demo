from functools import wraps

from django.shortcuts import redirect


def workspace_required(view):
    """Çalışma alanı olmayan ziyaretçiyi karşılama sayfasına yönlendirir."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.workspace is None:
            return redirect('landing')
        return view(request, *args, **kwargs)

    return wrapper
