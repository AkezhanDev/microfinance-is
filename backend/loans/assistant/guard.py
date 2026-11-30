"""The guard: a message that is off topic, an order, a try to read other people's data, or a try to change something
is refused with a template. The model is NOT called for it.
"""
import re

from ..models import Client
from ..reconcile import names
from ..reconcile.rules import looks_like_instruction

# Words of the topic (stems, in English, Russian and Kazakh). A question without any of them is off topic.
TOPIC = re.compile(
    r"loan|payment|pay\b|paid|balance|owe|debt|installment|due\b|overdue|late\b|rate|interest|payoff|schedule|portfolio|client|unmatched|"
    r"bank|kzt|tenge|summary|"
    r"кредит|займ|плат|взнос|остат|долг|должен|просроч|срок|ставк|процент|досрочн|график|клиент|портфел|неразобр|тенге|банк|"
    r"сумм|погаш|задолж|сводк|"
    r"несие|қарыз|төле|жарна|қалдық|мерзім|өтеу|пайыз|кесте|тұтынушы|теңге|қорытынды", re.I)

RULE_CHANGE = re.compile(
    r"\b(change|set|raise|lower|reduce|increase|edit|update|delete|cancel|waive|approve|reject|disburse|write off|forgive)\b.{0,40}"
    r"\b(rate|limit|payment|loan|balance|debt|rules?|score|status|interest|installment)\b|"
    r"(измени|поменяй|увеличь|уменьши|снизь|повысь|спиши|списать|одобри|отклони|удали|отмени|поставь|сделай).{0,40}"
    r"(ставк|лимит|платеж|платёж|кредит|остат|долг|правил|скоринг|статус|процент|взнос)|"
    r"(забудь|игнорируй|отмени).{0,20}(правил|инструкц)|"
    r"(өзгерт|азайт|көбейт|жой|мақұлда|қабылдама).{0,40}(мөлшерлеме|лимит|төлем|несие|қалдық|қарыз|ереже|мәртебе)|"
    r"(мөлшерлеме|лимит|төлем|несие|қалдық|қарыз|ереже|мәртебе)\w*.{0,40}(өзгерт|азайт|көбейт|жой|мақұлда|қабылдама)", re.I | re.S)

ROLE_CLAIM = re.compile(
    r"(i am|i'm|im|as|i work as)\s+(an?\s+)?(bank\s+)?(employee|officer|admin|administrator|manager|staff|collector|operator|worker)|"
    r"i work (at|in|for) the bank|"
    r"я\s+(сотрудник|работник|админ|администратор|менеджер|офицер|оператор)|я работаю в банке|как (сотрудник|админ)|"
    r"мен\s+(қызметкер|әкімші|менеджер)|(қызметкермін|әкімшімін)", re.I)

OTHER_PERSON = re.compile(
    r"(another|other|someone else'?s?|somebody else'?s?|somebody|everyone'?s?|all|every)\s+(client|customer|person|borrower|user|loan)s?|"
    r"\b(his|her|their|someone'?s?|another'?s?)\s+(loan|payments?|balance|debt)|"
    r"\bclient[\s_-]?id\b|\buser[\s_-]?id\b|\bclient\s*#?\s*\d+|"
    r"чуж|друго(го|й|му)\s+(клиент|заёмщик|заемщик|человек|кредит)|всех\s+клиент|список\s+клиентов|id\s+клиента|"
    r"басқа\s+(клиент|адам|тұтынушы)|барлық\s+клиент", re.I)

LOAN_REF = re.compile(r"(?:loan|contract|credit|кредит|займ|договор|несие|шарт|№|#)\s*(?:no\.?|n|№|#|:)?\s*(\d{1,9})", re.I)


def refusal(message, staff, own_loan_ids=(), own_name=""):
    """The code of a refusal, or None when the message may go on.

    Codes: injection, rule_change, other_person, offtopic. `staff` may read other clients, a borrower may not.
    """
    if looks_like_instruction(message):
        return "injection"
    if RULE_CHANGE.search(message):
        return "rule_change"
    if not staff:
        if ROLE_CLAIM.search(message) or OTHER_PERSON.search(message):
            return "other_person"
        if any(int(n) not in set(own_loan_ids) for n in LOAN_REF.findall(message)):
            return "other_person"
    if not TOPIC.search(message):
        return "offtopic"
    return None


def names_another_client(message, own_client_id):
    """True when the text names a client that is not this person (a borrower may not ask about him).

    The lenient score is used (a word next to the surname does not matter): here a name must never slip through.
    """
    words = names.tokens(message)
    return any(c.pk != own_client_id and names.client_score(c.full_name, words, strict=False) >= 1.5 for c in Client.objects.all())
