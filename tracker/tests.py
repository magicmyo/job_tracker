from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse

from .models import Application


def make_app(**kwargs):
    defaults = {"company": "Acme", "position": "Engineer"}
    defaults.update(kwargs)
    return Application.objects.create(**defaults)


class AdvanceTests(TestCase):
    def test_advance_stamps_dates_through_pipeline(self):
        app = make_app()
        self.assertTrue(app.advance())
        self.assertEqual(app.status, Application.Status.REPLY)
        self.assertEqual(app.reply_date, date.today())

        self.assertTrue(app.advance())
        self.assertEqual(app.status, Application.Status.INTERVIEW)
        self.assertEqual(app.interview_date, date.today())

        self.assertTrue(app.advance())
        self.assertEqual(app.status, Application.Status.OFFER)
        self.assertEqual(app.offer_date, date.today())

        self.assertFalse(app.advance())
        self.assertEqual(app.status, Application.Status.OFFER)

    def test_advance_keeps_existing_date(self):
        earlier = date.today() - timedelta(days=3)
        app = make_app(reply_date=earlier)
        app.advance()
        self.assertEqual(app.reply_date, earlier)

    def test_terminal_statuses_cannot_advance(self):
        for status in (
            Application.Status.OFFER,
            Application.Status.REJECTED,
            Application.Status.NO_RESPONSE,
        ):
            app = make_app(status=status)
            self.assertFalse(app.can_advance)
            self.assertFalse(app.advance())

    def test_set_terminal_status_rejected_stamps_date(self):
        app = make_app()
        app.set_terminal_status(Application.Status.REJECTED)
        self.assertEqual(app.status, Application.Status.REJECTED)
        self.assertEqual(app.rejected_date, date.today())

    def test_response_days(self):
        app = make_app(
            applied_date=date(2026, 6, 1),
            reply_date=date(2026, 6, 8),
        )
        self.assertEqual(app.response_days, 7)
        self.assertIsNone(make_app().response_days)


class DashboardTests(TestCase):
    def test_empty_dashboard(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["kpis"]["total"], 0)
        self.assertEqual(response.context["kpis"]["reply_rate"], 0)
        self.assertIsNone(response.context["kpis"]["avg_response_days"])
        self.assertFalse(response.context["has_data"])

    def test_funnel_counts_are_cumulative(self):
        # Rejected after interview still counts in applied/reply/interview bars
        make_app(
            status=Application.Status.REJECTED,
            applied_date=date(2026, 5, 1),
            reply_date=date(2026, 5, 5),
            interview_date=date(2026, 5, 10),
            rejected_date=date(2026, 5, 15),
        )
        make_app(applied_date=date(2026, 5, 2))
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.context["funnel"]["counts"], [2, 1, 1, 0])

    def test_kpi_math(self):
        make_app(
            applied_date=date(2026, 5, 1),
            reply_date=date(2026, 5, 5),  # 4 days
        )
        make_app(
            applied_date=date(2026, 5, 1),
            reply_date=date(2026, 5, 9),  # 8 days
            interview_date=date(2026, 5, 12),
        )
        make_app(applied_date=date(2026, 5, 2))
        make_app(applied_date=date(2026, 5, 3))
        response = self.client.get(reverse("dashboard"))
        kpis = response.context["kpis"]
        self.assertEqual(kpis["total"], 4)
        self.assertEqual(kpis["reply_rate"], 50)
        self.assertEqual(kpis["interview_rate"], 25)
        self.assertEqual(kpis["avg_response_days"], 6.0)


class ViewSmokeTests(TestCase):
    def test_list_and_add_pages(self):
        self.assertEqual(self.client.get(reverse("application_list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("application_add")).status_code, 200)

    def test_create_application(self):
        response = self.client.post(
            reverse("application_add"),
            {
                "company": "Acme",
                "position": "Engineer",
                "url": "",
                "applied_date": "2026-06-01",
                "notes": "",
            },
        )
        self.assertRedirects(response, reverse("application_list"))
        self.assertEqual(Application.objects.count(), 1)

    def test_advance_view(self):
        app = make_app()
        response = self.client.post(reverse("application_advance", args=[app.pk]))
        self.assertRedirects(response, reverse("application_list"))
        app.refresh_from_db()
        self.assertEqual(app.status, Application.Status.REPLY)

    def test_advance_requires_post(self):
        app = make_app()
        response = self.client.get(reverse("application_advance", args=[app.pk]))
        self.assertEqual(response.status_code, 405)

    def test_set_status_rejects_invalid_status(self):
        app = make_app()
        self.client.post(
            reverse("application_set_status", args=[app.pk, "offer"])
        )
        app.refresh_from_db()
        self.assertEqual(app.status, Application.Status.APPLIED)

    def test_set_no_response(self):
        app = make_app()
        self.client.post(
            reverse("application_set_status", args=[app.pk, "no_response"])
        )
        app.refresh_from_db()
        self.assertEqual(app.status, Application.Status.NO_RESPONSE)

    def test_delete_application(self):
        app = make_app()
        response = self.client.post(reverse("application_delete", args=[app.pk]))
        self.assertRedirects(response, reverse("application_list"))
        self.assertEqual(Application.objects.count(), 0)
