import pytest
from django.contrib.auth.models import Group, Permission

from teams.models import Membership, Team
from users.models import User

pytestmark = pytest.mark.django_db


# --- helpers ---
def make_group(name, *codenames):
    group = Group.objects.create(name=name)
    group.permissions.set(Permission.objects.filter(codename__in=codenames))
    return group


def reload(user):
    return User.objects.get(pk=user.pk)


# --- fixtures ---
@pytest.fixture
def team():
    team = Team.objects.create(name="Support")
    team.groups.add(make_group("Support agents", "block_customer"))
    return team


@pytest.fixture
def staff():
    return User.objects.create_user("staff@example.com", is_staff=True)


@pytest.fixture
def member(team, staff):
    Membership.objects.create(user=staff, team=team)
    return staff


# --- tests ---
def test_member_gets_permissions_of_team_groups(member):
    assert member.has_perm("users.block_customer")
    assert not member.has_perm("users.export_customer")


def test_member_of_other_team_has_no_permissions(team, staff):
    other_team = Team.objects.create(name="BI")
    Membership.objects.create(user=staff, team=other_team)

    assert not staff.has_perm("users.block_customer")


def test_inactive_team_gives_no_permissions(team, member):
    team.is_active = False
    team.save()

    assert not reload(member).has_perm("users.block_customer")


def test_inactive_user_has_no_permissions(member):
    member.is_active = False
    member.save()

    assert not reload(member).has_perm("users.block_customer")


def test_member_sees_only_apps_of_their_permissions(member):
    assert member.has_module_perms("users")
    assert not member.has_module_perms("teams")


def test_directly_assigned_group_gives_nothing(staff):
    staff.groups.add(make_group("BI", "export_customer"))

    assert not reload(staff).has_perm("users.export_customer")


def test_directly_assigned_permission_gives_nothing(staff):
    staff.user_permissions.add(Permission.objects.get(codename="export_customer"))

    assert not reload(staff).has_perm("users.export_customer")


def test_superuser_keeps_full_access():
    admin = User.objects.create_superuser("admin@example.com")

    assert admin.has_perm("users.export_customer")
    assert admin.has_module_perms("teams")
