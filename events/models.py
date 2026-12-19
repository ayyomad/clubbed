from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class Event(models.Model):

    class EventType(models.TextChoices):
        COMPETITION = "competition", "Competition"
        SESSION = "session", "Session"
        EXHIBITION = "exhibition", "Exhibition"
        CULTURAL = "cultural", "Cultural"
        OTHER = "other", "Other"

    class ParticipationType(models.TextChoices):
        SOLO = "solo", "Solo"
        TEAM = "team", "Team"

    # Stored lifecycle = the organizer's intent only.
    # Phases like "registration open" or "running" are computed from the timestamps.
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        CANCELLED = "cancelled", "Cancelled"

    # --- identity ---
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=200, unique=True)  # used in the event's URL
    event_type = models.CharField(max_length=20, choices=EventType.choices, default=EventType.OTHER)
    description = models.TextField()
    banner = models.ImageField(upload_to="events/banners", blank=True)
    banner_alt = models.CharField(max_length=255, blank=True)

    # --- time and place ---
    venue = models.CharField(max_length=200, blank=True)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()

    # --- registration settings ---
    registration_opens_at = models.DateTimeField()
    registration_deadline = models.DateTimeField()
    participation_type = models.CharField(
        max_length=10, choices=ParticipationType.choices, default=ParticipationType.SOLO
    )
    # Option A: always stored; solo events are simply teams of 1 to 1.
    min_team_size = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1)])
    max_team_size = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1)])
    # MY ASSUMPTION: capacity counts participants (people), empty = unlimited.
    capacity = models.PositiveIntegerField(null=True, blank=True)

    # --- lifecycle ---
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)

    # --- ownership ---
    # PROTECT: a club or user with events can't be deleted by accident.
    club = models.ForeignKey("clubs.Club", on_delete=models.PROTECT, related_name="events")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_events"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["start_time"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_time__gt=models.F("start_time")),
                name="event_end_after_start",
            ),
            models.CheckConstraint(
                condition=models.Q(registration_deadline__gt=models.F("registration_opens_at")),
                name="event_deadline_after_opening",
            ),
            models.CheckConstraint(
                condition=models.Q(registration_deadline__lte=models.F("end_time")),
                name="event_deadline_before_end",
            ),
            models.CheckConstraint(
                condition=models.Q(min_team_size__lte=models.F("max_team_size")),
                name="event_min_team_lte_max",
            ),
            # Either the event is a team event, or both sizes are exactly 1.
            models.CheckConstraint(
                condition=models.Q(participation_type="team")
                | models.Q(min_team_size=1, max_team_size=1),
                name="event_solo_means_size_one",
            ),
        ]

    def clean(self):
        # Friendlier messages than the generic constraint errors.
        errors = {}
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            errors["end_time"] = "End time must be after the start time."
        if (
            self.registration_opens_at
            and self.registration_deadline
            and self.registration_deadline <= self.registration_opens_at
        ):
            errors["registration_deadline"] = "Deadline must be after registration opens."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.name