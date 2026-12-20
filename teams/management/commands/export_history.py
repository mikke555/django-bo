from datetime import date, datetime, time, timedelta

from django.contrib.admin.models import LogEntry
from django.utils import timezone

from teams.exports import ExportCommand


def day_start(day):
    return timezone.make_aware(datetime.combine(day, time.min))


class Command(ExportCommand):
    help = "Export every admin action in a period. Both days are included."

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument(
            "--from", dest="start", type=date.fromisoformat, required=True
        )
        parser.add_argument("--to", dest="end", type=date.fromisoformat, required=True)

    def get_entries(self, start, end, **options):
        return LogEntry.objects.filter(
            action_time__gte=day_start(start),
            action_time__lt=day_start(end + timedelta(days=1)),
        )
