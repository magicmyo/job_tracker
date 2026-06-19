from datetime import date

from django.db import models


class Application(models.Model):
    class Status(models.TextChoices):
        APPLIED = "applied", "Applied"
        REPLY = "reply", "Got Reply"
        INTERVIEW = "interview", "Interview"
        OFFER = "offer", "Offer"
        REJECTED = "rejected", "Rejected"
        NO_RESPONSE = "no_response", "No Response"

    NEXT_STATUS = {
        Status.APPLIED: Status.REPLY,
        Status.REPLY: Status.INTERVIEW,
        Status.INTERVIEW: Status.OFFER,
    }

    STATUS_DATE_FIELD = {
        Status.REPLY: "reply_date",
        Status.INTERVIEW: "interview_date",
        Status.OFFER: "offer_date",
        Status.REJECTED: "rejected_date",
    }

    company = models.CharField(max_length=200)
    position = models.CharField(max_length=200)
    url = models.URLField(blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.APPLIED
    )
    applied_date = models.DateField(default=date.today)
    reply_date = models.DateField(null=True, blank=True)
    interview_date = models.DateField(null=True, blank=True)
    offer_date = models.DateField(null=True, blank=True)
    rejected_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-applied_date", "-created_at"]

    def __str__(self):
        return f"{self.company} — {self.position}"

    @property
    def can_advance(self):
        return self.status in self.NEXT_STATUS

    @property
    def next_status_label(self):
        next_status = self.NEXT_STATUS.get(self.status)
        return next_status.label if next_status else ""

    @property
    def response_days(self):
        if self.reply_date:
            return (self.reply_date - self.applied_date).days
        return None

    def advance(self):
        next_status = self.NEXT_STATUS.get(self.status)
        if next_status is None:
            return False
        self.status = next_status
        date_field = self.STATUS_DATE_FIELD[next_status]
        if getattr(self, date_field) is None:
            setattr(self, date_field, date.today())
        self.save()
        return True

    def set_terminal_status(self, status):
        self.status = status
        date_field = self.STATUS_DATE_FIELD.get(status)
        if date_field and getattr(self, date_field) is None:
            setattr(self, date_field, date.today())
        self.save()


THEME_CHOICES = [
    ("glass",  "Glassmorphism"),
    ("neo",    "Neomorphism"),
    ("brut",   "Brutalism"),
    ("flat",   "Flat / Material"),
    ("cyber",  "Cyberpunk"),
    ("clay",   "Claymorphism"),
    ("retro",  "Retro / Y2K"),
    ("swiss",  "Swiss / International"),
    ("aurora", "Aurora"),
    ("skeu",   "Skeuomorphism"),
    ("bento",  "Bento grid"),
    ("light",  "Light"),
    ("dark",   "Dark"),
    ("system", "System (auto)"),
]

THEME_HINTS = {
    "glass":  "Frosted blur, vivid gradients",
    "neo":    "Soft shadows, matte clay",
    "brut":   "Bold borders, zero polish",
    "flat":   "Google-style clean elevation",
    "cyber":  "Neon dark terminal",
    "clay":   "Puffy pastel 3D surfaces",
    "retro":  "Windows 95 nostalgia",
    "swiss":  "Typography-first, red accent",
    "aurora": "Dark mesh gradient ambience",
    "skeu":   "Real-world textures, tactile",
    "bento":  "Asymmetric tile layout",
    "light":  "Pico default light",
    "dark":   "Pico default dark",
    "system": "Follows your OS preference",
}

THEMES_WITH_HINTS = [
    {"key": key, "label": label, "hint": THEME_HINTS[key]}
    for key, label in THEME_CHOICES
]


class SiteSettings(models.Model):
    theme = models.CharField(max_length=10, default="glass", choices=THEME_CHOICES)

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    class Meta:
        verbose_name_plural = "Site settings"
