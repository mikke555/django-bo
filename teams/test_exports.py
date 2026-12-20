import json
from datetime import UTC, datetime
from io import StringIO

import pytest
from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command

from teams.models import TeamTransition
from users.models import User

pytestmark = pytest.mark.django_db


def acted(user, day, target):
    """An admin log entry on the given day of January 2026."""
    return LogEntry.objects.create(
        user=user,
        action_time=datetime(2026, 1, day, 12, tzinfo=UTC),
        content_type=ContentType.objects.get_for_model(User),
        object_id=target.pk,
        object_repr=str(target),
        action_flag=CHANGE,
        change_message="Blocked customer",
    )


def export(command, *args):
    out = StringIO()
    call_command(command, *args, stdout=out)
    return out.getvalue()


def exported_objects(command, *args):
    return [json.loads(line)["object"] for line in export(command, *args).splitlines()]


@pytest.fixture
def anna():
    return User.objects.create_user("anna@example.com", is_staff=True)


@pytest.fixture
def clara():
    return User.objects.create_user("clara@example.com", is_staff=True)


@pytest.fixture
def customer():
    return User.objects.create_user("customer@example.com")


def test_staff_activity_has_only_that_user(anna, clara, customer):
    acted(anna, 1, customer)
    acted(clara, 1, clara)

    objects = exported_objects("export_staff_activity", "--user", "anna@example.com")

    assert objects == ["customer@example.com"]


def test_object_history_has_only_that_object(anna, clara, customer):
    acted(anna, 1, customer)
    acted(anna, 1, clara)

    objects = exported_objects(
        "export_object_history", "--model", "users.user", "--id", str(clara.pk)
    )

    assert objects == ["clara@example.com"]


def test_period_includes_both_days(anna, clara, customer):
    acted(anna, 1, anna)
    acted(anna, 2, clara)
    acted(anna, 3, customer)
    acted(anna, 4, anna)

    objects = exported_objects(
        "export_history", "--from", "2026-01-02", "--to", "2026-01-03"
    )

    assert objects == ["clara@example.com", "customer@example.com"]


def test_json_row(anna, customer):
    transition = TeamTransition.objects.create(user=anna, to_team="Support")
    TeamTransition.objects.filter(pk=transition.pk).update(
        created_at=datetime(2025, 12, 31, tzinfo=UTC)
    )
    acted(anna, 1, customer)

    row = json.loads(export("export_staff_activity", "--user", "anna@example.com"))

    assert row == {
        "time": "2026-01-01T12:00:00+00:00",
        "user": "anna@example.com",
        "team": "Support",
        "action": "Change",
        "model": "users.user",
        "object_id": str(customer.pk),
        "object": "customer@example.com",
        "message": "Blocked customer",
    }


def test_csv_format(anna, customer):
    acted(anna, 1, customer)

    lines = export(
        "export_staff_activity", "--user", "anna@example.com", "--format", "csv"
    ).splitlines()

    start = "2026-01-01T12:00:00+00:00,anna@example.com,,Change,users.user"
    assert lines == [
        "time,user,team,action,model,object_id,object,message",
        f"{start},{customer.pk},customer@example.com,Blocked customer",
    ]
