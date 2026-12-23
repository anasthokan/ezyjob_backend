from django.core.management.base import BaseCommand

from apps.jobs.seed import seed_jobs
from apps.lookups.seed import seed_lookups


class Command(BaseCommand):
    help = "Seed lookup master data and sample jobs."

    def handle(self, *args, **options):
        seed_lookups()
        seed_jobs()
        self.stdout.write(self.style.SUCCESS("Lookup data and sample jobs seeded."))
