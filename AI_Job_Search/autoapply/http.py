"""A polite HTTP client: robots.txt first, one request per host at a time,
bounded retries with exponential backoff, and no personal data on the wire.

robots.txt handling follows RFC 9309, section 2.3.1:
  * 2xx with rules -> obey them (via tools/robots_check, cautious on ties);
  * 4xx (incl. 401/403/404) -> "unavailable", crawling allowed;
  * 5xx / network failure -> "unreachable", treat the whole host as disallowed.
"""

from __future__ import annotations

import logging
import random
import sys
import threading
import time
from urllib.parse import unquote, urlsplit

import httpx

from .config import TOOLS_DIR, Settings

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from robots_check import allowed as robots_allowed, is_robots_body  # noqa: E402

log = logging.getLogger("autoapply.http")

RETRYABLE = {429, 500, 502, 503, 504}
AGENT_TOKEN = "autoapply-job-agent"


class FetchBlocked(RuntimeError):
    """robots.txt (or an unreachable robots.txt) forbids this URL."""


class FetchError(RuntimeError):
    """Retries exhausted, or a non-retryable failure."""


class PoliteClient:
    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None):
        self.settings = settings
        self.client = httpx.Client(
            timeout=settings.http_timeout,
            follow_redirects=True,
            headers={"User-Agent": settings.user_agent, "Accept": "application/json, text/html;q=0.9, */*;q=0.5"},
            transport=transport,
        )
        self._last: dict[str, float] = {}
        self._interval: dict[str, float] = {}  # per-host overrides (slower portals)
        self._robots: dict[str, str | None] = {}  # origin -> body ("" = allow all), None = unreachable
        self._lock = threading.Lock()
        self.request_count = 0

    def close(self) -> None:
        self.client.close()

    # ---- politeness -------------------------------------------------------
    # Platforms whose tenants share one rate limit: throttle them as one host.
    SHARED_HOSTS = {".myworkdayjobs.com": ("myworkdayjobs.com", 3.0)}

    def _throttle(self, host: str) -> None:
        """Reserve the next free slot for this host, then sleep outside the
        lock so other hosts are not held up (safe across worker threads)."""
        floor = 0.0
        for suffix, (key, min_gap) in self.SHARED_HOSTS.items():
            if host.endswith(suffix):
                host, floor = key, min_gap
                break
        with self._lock:
            now = time.monotonic()
            interval = max(self.settings.min_host_interval, self._interval.get(host, 0.0), floor)
            slot = max(now, self._last.get(host, 0) + interval)
            self._last[host] = slot
        if slot > now:
            time.sleep(slot - now)

    def _robots_body(self, origin: str) -> str | None:
        if origin in self._robots:
            return self._robots[origin]
        body: str | None
        try:
            self._throttle(urlsplit(origin).netloc)
            r = self.client.get(origin + "/robots.txt")
            self.request_count += 1
            if 200 <= r.status_code < 300:
                text = r.text
                body = text if is_robots_body(text) else ""  # an HTML soft-200 publishes no rules
            elif 400 <= r.status_code < 500:
                body = ""
            else:
                body = None
        except httpx.HTTPError:
            body = None
        self._robots[origin] = body
        return body

    def slow_down(self, host: str, seconds: float) -> None:
        """Space requests to one host further apart (never closer than the default)."""
        with self._lock:
            self._interval[host] = max(self._interval.get(host, 0.0), float(seconds))

    def check_robots(self, url: str) -> None:
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        body = self._robots_body(origin)
        if body is None:
            raise FetchBlocked(f"robots.txt for {parts.netloc} unreachable; treating host as disallowed (RFC 9309)")
        path = unquote(parts.path) or "/"
        if parts.query:
            path += "?" + unquote(parts.query)
        for agent in (AGENT_TOKEN, "*"):
            if not robots_allowed(body, agent, path):
                raise FetchBlocked(f"robots.txt on {parts.netloc} disallows {parts.path} for {agent}")

    # ---- requests ---------------------------------------------------------
    def request(self, method: str, url: str, *, check_robots: bool = True, **kwargs) -> httpx.Response:
        if check_robots:
            self.check_robots(url)
        host = urlsplit(url).netloc
        last_exc: Exception | None = None
        for attempt in range(self.settings.max_retries + 1):
            self._throttle(host)
            try:
                resp = self.client.request(method, url, **kwargs)
                self.request_count += 1
            except httpx.TransportError as exc:
                last_exc = exc
                resp = None
            if resp is not None and resp.status_code not in RETRYABLE:
                return resp
            if attempt == self.settings.max_retries:
                break
            delay = min(60.0, (2 ** attempt) + random.uniform(0, 1))
            if resp is not None and resp.headers.get("Retry-After", "").isdigit():
                delay = min(120.0, float(resp.headers["Retry-After"]))
            log.debug("retrying %s %s in %.1fs (attempt %d)", method, host, delay, attempt + 1)
            time.sleep(delay)
        if last_exc is not None and resp is None:
            raise FetchError(f"{method} {host}: {type(last_exc).__name__} after {self.settings.max_retries + 1} attempts")
        raise FetchError(f"{method} {host}: HTTP {resp.status_code} after {self.settings.max_retries + 1} attempts")

    def get_json(self, url: str, **kwargs):
        r = self.request("GET", url, **kwargs)
        if r.status_code != 200:
            raise FetchError(f"GET {urlsplit(url).netloc}{urlsplit(url).path}: HTTP {r.status_code}")
        return r.json()

    def post_json(self, url: str, payload: dict, **kwargs):
        r = self.request("POST", url, json=payload, **kwargs)
        if r.status_code != 200:
            raise FetchError(f"POST {urlsplit(url).netloc}{urlsplit(url).path}: HTTP {r.status_code}")
        return r.json()
