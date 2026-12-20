from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")

        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields["is_staff"] is not True:
            raise ValueError("Superuser must have is_staff=True")
        if extra_fields["is_superuser"] is not True:
            raise ValueError("Superuser must have is_superuser=True")
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    USERNAME_FIELD = "email"
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=200, blank=True)
    is_staff = models.BooleanField(default=False)  # can sign in to the admin
    is_active = models.BooleanField(default=True)
    is_blocked = models.BooleanField(default=False)  # used for customers
    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    class Meta:
        permissions = (
            ("block_customer", "Can block customer"),
            ("unblock_customer", "Can unblock customer"),
            ("export_customer", "Can export customer data"),
        )
        indexes = (
            # Partial index: staff rows only
            models.Index(
                fields=["email"],
                condition=models.Q(is_staff=True),
                name="user_staff_email",
            ),
        )
