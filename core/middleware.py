"""Request middleware shared by the public site."""

from urllib.parse import urlparse

from django.conf import settings
from django.http import HttpResponsePermanentRedirect


class CanonicalHostRedirectMiddleware:
    """Redirect the alternate public hostname to the one in ``SITE_URL``.

    Canonical tags, sitemap entries and structured data all point at
    ``settings.SITE_URL``. Serving the same pages on the other hostname (for
    example both ``castleforever.com`` and ``www.castleforever.com``) splits
    ranking signals and can leave an old duplicate in the search index. This
    middleware keeps one indexable origin without interfering with preview
    hosts, staging domains or the test client.

    Only the www/bare pair that belongs to ``SITE_URL`` is redirected, and only
    for safe methods. HTTPS itself is enforced by ``SECURE_SSL_REDIRECT`` and
    Nginx.
    """

    def __init__(self, get_response):
        self.get_response = get_response

        host = (urlparse(settings.SITE_URL).hostname or "").lower()
        self.alias_hosts = set()
        if host.startswith("www."):
            self.alias_hosts.add(host[4:])
        elif host:
            self.alias_hosts.add(f"www.{host}")

        self.canonical_origin = settings.SITE_URL.rstrip("/")

    def __call__(self, request):
        if (
            not settings.DEBUG
            and self.alias_hosts
            and request.method in ("GET", "HEAD")
        ):
            request_host = request.get_host().split(":")[0].lower()
            if request_host in self.alias_hosts:
                target = f"{self.canonical_origin}{request.get_full_path()}"
                return HttpResponsePermanentRedirect(target)

        return self.get_response(request)
