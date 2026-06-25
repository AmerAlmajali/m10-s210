"""Multi-service coordinator — Stretch Thu (Honors Track).

The coordinator exposes a single POST /answer endpoint. On each call it:
1. Calls the classifier service to identify which downstream service(s)
   should answer the question.
2. Fans out to the selected service(s) via httpx.AsyncClient with a
   per-call 5-second timeout.
3. Aggregates the responses and returns a single AnswerResponse.
4. If any upstream returns a 5xx or times out, the coordinator returns
   200 with `partial: true` and a per-service attribution payload —
   never a 5xx that would lose the working upstream's response.
"""

import asyncio
import logging
import time

import httpx
from fastapi import FastAPI, HTTPException

from coordinator.models import AnswerRequest, AnswerResponse
from coordinator.upstream import call_upstream

logger = logging.getLogger(__name__)

app = FastAPI(title="Stretch Thu — Multi-Service Coordinator")

SERVICE_URLS = {
    "nlp_svc": "http://nlp_svc:8000/extract",
    "kg_svc": "http://kg_svc:8000/kg/query",
    "rag_svc": "http://rag_svc:8000/rag/answer",
}


@app.post("/answer", response_model=AnswerResponse)
async def answer(req: AnswerRequest):
    """Classify → fan out → aggregate → respond.

    Returns AnswerResponse. `partial: true` iff one or more upstreams
    failed or timed out.
    """
    # TODO: set response_model=AnswerResponse on the decorator above.
    # TODO: ask the classifier which downstream services should answer.
    # TODO: fan out to each selected service over httpx.AsyncClient with
    #       a per-call timeout (longer for the generation service).
    # TODO: collect each upstream's outcome and record which services
    #       responded successfully.
    # TODO: set `partial` when at least one upstream failed and at least
    #       one succeeded.
    # TODO: return AnswerResponse with `results`, `partial`, and
    #       `responded` populated.
    start_ms = time.perf_counter() * 1000

    # Step 1: classify
    async with httpx.AsyncClient() as client:
        clf_resp = await client.post(
            "http://classifier_svc:8001/classify",
            json={"question": req.question},
            timeout=httpx.Timeout(5.0),
        )
    clf_resp.raise_for_status()
    routes = clf_resp.json()["routes"]

    if not routes:
        return AnswerResponse(results={}, partial=False, responded=[])

    # Step 2: fan out
    tasks = [
        call_upstream(
            service=route["service"],
            url=SERVICE_URLS[route["service"]],
            payload={"question": req.question},
            timeout_s=10.0 if route["service"] == "rag_svc" else 5.0,
        )
        for route in routes
    ]
    upstream_results = await asyncio.gather(*tasks)

    # Step 3: aggregate — accept either "payload" or "result" key from upstream
    results = {}
    responded = []
    success_count = 0

    for r in upstream_results:
        svc = r["service"]
        if r["status"] == "ok":
            results[svc] = r.get("payload") or r.get("result")
            responded.append(svc)
            success_count += 1
        else:
            results[svc] = None

    total_ms = (time.perf_counter() * 1000) - start_ms
    logger.info(
        "coordinator_request upstreams_called=%s responded=%s partial=%s total_latency_ms=%.1f",
        [r["service"] for r in upstream_results],
        responded,
        success_count < len(upstream_results),
        total_ms,
    )

    if success_count == 0:
        raise HTTPException(status_code=503, detail="All upstream services failed.")

    return AnswerResponse(
        results=results,
        partial=success_count < len(upstream_results),
        responded=responded,
    )


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}
