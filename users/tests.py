import csv
import io

import pytest
from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import Group, Permission
from django.urls import reverse

from teams.models import Membership, Team

from .models import User

pytestmark = pytest.mark.django_db

USER_LIST = reverse("admin:users_user_changelist")


# --- helpers ---
def make_staff(email, *codenames):
    user = User.objects.create_user(email, is_staff=True)
    group = Group.objects.create(name=f"group for {email}")
    group.permissions.set(
        Permission.objects.filter(
            content_type__app_label="users", codename__in=codenames
        )
    )
    team = Team.objects.create(name=f"team for {email}")
    team.groups.add(group)
    Membership.objects.create(user=user, team=team)
    return user


def run_action(client, staff, action, *targets):
    client.force_login(staff)
    return client.post(
        USER_LIST, {"action": action, "_selected_action": [t.pk for t in targets]}
    )


def get_available_actions(client, staff):
    client.force_login(staff)
    form = client.get(USER_LIST).context["action_form"]
    if form is None:
        return []
    return [name for name, _ in form.fields["action"].choices if name]


# --- fixtures ---
@pytest.fixture
def customer():
    return User.objects.create_user("customer@example.com", name="Carl Customer")


@pytest.fixture
def blocked_customer():
    return User.objects.create_user("blocked@example.com", is_blocked=True)


@pytest.fixture
def colleague():
    return User.objects.create_user("colleague@example.com", is_staff=True)


# --- permissions ---
def test_superuser_has_every_action(client):
    root = User.objects.create_superuser("root@example.com")

    available = get_available_actions(client, root)

    for action in ("block_customers", "unblock_customers", "export_customers"):
        assert action in available


def test_cannot_block_without_permission(client, customer):
    staff = make_staff(
        "agent@example.com", "view_user", "unblock_customer", "export_customer"
    )

    run_action(client, staff, "block_customers", customer)

    customer.refresh_from_db()
    assert not customer.is_blocked
    assert not LogEntry.objects.exists()


def test_cannot_unblock_without_permission(client, blocked_customer):
    staff = make_staff(
        "agent@example.com", "view_user", "block_customer", "export_customer"
    )

    run_action(client, staff, "unblock_customers", blocked_customer)

    blocked_customer.refresh_from_db()
    assert blocked_customer.is_blocked
    assert not LogEntry.objects.exists()


def test_cannot_export_without_permission(client, customer):
    staff = make_staff(
        "agent@example.com", "view_user", "block_customer", "unblock_customer"
    )

    response = run_action(client, staff, "export_customers", customer)

    assert response.get("Content-Type") != "text/csv"
    assert not LogEntry.objects.exists()


# --- block and unblock ---
def test_block_customer(client, customer):
    staff = make_staff("agent@example.com", "view_user", "block_customer")

    run_action(client, staff, "block_customers", customer)

    customer.refresh_from_db()
    assert customer.is_blocked
    entry = LogEntry.objects.get()
    assert entry.user == staff
    assert entry.object_id == str(customer.pk)
    assert entry.change_message == "Blocked customer"


def test_unblock_customer(client, blocked_customer):
    staff = make_staff("agent@example.com", "view_user", "unblock_customer")

    run_action(client, staff, "unblock_customers", blocked_customer)

    blocked_customer.refresh_from_db()
    assert not blocked_customer.is_blocked
    entry = LogEntry.objects.get()
    assert entry.user == staff
    assert entry.object_id == str(blocked_customer.pk)
    assert entry.change_message == "Unblocked customer"


def test_block_skips_staff_and_already_blocked(client, colleague, blocked_customer):
    staff = make_staff("agent@example.com", "view_user", "block_customer")

    run_action(client, staff, "block_customers", colleague, blocked_customer)

    colleague.refresh_from_db()
    assert not colleague.is_blocked
    assert not LogEntry.objects.exists()


def test_unblock_skips_staff_and_not_blocked(client, customer):
    blocked_colleague = User.objects.create_user(
        "colleague@example.com", is_staff=True, is_blocked=True
    )
    staff = make_staff("agent@example.com", "view_user", "unblock_customer")

    run_action(client, staff, "unblock_customers", blocked_colleague, customer)

    blocked_colleague.refresh_from_db()
    assert blocked_colleague.is_blocked
    assert not LogEntry.objects.exists()


# --- export ---
def test_export_customer(client, customer, colleague):
    staff = make_staff("analyst@example.com", "view_user", "export_customer")

    response = run_action(client, staff, "export_customers", customer, colleague)

    assert response["Content-Type"] == "text/csv"
    rows = list(csv.DictReader(io.StringIO(response.text)))

    # Two users selected, but but staff are skipped
    assert [row["email"] for row in rows] == ["customer@example.com"]
    assert rows[0]["name"] == "Carl Customer"
    entry = LogEntry.objects.get()
    assert entry.user == staff
    assert entry.object_id == str(customer.pk)
    assert entry.change_message == "Exported customer data"
