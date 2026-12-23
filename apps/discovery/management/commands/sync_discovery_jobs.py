from django.core.management.base import BaseCommand

from apps.discovery.runtime import _prepare_environment


class Command(BaseCommand):
    help = "Copy listings from SOURCE_MYSQL_* into the Django jobs table."

    def add_arguments(self, parser):
        parser.add_argument("--keywords", default="")
        parser.add_argument("--state", default="All")
        parser.add_argument("--platform", default="All")
        parser.add_argument("--city", default="")

    def handle(self, *args, **options):
        _prepare_environment()
        from discovery_api import run_spider

        run_spider(
            options["keywords"],
            options["state"],
            options["platform"],
            options["city"],
        )
        self.stdout.write(self.style.SUCCESS("Job Discovery sync finished."))
