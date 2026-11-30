"""Loan officer assistant: a recommendation for one application waiting for a decision.

Formulas and rules decide first (ok / check / risk). The model may write a summary, flags and questions, and may only
LOWER the verdict. It never writes to the database. A person approves or rejects with the normal "decide" action.
See docs/AI_RECONCILIATION.md (section "Loan officer assistant").
"""
