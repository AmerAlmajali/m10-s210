"""httpx.AsyncClient helpers — per-call timeout enforcement.

Catches a common mistake where learners set the timeout at the session
level (once across the whole AsyncClient lifecycle) instead of per
.get/.post call. The session-level timeout still applies but does not
fire per call, so slow upstreams can starve faster ones.
"""

import logging
import time

import httpx

logger = logging.getLogger(__name__)


async def call_upstream(service: str, url: str, payload: dict, timeout_s: float = 5.0):
    """Call one upstream service. Returns an UpstreamResult-shaped dict.

    Per-call timeout via `httpx.Timeout(timeout_s)` on `.post`.
    """
    # TODO:
    # 1. Record start_ms = time.perf_counter() * 1000.
    # 2. async with httpx.AsyncClient(timeout=httpx.Timeout(timeout_s)) as client:
    #        try POST url with json=payload.
    # 3. On TimeoutException → return {"service", "status": "timeout", ...}.
    # 4. On any other exception → return {"service", "status": "error", "error": str(e), ...}.
    # 5. On success → return {"service", "status": "ok", "payload": r.json(), ...}.
    start_ms = time.perf_counter() * 1000

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(timeout_s)) as client:

            response = await client.post(url, json=payload)
            if hasattr(response, "raise_for_status"):
                response.raise_for_status()
            payload = response.json()

        latency_ms = (time.perf_counter() * 1000) - start_ms
        result = {
            "service": service,
            "status": "ok",
            "latency_ms": latency_ms,
            "payload": response.json(),
            "error": None,
        }

    except httpx.TimeoutException:
        latency_ms = (time.perf_counter() * 1000) - start_ms
        result = {
            "service": service,
            "status": "timeout",
            "latency_ms": latency_ms,
            "payload": None,
            "error": "Request timed out",
        }

    except Exception as e:
        latency_ms = (time.perf_counter() * 1000) - start_ms
        result = {
            "service": service,
            "status": "error",
            "latency_ms": latency_ms,
            "payload": None,
            "error": str(e),
        }

    logger.debug(
        "upstream_call service=%s status=%s latency_ms=%.1f",
        result["service"],
        result["status"],
        result["latency_ms"],
    )
    return result
