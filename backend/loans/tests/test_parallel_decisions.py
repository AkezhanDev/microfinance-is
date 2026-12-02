"""Two people press Approve at the same moment: one decision is kept, the other gets a plain message, nothing is broken.

Real threads and real transactions (TransactionTestCase), because the guard is the row lock in services.decide().
"""
import threading

from django.db import connection
from django.test import TransactionTestCase

from loans import services
from loans.models import Loan, LoanDecision

from .helpers import make_client, make_product, make_staff


class ParallelDecisions(TransactionTestCase):
    def setUp(self):
        self.staff = make_staff()
        self.loan = services.create_loan(make_client(), self.staff["officer1"], make_product(), 300_000, 6)

    def press(self, who):
        """Two threads press at the same time (a barrier). Returns the list of results: 'ok' or the error text."""
        barrier, results = threading.Barrier(len(who)), []

        def run(employee):
            try:
                barrier.wait()
                services.decide(self.loan.pk, employee, "approve")
                results.append("ok")
            except services.ServiceError as exc:
                results.append(str(exc))
            finally:
                connection.close()

        threads = [threading.Thread(target=run, args=(e,)) for e in who]
        [t.start() for t in threads]
        [t.join() for t in threads]
        return results

    def test_two_different_officers_one_wins_and_the_other_is_told(self):
        results = self.press([self.staff["officer2"], self.staff["risk"]])
        self.assertEqual(sorted(r == "ok" for r in results), [False, True])
        self.assertIn("This loan is not waiting for a decision.", results)
        self.assertEqual(LoanDecision.objects.filter(loan=self.loan).count(), 1)
        self.assertEqual(Loan.objects.get(pk=self.loan.pk).status, Loan.Status.APPROVED)

    def test_the_same_officer_pressing_twice_makes_one_decision(self):
        results = self.press([self.staff["officer2"], self.staff["officer2"]])
        self.assertEqual(results.count("ok"), 1)
        self.assertEqual(LoanDecision.objects.filter(loan=self.loan).count(), 1)
        self.assertTrue(any("not waiting" in r or "already decided" in r for r in results if r != "ok"))
