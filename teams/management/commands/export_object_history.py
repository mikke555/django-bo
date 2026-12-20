from django.contrib.admin.models import LogEntry
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import CommandError

from teams.exports import ExportCommand


class Command(ExportCommand):
    help = "Export every admin action on one object."

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument("--model", required=True, help="For example users.user")
        parser.add_argument("--id", required=True, help="Id of the object.")

    def get_entries(self, model, id, **options):
        try:
            content_type = ContentType.objects.get_by_natural_key(*model.split("."))
        except ContentType.DoesNotExist, TypeError:
            raise CommandError(f"No model {model!r}.") from None
        return LogEntry.objects.filter(content_type=content_type, object_id=id)
