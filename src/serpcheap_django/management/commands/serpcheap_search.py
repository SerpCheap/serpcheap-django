import json

from django.core.management.base import BaseCommand, CommandError
from serpcheap import SerpCheapError

from ...client import get_client


class Command(BaseCommand):
    help = "Run a Google search via serp.cheap."

    def add_arguments(self, parser):
        parser.add_argument("query")
        parser.add_argument("--gl", default="us")
        parser.add_argument("--hl", default=None)
        parser.add_argument("--page", type=int, default=1)
        parser.add_argument("--json", action="store_true", dest="as_json")

    def handle(self, *args, **options):
        try:
            res = get_client().search(
                options["query"],
                gl=options["gl"],
                hl=options["hl"],
                page=options["page"],
            )
        except SerpCheapError as exc:
            raise CommandError(str(exc))

        if options["as_json"]:
            self.stdout.write(
                json.dumps(
                    [{"position": r.position, "title": r.title, "link": r.link} for r in res.organic]
                )
            )
            return

        for r in res.organic:
            self.stdout.write("%d. %s" % (r.position, r.title))
            self.stdout.write("   %s" % r.link)
