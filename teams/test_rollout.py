from io import StringIO

import pytest
from django.contrib.auth.models import Group, Permission
from django.core.management import call_command

from teams.backends import TeamBackend
from teams.models import Membership, TeamTransition
from users.models import User

pytestmark = pytest.mark.django_db


def make_group(name, codename):
    group = Group.objects.create(name=name)
    group.permissions.add(Permission.objects.get(codename=codename))
    return group


def make_staff(email, *groups, **fields):
    user = User.objects.create_user(email, is_staff=True, **fields)
    user.groups.set(groups)
    return user


def run(*args):
    call_command("move_staff_to_teams", *args, stdout=StringIO())


def test_staff_keeps_rights_through_the_team():
    support = make_group("Support", "view_user")
    anna = make_staff("anna@example.com", support)

    run()
    run()  # a second run must not break or duplicate anything

    assert anna.membership.team.name == "Support"
    assert TeamBackend().get_group_permissions(anna) == {"users.view_user"}
    assert TeamTransition.objects.get().to_team == "Support"


def test_inactive_staff_is_moved_too():
    support = make_group("Support", "view_user")
    vikram = make_staff("vikram@example.com", support, is_active=False)

    run()

    assert vikram.membership.team.name == "Support"


def test_staff_without_groups_gets_no_team():
    make_staff("eva@example.com")

    run()

    assert not Membership.objects.exists()


def test_staff_with_two_groups_gets_a_team_with_both():
    support = make_group("Support", "view_user")
    bi = make_group("BI", "export_customer")
    john = make_staff("john@example.com", support, bi)
    anna = make_staff("anna@example.com", support)

    run()

    assert john.membership.team.name == "BI + Support"
    assert TeamBackend().get_group_permissions(john) == {
        "users.view_user",
        "users.export_customer",
    }
    assert TeamBackend().get_group_permissions(anna) == {"users.view_user"}


def test_dry_run_saves_nothing():
    make_staff("anna@example.com", make_group("Support", "view_user"))

    run("--dry-run")

    assert not Membership.objects.exists()
