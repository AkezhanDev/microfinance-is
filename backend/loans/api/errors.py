"""Every error leaves the API in one shape: {"detail": "...", "code": "...", "fields": {...}}.

The text is translated with the language from the Accept-Language header.
"""
from django.core.exceptions import ObjectDoesNotExist
from django.db import DatabaseError
from django.db.models import ProtectedError, RestrictedError
from django.http import Http404, JsonResponse
from django.utils.translation import gettext as _
from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import exception_handler

from ..services import ServiceError


def body(detail, code, fields=None):
    return {"detail": str(detail), "code": code, "fields": fields or {}}


def first_text(value):
    """DRF gives a list of messages (or a nested dict). We keep the first text."""
    if isinstance(value, (list, tuple)):
        return first_text(value[0]) if value else ""
    if isinstance(value, dict):
        return first_text(next(iter(value.values()), ""))
    return str(value)


def api_exception_handler(exc, context):
    if isinstance(exc, ServiceError):
        return Response(body(exc, "rule_broken"), status=400)
    if isinstance(exc, (ProtectedError, RestrictedError)):
        # The database refuses: other rows still use this one. The text of Django names models and fields, so we use our own.
        return Response(body(_("This record is used by other records, so it cannot be deleted."), "protected"), status=400)
    if isinstance(exc, DatabaseError):
        # The text of OUR database rules (a trigger that says what is not allowed) is shown. Any other database error
        # (a value too long, a number too big ...) says things about tables and columns: it gets a plain sentence.
        if getattr(exc.__cause__, "sqlstate", "") == "P0001":
            return Response(body(str(exc).splitlines()[0], "database"), status=400)
        return Response(body(_("The database refused this value. Please check the form."), "database"), status=400)
    if isinstance(exc, (Http404, ObjectDoesNotExist)):
        return Response(body(_("Not found."), "not_found"), status=404)
    response = exception_handler(exc, context)
    if response is None:
        return None
    if isinstance(exc, exceptions.ValidationError):
        detail = exc.detail
        if isinstance(detail, dict):
            fields = {k: first_text(v) for k, v in detail.items()}
            general = fields.pop("non_field_errors", None) or fields.pop("__all__", None)
            response.data = body(general or _("Please check the form."), "validation_error", fields)
        else:
            response.data = body(first_text(detail), "validation_error")
    elif isinstance(exc, exceptions.NotAuthenticated):
        response.data = body(_("Please log in."), "not_authenticated")
    elif isinstance(exc, exceptions.MethodNotAllowed):
        response.data = body(_("This method is not allowed."), "method_not_allowed")
    elif isinstance(exc, exceptions.NotFound):
        response.data = body(_("Not found."), "not_found")
    elif isinstance(exc, exceptions.PermissionDenied):
        response.data = body(exc.detail, getattr(exc.detail, "code", "permission_denied"))
    elif isinstance(exc, exceptions.ParseError):
        response.data = body(_("Please check the form."), "parse_error")
    else:
        response.data = body(first_text(exc.detail), getattr(exc.detail, "code", "error"))
    return response


def csrf_failure(request, reason=""):
    """Django calls this when the CSRF check fails outside DRF (the login view)."""
    data = body(_("Your session is not valid. Reload the page and try again."), "csrf_failed")
    return JsonResponse(data, status=403)
