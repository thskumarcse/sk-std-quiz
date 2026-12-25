import os

from django.core.management.base import BaseCommand

from accounts.models import User


class Command(BaseCommand):
    help = "Create the first administrator from ADMIN_USERNAME and ADMIN_PASSWORD."

    def handle(self, *args, **options):
        password = os.environ.get("ADMIN_PASSWORD")
        if not password:
            self.stdout.write("ADMIN_PASSWORD is not set; no administrator created.")
            return
        if User.objects.filter(role=User.Role.ADMIN).exists():
            return
        User.objects.create_superuser(
            username=os.environ.get("ADMIN_USERNAME", "admin"),
            password=password,
            full_name="Administrator",
            role=User.Role.ADMIN,
            is_activated=True,
        )
        self.stdout.write("Administrator created.")
