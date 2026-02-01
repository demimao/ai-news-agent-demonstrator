"""
run_debug_speed_http.py
=======================
HTTP speed/debug runner for:
- POST /cluster_create
- POST /cluster_summarize

Uses input raw crawler data from:
  data/debug_speed/articles.json

Calls a RUNNING server via HTTP (realistic end-to-end timing).
Saves outputs + timings under data/debug_speed/.

Outputs:
- data/debug_speed/cluster_create_http_output.json
- data/debug_speed/cluster_summarize_http_output.json
- data/debug_speed/http_timings.json
- data/debug_speed/debug_speed_http.log
"""

from __future__ import annotations

import asyncio
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from api.schemas import Article


DATA_PATH = Path("data/debug_speed/articles.json")
DEBUG_OUT_DIR = Path("data/debug_speed")
LOG_PATH = DEBUG_OUT_DIR / "debug_speed_http.log"

# Change this if your server runs elsewhere
BASE_URL = "http://127.0.0.1:8000"


def setup_logging() -> None:
    DEBUG_OUT_DIR.mkdir(parents=True, exist_ok=True)

    fmt = "%(asctime)s.%(msecs)03d %(levelname)s %(name)s: %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"

    root = logging.getLogger()
    root.setLevel(logging.INFO)

    if root.handlers:
        root.handlers.clear()

    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter(fmt=fmt, datefmt=datefmt))

    fh = logging.FileHandler(LOG_PATH, mode="a", encoding="utf-8")
    fh.setLevel(logging.INFO)
    fh.setFormatter(logging.Formatter(fmt=fmt, datefmt=datefmt))

    root.addHandler(ch)
    root.addHandler(fh)

    logging.getLogger(__name__).info(f"[RUNNER] Logging enabled. File: {LOG_PATH.resolve()}")


def hb(msg: str) -> None:
    logging.getLogger(__name__).info(f"[HEARTBEAT] {msg}")


def tnow() -> float:
    return time.perf_counter()


def save_json(path: Path, obj: Any) -> None:
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def load_articles(limit: Optional[int] = None) -> List[Article]:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Missing file: {DATA_PATH.resolve()}")

    raw = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("articles.json must be a JSON array of article objects")

    if limit is not None:
        raw = raw[:limit]

    articles: List[Article] = []
    for i, a in enumerate(raw):
        articles.append(
            Article(
                id=str(a.get("id") or a.get("url") or f"debug_{i}"),
                title=str(a.get("title") or ""),
                body=str(a.get("body") or a.get("content") or a.get("text") or ""),
                language=str(a.get("language") or a.get("lang") or "en"),
            )
        )
    return articles


async def post_json_with_ttfb(
    client: httpx.AsyncClient,
    url: str,
    payload: Dict[str, Any],
) -> Dict[str, Any]:
    """
    POST JSON and measure:
    - ttfb_seconds: time to first response bytes (headers+first chunk)
    - total_seconds: total time until full body read
    Returns:
    - {"status_code":..., "json":..., "ttfb_seconds":..., "total_seconds":..., "bytes":...}
    """
    t_start = tnow()
    ttfb: Optional[float] = None
    chunks: List[bytes] = []
    total_bytes = 0

    # Use streaming so we can measure TTFB accurately
    async with client.stream("POST", url, json=payload) as resp:
        # headers are available after connect; reading first chunk gives TTFB signal
        async for chunk in resp.aiter_bytes():
            if ttfb is None:
                ttfb = tnow() - t_start
            chunks.append(chunk)
            total_bytes += len(chunk)

        total = tnow() - t_start

        # If server returned empty body (shouldn't), set ttfb to total
        if ttfb is None:
            ttfb = total

        content = b"".join(chunks)

        # Raise for HTTP errors, but include body for debugging
        if resp.status_code >= 400:
            body_preview = content[:500].decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {resp.status_code} from {url}. Body preview: {body_preview}")

        # Parse JSON
        data = json.loads(content.decode("utf-8"))

        return {
            "status_code": resp.status_code,
            "json": data,
            "ttfb_seconds": ttfb,
            "total_seconds": total,
            "bytes": total_bytes,
        }


async def main() -> None:
    setup_logging()
    logger = logging.getLogger(__name__)

    request_id = "debug_speed_http"
    limit = None  # REALISTIC: use all articles

    # Load data
    articles = load_articles(limit=limit)
    hb(f"Loaded {len(articles)} articles from {DATA_PATH}")

    # Quick server sanity
    hb(f"Checking server: {BASE_URL}/docs")
    async with httpx.AsyncClient(timeout=10) as check_client:
        r = await check_client.get(f"{BASE_URL}/docs")
        if r.status_code != 200:
            raise RuntimeError(f"Server not healthy: GET /docs -> {r.status_code}")
    hb("Server OK")

    # Build cluster_create payload
    create_payload = {
        "request_id": request_id,
        "articles": [a.model_dump() for a in articles],
        "min_cluster_size": 2,
        "method": "hdbscan",
    }

    # Use long timeout for realistic end-to-end (LLM can be slow)
    timeout = httpx.Timeout(connect=30.0, read=3600.0, write=3600.0, pool=3600.0)

    timings: Dict[str, Any] = {
        "base_url": BASE_URL,
        "request_id": request_id,
        "articles": len(articles),
    }

    async with httpx.AsyncClient(timeout=timeout) as client:
        # -------------------
        # [1] /cluster_create
        # -------------------
        hb("POST /cluster_create (real HTTP)")
        res_create = await post_json_with_ttfb(client, f"{BASE_URL}/cluster_create", create_payload)

        create_resp = res_create["json"]
        timings["cluster_create"] = {
            "ttfb_seconds": res_create["ttfb_seconds"],
            "total_seconds": res_create["total_seconds"],
            "bytes": res_create["bytes"],
            "status_code": res_create["status_code"],
            "total_clusters": create_resp.get("total_clusters"),
            "total_articles": create_resp.get("total_articles"),
        }

        out_create = DEBUG_OUT_DIR / "cluster_create_http_output.json"
        save_json(out_create, create_resp)
        hb(f"Saved /cluster_create output -> {out_create}")

        # -----------------------
        # Build /cluster_summarize
        # -----------------------
        clusters = create_resp.get("clusters") or []
        if not clusters:
            raise RuntimeError("No clusters returned by /cluster_create; cannot continue.")

        article_summaries = create_resp.get("article_summaries") or {}

        # REALISTIC: summarize ALL clusters returned
        cluster_inputs = [
            {"cluster_id": str(c["cluster_id"]), "article_ids": c["article_ids"]}
            for c in clusters
        ]

        summarize_payload = {
            "request_id": request_id,
            "clusters": cluster_inputs,
            "articles": [a.model_dump() for a in articles],
            "article_summaries": article_summaries,
        }

        # -----------------------
        # [2] /cluster_summarize
        # -----------------------
        hb(f"POST /cluster_summarize for ALL clusters (count={len(cluster_inputs)})")
        res_sum = await post_json_with_ttfb(client, f"{BASE_URL}/cluster_summarize", summarize_payload)

        sum_resp = res_sum["json"]
        timings["cluster_summarize"] = {
            "ttfb_seconds": res_sum["ttfb_seconds"],
            "total_seconds": res_sum["total_seconds"],
            "bytes": res_sum["bytes"],
            "status_code": res_sum["status_code"],
            "cluster_count": sum_resp.get("cluster_count"),
        }

        out_sum = DEBUG_OUT_DIR / "cluster_summarize_http_output.json"
        save_json(out_sum, sum_resp)
        hb(f"Saved /cluster_summarize output -> {out_sum}")

    # Save timings
    out_timings = DEBUG_OUT_DIR / "http_timings.json"
    save_json(out_timings, timings)
    hb(f"Saved HTTP timings -> {out_timings}")

    # Print quick summary
    logger.info("=== HTTP timing summary ===")
    logger.info(f"/cluster_create:    ttfb={timings['cluster_create']['ttfb_seconds']:.3f}s "
                f"total={timings['cluster_create']['total_seconds']:.3f}s "
                f"bytes={timings['cluster_create']['bytes']}")
    logger.info(f"/cluster_summarize: ttfb={timings['cluster_summarize']['ttfb_seconds']:.3f}s "
                f"total={timings['cluster_summarize']['total_seconds']:.3f}s "
                f"bytes={timings['cluster_summarize']['bytes']}")

    hb("Done.")


if __name__ == "__main__":
    asyncio.run(main())
