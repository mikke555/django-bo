from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import Group, Permission
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from users.models import User

PASSWORD = "p@ssw0rd!"

GROUPS = {
    "Support agents": ["view_user", "block_customer", "unblock_customer"],
    "BI": ["view_user", "export_customer"],
}

STAFF = [
    # email, name, groups, is_active
    ("anna@example.com", "Anna Agent", ["Support agents"], True),
    ("john@example.com", "John Both", ["Support agents", "BI"], True),
    ("clara@example.com", "Clara Analyst", ["BI"], True),
    ("eva@example.com", "Eva Nogroups", [], True),
    ("vikram@example.com", "Vikram Inactive", ["Support agents"], False),
]

SUPERUSER_EMAIL = "admin@example.com"
CUSTOMER_COUNT = 20


class Command(BaseCommand):
    help = "Load sample data: groups, staff with direct groups, customers."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset", action="store_true", help="Delete ALL data first."
        )

    @transaction.atomic
    def handle(self, *args, reset, **options):
        if reset:
            call_command("flush", interactive=False)

        groups = {}
        for name, codenames in GROUPS.items():
            group, _ = Group.objects.get_or_create(name=name)
            group.permissions.set(
                Permission.objects.filter(
                    content_type__app_label="users", codename__in=codenames
                )
            )
            groups[name] = group

        if not User.objects.filter(email=SUPERUSER_EMAIL).exists():
            User.objects.create_superuser(SUPERUSER_EMAIL, PASSWORD, name="Admin")

        for email, name, group_names, is_active in STAFF:
            if User.objects.filter(email=email).exists():
                continue
            user = User.objects.create_user(
                email, PASSWORD, name=name, is_staff=True, is_active=is_active
            )
            user.groups.set(groups[g] for g in group_names)

        User.objects.bulk_create(
            [
                User(
                    email=f"customer{i:02d}@example.com",
                    name=f"Customer {i:02d}",
                    is_blocked=(i % 5 == 0),
                    password=make_password(None),
                )
                for i in range(1, CUSTOMER_COUNT + 1)
            ],
            ignore_conflicts=True,
        )

        self.stdout.write(
            self.style.SUCCESS(f"Done. Password for staff accounts: {PASSWORD!r}")
        )
