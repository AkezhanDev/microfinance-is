"""Find the IP address of the person who sent the request (used by the login limit).

Behind a proxy every request comes from the proxy, so REMOTE_ADDR is the proxy.
The proxy adds the address it saw to the end of the X-Forwarded-For header.
The left side of the header can be written by the client, so we never trust it.

TRUSTED_PROXY_HOPS is the number of proxies we trust (on Render: 1 to start with).
We take the entry number HOPS counted from the right.
"""
import ipaddress

from django.conf import settings


def client_ip(request):
    """The client IP as text, or None when we cannot tell (the IP rule is then skipped)."""
    hops = settings.TRUSTED_PROXY_HOPS
    forwarded = [p.strip() for p in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",") if p.strip()]
    if hops >= 1 and len(forwarded) >= hops:
        candidate = forwarded[-hops]  # added by a proxy we trust
    else:
        candidate = request.META.get("REMOTE_ADDR", "")  # no proxy, or the header is too short
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return None


def forwarded_for_header(request):
    """The raw header, shortened and safe to write into a log line (use it with %r)."""
    return request.META.get("HTTP_X_FORWARDED_FOR", "")[:200]
