"""Nightly batch: mark installments paid / late / pending. Run it every night (cron)."""
from django.core.management import BaseCommand

from loans import services


class Command(BaseCommand):
    help = "Marks late installments (days past due). Safe to run many times."

    def handle(self, *args, **opts):
        late = services.refresh_installment_statuses()
        services.audit(None, "batch.mark_late", detail=f"{late} late installments")
        self.stdout.write(self.style.SUCCESS(f"Done. Late installments: {late}"))
