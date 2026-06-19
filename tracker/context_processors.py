from .models import SiteSettings


def theme(request):
    return {"current_theme": SiteSettings.get().theme}
