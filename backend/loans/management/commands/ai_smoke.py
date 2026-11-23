"""One real run of the reconciliation agent on a demo row, through the provider chain (Groq, then Mistral).

    python manage.py ai_smoke               # the first open row that has a description
    python manage.py ai_smoke --row 12 --language ru

It is a manual check, not a test (it needs keys and the network). It writes nothing: no run row, no audit row.
It prints the provider, the model, the tool calls, the tokens and the time. Keys are never printed.
"""
import time

from django.core.management import BaseCommand, CommandError
from django.utils import timezone

from loans.models import UnmatchedPayment
from loans.reconcile import config, providers, rules, service


class Command(BaseCommand):
    help = "Runs the agent once on a demo unmatched row with the real providers. Prints what happened."

    def add_arguments(self, parser):
        parser.add_argument("--row", type=int, help="Id of an unmatched row (default: first open row with a description).")
        parser.add_argument("--language", default="en", choices=["en", "ru", "kk"])

    def handle(self, *args, **opts):
        chain = providers.default_chain()
        names = [p.name for p in chain.providers]
        self.stdout.write(f"Providers with a key: {', '.join(names) if names else 'none'}")
        if not names:
            raise CommandError("No GROQ_API_KEY or MISTRAL_API_KEY in the environment: live AI is UNVERIFIED here.")
        rows = UnmatchedPayment.objects.filter(status=UnmatchedPayment.Status.OPEN)
        row = rows.filter(pk=opts["row"]).first() if opts["row"] else rows.exclude(description="").order_by("bank_ref").first()
        if row is None:
            raise CommandError("No open unmatched row. Import backend/demo/bank_ai_demo.csv first.")
        today = timezone.localdate()
        rule = rules.rule_suggestion(row, today)
        self.stdout.write(f"Row {row.bank_ref}: rules say {rule['action']} / {rule['confidence']}, loan {rule['loan_id']}")
        started = time.monotonic()
        result, outcome, ctx, fallback = service.live_result(row, rule, opts["language"], chain, today)
        seconds = time.monotonic() - started
        self.stdout.write(f"Provider: {outcome.provider or '-'}  model: {outcome.model or '-'}  language: {opts['language']}")
        self.stdout.write(f"Tool calls: {[(s['tool'], s['ms']) for s in ctx.steps]}")
        self.stdout.write(f"Tokens: {outcome.prompt_tokens} prompt + {outcome.completion_tokens} completion "
                          f"(run cap {config.run_token_cap()})  time: {seconds:.1f} s")
        self.stdout.write(f"Fallback: {fallback or 'none'}  error: {outcome.error or 'none'}")
        self.stdout.write(f"Result: {result['action']} / {result['confidence']}, loan {result['loan_id']}")
        for text in result["reasons"]:
            self.stdout.write(f"  + {text}")
        for text in result["risks"]:
            self.stdout.write(f"  - {text}")
