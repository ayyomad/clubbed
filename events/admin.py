from django.contrib import admin
from .models import Event


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("name", "club", "event_type", "status", "start_time")
    list_filter = ("status", "event_type", "club")
    list_select_related = ("club",)
    prepopulated_fields = {"slug": ("name",)}
    exclude = ("created_by",)

    def save_model(self, request, obj, form, change):
        # Fill created_by from the logged-in user when an event is first created.
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)