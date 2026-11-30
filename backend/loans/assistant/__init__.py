"""Chat assistant for the right-hand panel: questions about loans and payments, answered from read-only tools.

A borrower sees only his own loans (the client is taken from the login in code, never from a tool argument).
Staff can read the portfolio. The assistant never writes: nothing is saved, the history stays in the browser.
See docs/AI_RECONCILIATION.md (section "Chat assistant").
"""
