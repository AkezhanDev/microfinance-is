"""Small shared helpers for the API views."""
from django.core.paginator import Paginator
from django.db import connection
from django.utils import timezone

from .. import services

PAGE_SIZE = 15  # same as the old pages


def m(value):
    """Money and other decimals leave the API as text ("1111614.00"), never as float."""
    return None if value is None else str(value)


def local_date(value):
    """A date-time from the database as an Almaty date text (the old pages showed local dates)."""
    return timezone.localtime(value).date().isoformat() if value else None


def local_iso(value):
    """A date-time as text with the Almaty time (and offset). The browser shows it as it is."""
    return timezone.localtime(value).isoformat(timespec="minutes") if value else None


def paginate(request, queryset, present, per_page=PAGE_SIZE):
    """{count, page, pages, results}. A wrong page number gives the last page (like the old pages)."""
    page = Paginator(queryset, per_page).get_page(request.query_params.get("page"))
    items = list(page.object_list)
    return {
        "count": page.paginator.count,
        "page": page.number,
        "pages": page.paginator.num_pages,
        "results": present(items),
    }


def text_param(request, name):
    return request.query_params.get(name, "").strip()


def balances(loans):
    """Calculated balances (from the database view) for a list of loans."""
    return services.balances_for(loan.pk for loan in loans)


def late_rows():
    """Uses the database view that holds only name, phone and late amount."""
    with connection.cursor() as cur:
        cur.execute(
            "SELECT loan_id, full_name, phone, overdue_amount, days_past_due "
            "FROM collector_late_list ORDER BY days_past_due DESC, overdue_amount DESC"
        )
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
