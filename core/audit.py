from django.contrib.admin.models import LogEntry
from django.contrib.contenttypes.models import ContentType

# Django's log has ADDITION = 1, CHANGE = 2 and DELETION = 3. Reads get their
# own number so they can be told apart from writes.
VIEW = 4


class ViewLoggingMixin:
    """Writes an admin log entry each time an object's page is opened.

    Put it before ModelAdmin in the list of base classes.
    """

    def change_view(self, request, object_id, form_url="", extra_context=None):
        response = super().change_view(request, object_id, form_url, extra_context)

        # A refused or missing page raises or redirects, so it never gets here
        # with 200. A POST is a save, and Django logs that itself.
        if request.method == "GET" and response.status_code == 200:
            obj = response.context_data["original"]
            LogEntry.objects.create(
                user=request.user,
                content_type=ContentType.objects.get_for_model(
                    obj, for_concrete_model=False
                ),
                object_id=obj.pk,
                object_repr=str(obj)[:200],
                action_flag=VIEW,
                change_message="Viewed",
            )
        return response
