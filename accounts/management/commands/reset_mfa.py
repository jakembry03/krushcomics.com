from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from accounts.mfa import remove_mfa


class Command(BaseCommand):
    help = (
        "Remove a user's authenticator app and recovery codes, for when "
        "they have lost both. Staff must set it up again to use the admin."
    )

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *args, username, **options):
        User = get_user_model()

        try:
            user = User.objects.get_by_natural_key(username)
        except User.DoesNotExist:
            raise CommandError(f"No user named {username!r}.")

        remove_mfa(user)
        self.stdout.write(f"Two-step login removed for {username}.")
