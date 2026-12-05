from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.common.models import BaseModel
from apps.organizations.models import Organization

from . import states

CATEGORIES = [
    ("technology", "فناوری"), ("business", "کسب‌وکار"), ("education", "آموزش"), ("science", "علمی"),
    ("art", "هنر و فرهنگ"), ("music", "موسیقی"), ("startup", "استارتاپ"), ("workshop", "کارگاه"),
]
EVENT_TYPES = [("in_person", "حضوری"), ("online", "آنلاین")]


class Event(BaseModel):
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="events")
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=230, unique=True, allow_unicode=True)
    description = models.TextField()
    category = models.CharField(max_length=30, choices=CATEGORIES, db_index=True)
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES, default="in_person")
    cover_image = models.ImageField(upload_to="covers/", blank=True)
    start_datetime = models.DateTimeField(db_index=True)
    end_datetime = models.DateTimeField()
    registration_deadline = models.DateTimeField(null=True, blank=True)
    city = models.CharField(max_length=80, blank=True, db_index=True)
    venue_name = models.CharField(max_length=150, blank=True)
    address = models.CharField(max_length=255, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    online_url = models.URLField(blank=True)
    capacity = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=[(s, s) for s in states.ALL], default=states.DRAFT, db_index=True)
    is_featured = models.BooleanField(default=False)
    popularity_score = models.FloatField(default=0)

    class Meta:
        ordering = ["-created_at"]

    @property
    def current_status(self):
        return states.effective_status(self.status, self.start_datetime, self.end_datetime, timezone.now())

    def __str__(self):
        return self.title


class EventView(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="views")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    visitor_key = models.CharField(max_length=64)
    day = models.DateField()
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["event", "visitor_key", "day"], name="one_view_per_day")]
