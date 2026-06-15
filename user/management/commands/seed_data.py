from django.core.management.base import BaseCommand

from custom_auth.models import AccessRule
from user.constants import DEFAULT_ROLES
from user.models import Role, User


class Command(BaseCommand):
    help = "Seeds the database with initial roles, access rules and test users."

    def handle(self, *args, **options):
        self.stdout.write("Starting database seeding...")

        roles = {}
        for role_name in DEFAULT_ROLES:
            role, created = Role.objects.get_or_create(name=role_name)
            roles[role_name] = role
            if created:
                self.stdout.write(f"Role '{role_name}' created.")

        _, created = AccessRule.objects.get_or_create(
            role=roles["viewer"], resource="entity", action="read"
        )
        if created:
            self.stdout.write("AccessRule 'viewer -> entity:read' created.")

        self._create_user(
            email="superuser@example.com",
            password="superuser_password",
            first_name="Super",
            last_name="User",
            superuser=True,
        )
        self._create_user(
            email="admin@example.com",
            password="admin_password",
            first_name="Ivan",
            last_name="Adminov",
            role=roles["admin"],
        )
        self._create_user(
            email="viewer@example.com",
            password="viewer_password",
            first_name="Alex",
            last_name="Viewer",
            role=roles["viewer"],
        )
        self._create_user(
            email="guest@example.com",
            password="guest_password",
            first_name="John",
            last_name="Guest",
            role=roles["guest"],
        )

        self.stdout.write(
            self.style.SUCCESS("Database seeding completed successfully!")
        )

    def _create_user(
        self, email, password, first_name="", last_name="", role=None, superuser=False
    ):
        if User.objects.all_with_deleted().filter(email=email).exists():
            return

        if superuser:
            User.objects.create_superuser(
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            )
        else:
            User.objects.create_user(
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                role=role,
            )

        role_label = "superuser" if superuser else getattr(role, "name", "-")
        self.stdout.write(
            f"User '{email}' created (role: {role_label}, password: {password})."
        )
