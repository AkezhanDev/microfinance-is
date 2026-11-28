"""The two lists of the card: "what the agent did" (steps) and "checked by the system" (checks).

Both are written by code, in human words, from the codes of the rules, the stored tool steps and read-only facts.
The model writes none of it. Texts are gettext texts, so they follow the language of the request.
"""
from django.utils.translation import gettext as _

from .view_facts import money

MAX_STEPS = 7
MAX_CHECKS = 6
# Reasons where "no model" is the normal state, not a failure.
BY_DESIGN = ("mode_off", "language", "no_key", "injection")


def step(kind, label, detail="", ok=True, ms=None):
    return {"kind": kind, "label": label, "detail": detail, "ok": ok, "ms": ms}


def lookup_step(codes, facts, names):
    """The first lookup of the rules: where the loan or the client came from."""
    c, loan = set(codes), facts.loan.pk if facts.loan else "-"
    if "many_loan_numbers" in c:
        return step("rules", _("Found several loan numbers in the text: %(loans)s") % {"loans": ", ".join(map(str, facts.text_ids))}, ok=False)
    if "ref_valid" in c:
        return step("rules", _("Read the loan number of the bank row: loan %(loan)s") % {"loan": loan})
    if "ref_typo" in c:
        return step("rules", _("Read the loan number of the bank row: loan %(loan)s") % {"loan": loan}, _("It looks like a typo."))
    if "text_id" in c:
        return step("rules", _("Found the loan number in the text: loan %(loan)s") % {"loan": loan})
    if "name_match" in c:
        who = facts.client_name if names and facts.client_name else ""
        return step("rules", _("Searched clients by the name in the text: 1 found"), who)
    if "many_candidates" in c:
        return step("rules", _("Searched clients by the name in the text: several found"), ok=False)
    if "no_candidate" in c and not (facts.row.description or "").strip():
        return step("rules", _("No lookup needed: the text has no client name and no loan number"), ok=False)
    if "no_candidate" in c:
        return step("rules", _("Searched clients by the name in the text: none found"), ok=False)
    return None


def loan_step(facts):
    if not facts.loan:
        return None
    word = {"active": _("active"), "closed": _("closed"), "rejected": _("rejected"), "not_active": _("not active yet")}[facts.status_word]
    detail = _("Balance %(balance)s KZT") % {"balance": money(facts.balance)} if facts.balance is not None else ""
    return step("rules", _("Looked at loan %(loan)s: %(status)s") % {"loan": facts.loan.pk, "status": word}, detail)


def amount_step(facts):
    if not facts.loan or not facts.amount_vs_installment:
        return None
    if facts.amount_vs_installment == "equal":
        return step("rules", _("Compared the amount with the next unpaid installment: equal"))
    return step("rules", _("Compared the amount with the next unpaid installment: different"),
                _("Amount %(amount)s KZT, installment %(inst)s KZT") % {"amount": money(facts.row.amount_kzt), "inst": money(facts.next_left)}, ok=False)


def duplicate_step(facts, codes):
    if not facts.loan:
        return None
    if facts.similar:
        return step("rules", _("Looked for a similar payment in the last 3 days: found"), ok=False)
    if "possible_duplicate" in codes:
        return step("rules", _("The text has a repeat marker, or another open row looks the same."), ok=False)
    return step("rules", _("Looked for a similar payment in the last 3 days: none found"))


def tool_label(tool, info):
    """The sentence of one tool call of the model. `info` is the small dict saved with the step (old runs have none)."""
    info, loan = info or {}, (info or {}).get("loan_id", "-")
    if info.get("error"):
        return _("The model asked for data and the request was refused"), False
    if tool == "find_clients" and "found" in info:
        return _("The model searched clients by the name in the text: %(n)s found") % {"n": info["found"]}, True
    if tool == "get_loan" and "loan_id" in info:
        return _("The model looked at loan %(loan)s: %(status)s") % {"loan": loan, "status": info.get("status", "")}, True
    if tool == "get_unpaid_installments" and "loan_id" in info:
        return _("The model read the unpaid installments of loan %(loan)s") % {"loan": loan}, True
    if tool == "get_payoff_quote" and "loan_id" in info:
        return _("The model asked what it costs to close loan %(loan)s") % {"loan": loan}, True
    if tool == "find_similar_payments" and "loan_id" in info:
        return _("The model looked for similar payments of loan %(loan)s: %(n)s found") % {"loan": loan, "n": info.get("n", 0)}, True
    return _("The model looked up data (%(tool)s)") % {"tool": tool}, tool != "unknown"


def model_steps(run, reason_text):
    """The model part: its tool calls, then what happened to the answer."""
    out = [_tool_step(s) for s in run.steps]
    if run.mode == "live":
        tokens = run.prompt_tokens + run.completion_tokens
        out.append(step("model", _("The AI model read the facts and proposed an answer"), f"{run.provider} · {tokens} tokens", ms=run.latency_ms))
        return out
    reason = run.fallback_reason
    label = {
        "provider_failed": _("The AI model was asked and did not answer"),
        "bad_output": _("The AI model answered, but the answer was rejected"),
        "unverified_text": _("The AI model answered, but the answer was rejected"),
        "run_cap": _("The AI model ran out of steps for this row"),
    }.get(reason, _("No AI model was used"))
    out.append(step("model", label, reason_text, ok=reason in BY_DESIGN or reason == "budget"))
    return out


def _tool_step(s):
    label, ok = tool_label(s.get("tool", ""), s.get("info"))
    return step("tool", label, ok=ok, ms=s.get("ms"))


def validation_step(run, facts):
    if run.mode == "live":
        if run.fallback_reason == "unverified_text":
            return step("validation", _("Checked the answer: 1 detail removed because it could not be verified"), ok=False)
        return step("validation", _("Checked the answer: all details verified"))
    ok, why = facts.can_post
    if ok is None:
        return None
    if ok:
        return step("validation", _("Checked the posting rules: the loan can take this payment"))
    return step("validation", _("Checked the posting rules: the loan cannot take this payment"), ok=False)


def build_steps(run, codes, facts, names, reason_text):
    """At most MAX_STEPS steps, in the order the work was done."""
    if "injection_suspected" in codes:
        return [step("rules", _("Read the payment text and amount")),
                step("rules", _("Checked the text for instructions: it reads like an order, so it was not given to any model"), ok=False),
                step("model", _("No AI model was used"), reason_text)]
    readable = "no_amount" not in codes
    amount = _("%(amount)s KZT, %(date)s") % {"amount": money(facts.row.amount_kzt), "date": facts.row.paid_at} if readable else ""
    steps = [step("rules", _("Read the payment text and amount"), amount, ok=readable), lookup_step(codes, facts, names)]
    tools = model_steps(run, reason_text)
    if not run.steps:
        steps.append(loan_step(facts))
    steps += [amount_step(facts), duplicate_step(facts, codes)]
    steps = [s for s in steps if s]
    steps += tools
    last = validation_step(run, facts)
    if last:
        steps.append(last)
    while len(steps) > MAX_STEPS:  # drop the least useful step: a tool call first, then a rules step after the second
        drop = next((i for i, s in enumerate(steps) if s["kind"] == "tool"), 2)
        del steps[drop]
    return steps


def build_checks(codes, facts):
    """Up to MAX_CHECKS facts verified by code: {"status": "ok" | "warn", "text": ...}."""
    c, out, row = set(codes), [], facts.row
    amount = money(row.amount_kzt)
    if "injection_suspected" in c:
        return [{"status": "warn", "text": _("The payment text looks like an instruction. It was treated as plain text only.")}]

    def add(ok, text):
        out.append({"status": "ok" if ok else "warn", "text": text})

    if "name_match" in c:
        add(True, _("The name in the text matches one client."))
    elif "many_candidates" in c:
        add(False, _("More than one client or loan fits the text."))
    elif "no_candidate" in c:
        add(False, _("The text has no client name and no loan number.") if facts.blank_text else _("No client matches the text."))
    if "many_loan_numbers" in c:
        add(False, _("The text names several loans: %(loans)s.") % {"loans": ", ".join(map(str, facts.text_ids))})
    elif "conflict" in c:
        add(False, _("The loan number and the name in the text point to different clients."))
    elif "ref_typo" in c:
        add(False, _("The loan number of the bank row looks like a typo."))
    elif {"ref_valid", "text_id"} & c:
        add(True, _("The loan number is written in the bank row or in the text."))
    loan = facts.loan
    if loan:
        word = {"active": _("active"), "closed": _("closed"), "rejected": _("rejected"), "not_active": _("not active yet")}[facts.status_word]
        add(facts.status_word == "active", _("Loan %(loan)s is %(status)s.") % {"loan": loan.pk, "status": word})
        if facts.balance is not None and row.amount_kzt is not None:
            same = {"amount": amount, "balance": money(facts.balance)}
            if row.amount_kzt > facts.balance:
                add(False, _("The amount %(amount)s KZT is above the balance %(balance)s KZT.") % same)
            else:
                add(True, _("The amount %(amount)s KZT is not above the balance %(balance)s KZT.") % same)
        if "amount_payoff" in c:
            add(True, _("The amount equals the payoff of the loan."))
        elif facts.amount_vs_installment:
            same = {"amount": amount, "inst": money(facts.next_left)}
            add(facts.amount_vs_installment == "equal", (_("The amount %(amount)s KZT equals the next installment %(inst)s KZT.") if facts.amount_vs_installment == "equal"
                                                      else _("The amount %(amount)s KZT does not equal the next installment %(inst)s KZT.")) % same)
    if {"possible_duplicate", "similar_payment"} & c or facts.similar:
        if facts.similar:
            add(False, _("A payment of the same amount was posted to this loan on %(date)s.") % {"date": facts.similar[0].paid_at})
        else:
            add(False, _("The text has a repeat marker, or another open row looks the same."))
    elif loan:
        add(True, _("No payment of the same amount was posted in the last 3 days."))
    if "many_candidates" in c and facts.active_ids:
        add(False, _("The client has several active loans: %(loans)s.") % {"loans": ", ".join(map(str, facts.active_ids))})
    return out[:MAX_CHECKS]
