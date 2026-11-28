"""Runs the golden set (loans/tests/golden/reconcile_cases.json) through the reconciliation agent and prints a table.

    python manage.py reconcile_eval                       # stub mode: rules only, deterministic, no network
    python manage.py reconcile_eval --live --runs 3 --sleep 4 --out eval.md

Live mode uses the keys of the environment (GROQ_API_KEY, MISTRAL_API_KEY), runs each case --runs times with a pause,
and shows how many runs passed and the range of verdicts. It is never part of CI. Keys are never printed.
Everything is rolled back at the end: the command leaves no data in the database. (So the hourly limit of the app does
not see these runs: use --sleep to stay below the limit of the provider.)
"""
import os
import time
from collections import Counter

from django.core.management import BaseCommand, CommandError
from django.db import transaction
from rest_framework.exceptions import Throttled

from loans.reconcile import golden, providers


class Command(BaseCommand):
    help = "Runs the golden set through the agent (stub by default) and prints expected / got / pass."

    def add_arguments(self, parser):
        parser.add_argument("--live", action="store_true", help="Use the real providers (needs keys in the environment).")
        parser.add_argument("--runs", type=int, default=3, help="Live only: runs per case (default 3).")
        parser.add_argument("--sleep", type=float, default=3.0, help="Live only: seconds between two runs (default 3).")
        parser.add_argument("--out", help="Also write the table to this file (markdown).")
        parser.add_argument("--language", default="en", choices=["en", "ru", "kk"])

    def handle(self, *args, **opts):
        live = opts["live"]
        os.environ["AI_RECONCILE_MODE"] = "live" if live else "stub"
        if live and not providers.default_chain().has_providers():
            raise CommandError("No GROQ_API_KEY or MISTRAL_API_KEY in the environment: live results are UNVERIFIED. Nothing was run.")
        if not live:  # stub mode must not read a key that the shell has
            os.environ["GROQ_API_KEY"] = os.environ["MISTRAL_API_KEY"] = ""
        lines = [f"| case | title | expected | got | pass |", "|---|---|---|---|---|"]
        passed = total = 0
        with transaction.atomic():
            world = golden.World()
            cases = golden.load_cases()
            for case in cases:
                row, ok = self.one_case(world, case, opts) if live else self.stub_case(world, case, opts)
                lines.append(row)
                passed, total = passed + ok, total + 1
            transaction.set_rollback(True)
        lines.append(f"\n{passed} of {total} cases passed ({'live' if live else 'stub'}).")
        text = "\n".join(lines)
        self.stdout.write(text)
        if opts["out"]:
            with open(opts["out"], "w", encoding="utf-8") as handle:
                handle.write(text + "\n")
        if passed != total:
            self.stderr.write("Some cases did not pass: see the table.")

    def stub_case(self, world, case, opts):
        got = golden.run_case(world, case, opts["language"])
        ok, problems = golden.judge(case, got)
        want = case["expect"]
        expected = "/".join(want.get("verdict_any") or [want["verdict"]]) + (" (known gap)" if case.get("known_gap") else "")
        return f"| {case['id']} | {case['title']} | {expected} | {got['verdict']}{' + Apply' if got['can_apply'] else ''} | {'pass' if ok else 'FAIL: ' + '; '.join(problems)} |", int(ok)

    def one_case(self, world, case, opts):
        verdicts, passes = Counter(), 0
        for number in range(max(1, opts["runs"])):
            if number:
                time.sleep(opts["sleep"])
            try:
                got = golden.run_case(world, case, opts["language"], force=True)
            except Throttled as exc:
                time.sleep(min(exc.wait or 5, 60))  # respect Retry-After, then try once more
                got = golden.run_case(world, case, opts["language"], force=True)
            ok, _problems = golden.judge(case, got, live=True)
            verdicts[got["verdict"] + ("" if got["source"] == "ai" else "*")] += 1
            passes += ok
        want = case["expect"]
        expected = "/".join(want.get("verdict_any") or [want["verdict"]])
        spread = ", ".join(f"{v} x{n}" for v, n in sorted(verdicts.items()))
        return f"| {case['id']} | {case['title']} | {expected} | {spread} (* = rules only) | {passes}/{opts['runs']} |", int(passes == opts["runs"])
