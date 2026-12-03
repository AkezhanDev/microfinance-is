"""One real run of the reconciliation agent on a demo row, through the provider chain (Groq, then Mistral).

    python manage.py ai_smoke               # the first open row that has a description
    python manage.py ai_smoke --row 12 --language ru
    python manage.py ai_smoke --chat        # one real chat question (nothing is saved)
    python manage.py ai_smoke --chat --role client --question "How much do I owe?" --repeat 3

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
        parser.add_argument("--chat", action="store_true", help="One real call of the chat assistant (needs a key, else it says skipped).")
        parser.add_argument("--role", default="officer", choices=["officer", "client"], help="--chat: who asks (client = the demo user client1).")
        parser.add_argument("--question", default="", help="--chat: the question (default: a question about overdue loans).")
        parser.add_argument("--repeat", type=int, default=1, help="--chat: ask this many times (the fallback can come and go).")

    def chat_scope(self, role, tools):
        """The officer sees the portfolio. The client is the demo user client1 and sees only his own loans."""
        if role == "officer":
            return tools.Scope(user=None, role="admin", client=None)
        from django.contrib.auth import get_user_model

        from loans.permissions import get_client

        user = get_user_model().objects.filter(username="client1").first()
        client = get_client(user) if user else None
        if client is None:
            raise CommandError("No demo user client1 with a client card: run seed_demo first.")
        return tools.Scope(user=user, role="client", client=client)

    def smoke_chat(self, opts):
        """Real chat questions through the same chain the chat uses. Reads data, writes nothing."""
        from loans.assistant import agent, config as chat_config, tools

        chain = chat_config.default_chain()
        if not chain.has_providers():
            self.stdout.write("Chat smoke: skipped (no GROQ_API_KEY or MISTRAL_API_KEY in the environment).")
            return
        question = opts["question"] or ("How much do I owe?" if opts["role"] == "client" else "How many loans are overdue now?")
        self.stdout.write(f"Chat providers with a key: {', '.join(p.name for p in chain.providers)}; "
                          f"models: {', '.join(p.model for p in chain.providers)}")
        self.stdout.write(f"Role: {opts['role']}  question: {question}  runs: {opts['repeat']}")
        failed = 0
        for number in range(1, max(opts["repeat"], 1) + 1):
            chain = chat_config.default_chain()  # a fresh chain: a provider that failed once is not skipped in the next run
            started = time.monotonic()
            providers.LAST_DIAGNOSTIC.clear()
            out = agent.run(self.chat_scope(opts["role"], tools), question, [], opts["language"], chain)
            self.stdout.write(f"[{number}] Provider: {out.provider or '-'}  model: {out.model or '-'}  time: {time.monotonic() - started:.1f} s  "
                              f"tokens: {out.prompt_tokens} + {out.completion_tokens}")
            self.stdout.write(f"[{number}] Fallback: {out.fallback or 'none'}  error: {out.error or 'none'}")
            self.stdout.write(f"[{number}] Answer: {out.text[:300] or '-'}")
            for line in providers.LAST_DIAGNOSTIC:  # set when a provider answered HTTP 400
                self.stdout.write(f"[{number}] 400 diagnostic: {line}")
            failed += bool(out.fallback)
        if failed:
            raise CommandError(f"{failed} of {opts['repeat']} runs got no AI answer (see the reasons above and the WARNING lines in the log).")

    def handle(self, *args, **opts):
        if opts["chat"]:
            return self.smoke_chat(opts)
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
