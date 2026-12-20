from django.contrib.auth.backends import BaseBackend, ModelBackend
from django.contrib.auth.models import Permission


class LoginBackend(ModelBackend):
    """Django's backend without its permissions: it only signs users in.

    Groups and permissions assigned to a user directly give nothing, so the
    team is the only source of rights. Superusers still pass every check.
    """

    def get_user_permissions(self, user_obj, obj=None):
        return set()

    def get_group_permissions(self, user_obj, obj=None):
        return set()


class TeamBackend(BaseBackend):
    """Gives a staff user the permissions of the groups linked to their team."""

    def get_group_permissions(self, user_obj, obj=None):
        if not user_obj.is_active or obj is not None:
            return set()

        if not hasattr(user_obj, "_team_perm_cache"):
            permissions = Permission.objects.filter(
                group__teams__is_active=True,
                group__teams__memberships__user=user_obj,
            ).values_list("content_type__app_label", "codename")
            user_obj._team_perm_cache = {
                f"{app_label}.{codename}" for app_label, codename in permissions
            }
        return user_obj._team_perm_cache

    def has_module_perms(self, user_obj, app_label):
        return any(
            perm.startswith(f"{app_label}.")
            for perm in self.get_group_permissions(user_obj)
        )
