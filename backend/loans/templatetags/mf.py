from decimal import Decimal

from django import template

register = template.Library()


@register.filter
def kzt(value):
    """12345.5 -> '12 346' (thousands with a space, no cents)."""
    if value in (None, ""):
        return "-"
    return f"{Decimal(value):,.0f}".replace(",", " ")


@register.filter
def kzt2(value):
    """12345.5 -> '12 345.50' (with cents)."""
    if value in (None, ""):
        return "-"
    return f"{Decimal(value):,.2f}".replace(",", " ")


@register.filter
def lookup(mapping, key):
    return mapping.get(key, 0)


@register.filter
def tr(value):
    """Translates a saved English reason (bank import messages) into the current language."""
    from django.utils.translation import gettext

    return gettext(value) if value else value
