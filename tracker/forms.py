from django import forms

from .models import Application, SiteSettings

DATE_FIELDS = ["applied_date", "reply_date", "interview_date", "offer_date", "rejected_date"]


class ApplicationCreateForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ["company", "position", "url", "applied_date", "notes"]
        widgets = {
            "applied_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }


class ApplicationUpdateForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = [
            "company", "position", "url", "status",
            "applied_date", "reply_date", "interview_date", "offer_date", "rejected_date",
            "notes",
        ]
        widgets = {
            **{f: forms.DateInput(attrs={"type": "date"}) for f in DATE_FIELDS},
            "notes": forms.Textarea(attrs={"rows": 3}),
        }


class SettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = ["theme"]
