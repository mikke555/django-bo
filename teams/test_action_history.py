from datetime import UTC, datetime

import pytest
from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.contenttypes.models import ContentType
from django.urls import reverse

from teams.history import with_acting_team
from teams.models import Team, TeamTransition
from users.models import User

pytestmark = pytest.mark.django_db

ACTION_LOG = reverse("admin:admin_logentry_changelist")


def at(hour):
    return datetime(2026, 1, 1, hour, tzinfo=UTC)


def moved(user, hour, to_team):
    """A line of team history with a fixed time."""
    transition = TeamTransition.objects.create(user=user, to_team=to_team)
    TeamTransition.objects.filter(pk=transition.pk).update(created_at=at(hour))


def acted(user, hour, target):
    """An admin log entry with a fixed time: `user` changed `target`."""
    return LogEntry.objects.create(
        user=user,
        action_time=at(hour),
        content_type=ContentType.objects.get_for_model(User),
        object_id=target.pk,
        object_repr=str(target),
        action_flag=CHANGE,
        change_message="Blocked customer",
    )


def team_names():
    entries = with_acting_team(LogEntry.objects.order_by("action_time"))
    return [entry.team_name or "" for entry in entries]


# --- fixtures ---
@pytest.fixture
def staff():
    return User.objects.create_user("staff@example.com", is_staff=True)


@pytest.fixture
def customer():
    return User.objects.create_user("customer@example.com")


@pytest.fixture
def admin(client):
    """A superuser, already logged in."""
    user = User.objects.create_superuser("admin@example.com")
    client.force_login(user)
    return user


# --- tests ---
def test_action_gets_the_team_of_that_moment(staff, customer):
    acted(staff, 1, customer)
    moved(staff, 2, "Support")
    acted(staff, 3, customer)
    moved(staff, 4, "BI")
    acted(staff, 5, customer)
    moved(staff, 6, "")
    acted(staff, 7, customer)

    assert team_names() == ["", "Support", "BI", ""]


def test_team_label_stays_after_rename_and_deactivation(staff, customer):
    team = Team.objects.create(name="Support")
    moved(staff, 1, "Support")
    acted(staff, 2, customer)

    team.name = "Customer care"
    team.is_active = False
    team.save()

    assert team_names() == ["Support"]


def test_object_history_shows_team_next_to_email(client, admin, staff, customer):
    moved(staff, 1, "Support")
    acted(staff, 2, customer)

    page = client.get(reverse("admin:users_user_history", args=[customer.pk]))

    assert "staff@example.com (Support)" in page.text


def test_action_log_shows_team(client, admin, staff, customer):
    moved(staff, 1, "Support")
    acted(staff, 2, customer)

    page = client.get(ACTION_LOG)

    entry = page.context["cl"].result_list[0]
    assert entry.user == staff
    assert entry.team_name == "Support"


def test_action_log_is_for_superusers_only(client, staff):
    client.force_login(staff)

    assert client.get(ACTION_LOG).status_code == 403
