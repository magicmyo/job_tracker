from collections import Counter

from django.contrib import messages
from django.db.models import Count
from django.db.models.functions import TruncWeek
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from django.conf import settings as django_settings
from django.http import HttpResponse, JsonResponse

from .forms import ApplicationCreateForm, ApplicationUpdateForm, SettingsForm
from .models import Application, SiteSettings, THEMES_WITH_HINTS


class ApplicationListView(ListView):
    model = Application


class ApplicationCreateView(CreateView):
    model = Application
    form_class = ApplicationCreateForm
    success_url = reverse_lazy("application_list")

    def form_valid(self, form):
        messages.success(self.request, "Application added.")
        return super().form_valid(form)


class ApplicationUpdateView(UpdateView):
    model = Application
    form_class = ApplicationUpdateForm
    success_url = reverse_lazy("application_list")

    def form_valid(self, form):
        messages.success(self.request, "Application updated.")
        return super().form_valid(form)


class ApplicationDeleteView(DeleteView):
    model = Application
    success_url = reverse_lazy("application_list")

    def form_valid(self, form):
        messages.success(self.request, "Application deleted.")
        return super().form_valid(form)


@require_POST
def advance_status(request, pk):
    application = get_object_or_404(Application, pk=pk)
    if application.advance():
        messages.success(
            request,
            f"{application.company}: status updated to {application.get_status_display()}.",
        )
    return redirect("application_list")


@require_POST
def set_status(request, pk, status):
    if status not in (Application.Status.REJECTED, Application.Status.NO_RESPONSE):
        return redirect("application_list")
    application = get_object_or_404(Application, pk=pk)
    application.set_terminal_status(status)
    messages.success(
        request,
        f"{application.company}: marked as {application.get_status_display()}.",
    )
    return redirect("application_list")


def dashboard(request):
    applications = Application.objects.all()
    total = applications.count()
    reply_count = applications.exclude(reply_date=None).count()
    interview_count = applications.exclude(interview_date=None).count()
    offer_count = applications.exclude(offer_date=None).count()

    funnel = {
        "labels": ["Applied", "Got Reply", "Interview", "Offer"],
        "counts": [total, reply_count, interview_count, offer_count],
    }

    weekly = (
        applications.annotate(week=TruncWeek("applied_date"))
        .values("week")
        .annotate(count=Count("id"))
        .order_by("week")
    )
    over_time = {
        "labels": [row["week"].strftime("%d %b %Y") for row in weekly],
        "counts": [row["count"] for row in weekly],
    }

    status_labels = dict(Application.Status.choices)
    status_counter = Counter(applications.values_list("status", flat=True))
    breakdown = {
        "labels": [status_labels[s] for s in status_counter],
        "counts": list(status_counter.values()),
    }

    response_days = [a.response_days for a in applications if a.response_days is not None]
    avg_response_days = round(sum(response_days) / len(response_days), 1) if response_days else None

    kpis = {
        "total": total,
        "reply_rate": round(100 * reply_count / total) if total else 0,
        "interview_rate": round(100 * interview_count / total) if total else 0,
        "avg_response_days": avg_response_days,
    }

    return render(
        request,
        "tracker/dashboard.html",
        {
            "kpis": kpis,
            "funnel": funnel,
            "over_time": over_time,
            "breakdown": breakdown,
            "has_data": total > 0,
        },
    )


def settings_view(request):
    s = SiteSettings.get()
    if request.method == "POST":
        form = SettingsForm(request.POST, instance=s)
        if form.is_valid():
            form.save()
            return redirect("settings")
    else:
        form = SettingsForm(instance=s)
    _color_keys = {"light", "dark", "system"}
    return render(request, "tracker/settings.html", {
        "form": form,
        "color_modes": [t for t in THEMES_WITH_HINTS if t["key"] in _color_keys],
        "themes":      [t for t in THEMES_WITH_HINTS if t["key"] not in _color_keys],
    })


def pwa_manifest(request):
    data = {
        "name": "Job Tracker",
        "short_name": "Jobs",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#667eea",
        "theme_color": "#764ba2",
        "icons": [
            {"src": "/static/tracker/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/static/tracker/icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    }
    return JsonResponse(data, content_type="application/manifest+json")


def service_worker_view(request):
    import os
    sw_path = os.path.join(django_settings.BASE_DIR, "tracker", "static", "tracker", "js", "sw.js")
    with open(sw_path) as f:
        content = f.read()
    return HttpResponse(content, content_type="application/javascript")


def offline_page(request):
    return render(request, "tracker/offline.html")


def export_csv(request):
    import csv
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="job-applications.csv"'
    fields = [
        "company", "position", "url", "status",
        "applied_date", "reply_date", "interview_date", "offer_date", "rejected_date", "notes",
    ]
    writer = csv.DictWriter(response, fieldnames=fields)
    writer.writeheader()
    for app in Application.objects.all():
        writer.writerow({f: getattr(app, f) or "" for f in fields})
    return response


def import_csv(request):
    import csv
    import io
    from datetime import datetime

    if request.method == "POST" and request.FILES.get("csv_file"):
        text = request.FILES["csv_file"].read().decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        valid_statuses = {s.value for s in Application.Status}
        count, errors = 0, []

        def parse_date(s):
            if not s:
                return None
            for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y"):
                try:
                    return datetime.strptime(s.strip(), fmt).date()
                except ValueError:
                    pass
            return None

        for i, row in enumerate(reader, start=2):
            company = row.get("company", "").strip()
            position = row.get("position", "").strip()
            applied_date = parse_date(row.get("applied_date", ""))
            if not company or not position or not applied_date:
                errors.append(f"Row {i}: company, position, applied_date are required")
                continue
            status = row.get("status", "applied").strip()
            if status not in valid_statuses:
                status = "applied"
            Application.objects.create(
                company=company,
                position=position,
                url=row.get("url", "").strip(),
                notes=row.get("notes", "").strip(),
                status=status,
                applied_date=applied_date,
                reply_date=parse_date(row.get("reply_date", "")),
                interview_date=parse_date(row.get("interview_date", "")),
                offer_date=parse_date(row.get("offer_date", "")),
                rejected_date=parse_date(row.get("rejected_date", "")),
            )
            count += 1

        msg = f"Imported {count} application(s)."
        if errors:
            msg += f" {len(errors)} row(s) skipped."
        messages.success(request, msg)
        return redirect("application_list")

    return render(request, "tracker/import_csv.html")
