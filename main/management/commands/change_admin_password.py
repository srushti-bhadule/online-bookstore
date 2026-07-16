from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.db import transaction
import getpass


class Command(BaseCommand):
    help = "Create or update a Django superuser's password (admin account)."

    def add_arguments(self, parser):
        parser.add_argument('--username', '-u', required=True, help='Admin username (superuser).')
        parser.add_argument('--password', '-p', help='New password. If omitted, you will be prompted securely.')
        parser.add_argument('--email', '-e', help='Email to set if creating the superuser.', default='admin@example.com')

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        username = options['username']
        password = options.get('password')
        email = options.get('email')

        if not password:
            # Prompt without echo
            pw1 = getpass.getpass('New password: ')
            pw2 = getpass.getpass('Confirm password: ')
            if pw1 != pw2:
                raise CommandError('Passwords do not match.')
            if not pw1:
                raise CommandError('Password cannot be empty.')
            password = pw1

        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                'email': email or '',
                'is_staff': True,
                'is_superuser': True,
            }
        )

        # Ensure superuser flags are set (in case existing user wasn't staff)
        if not user.is_superuser or not user.is_staff:
            user.is_superuser = True
            user.is_staff = True
        user.set_password(password)
        user.save()

        action = 'created' if created else 'updated'
        self.stdout.write(self.style.SUCCESS(f"Superuser '{username}' {action} and password set successfully."))
