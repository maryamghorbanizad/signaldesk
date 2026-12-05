from django.core.management.base import BaseCommand

from apps.analytics.services import refresh_popularity


class Command(BaseCommand):
    help = "Recalculate popularity scores (run periodically with cron)."

    def handle(self, *args, **options):
        self.stdout.write(f"{refresh_popularity()} events scored")
