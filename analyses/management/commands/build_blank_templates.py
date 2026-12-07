"""
Deprecated: blank masters are now provided externally in templates_pdf/.
"""

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Deprecated — place clean blank PDFs directly in templates_pdf/"

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.WARNING(
                "Do not auto-blank from doc/ anymore. "
                "Export clean masters from Photoshop into templates_pdf/ "
                "(hpc_blank.pdf, thcx_blank.pdf, sans_thc_blank.pdf)."
            )
        )
