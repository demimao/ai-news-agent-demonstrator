import os
import json
import re
from typing import Any, Optional, Union, Dict
from datetime import datetime
from pathlib import Path

import requests
from openai import OpenAI

# ------------------------------------------------------------
# Backend switch
#   - hf      : Hugging Face router (remote, needs HF_TOKEN)
#   - ollama  : local Ollama server (no token, runs on your machine)
# ------------------------------------------------------------
JUDGE_BACKEND = os.getenv("JUDGE_BACKEND", "ollama").strip().lower()

# HF router setup (only required when using remote backend)
HF_TOKEN = os.getenv("HF_TOKEN")
if JUDGE_BACKEND == "hf" and not HF_TOKEN:
    raise RuntimeError("HF_TOKEN not set (required when JUDGE_BACKEND=hf)")

client = None
if JUDGE_BACKEND == "hf":
    client = OpenAI(
        base_url="https://router.huggingface.co/v1",
        api_key=HF_TOKEN,
    )

# Remote models (via HF Inference Providers)
QWEN_MODEL = "Qwen/Qwen2.5-7B-Instruct:together"
MISTRAL_MODEL = "mistralai/Mistral-7B-Instruct-v0.2:featherless-ai"
DEEPSEEK_MODEL = "deepseek-ai/DeepSeek-R1-Distill-Qwen-32B:novita"
# Optional remote Gemma (only used if you ever switch back to HF backend)
GEMMA_MODEL = "google/gemma-2-9b-it"

# Local Ollama models
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
OLLAMA_QWEN_MODEL = os.getenv("OLLAMA_QWEN_MODEL", "qwen2.5:7b-instruct")
OLLAMA_MISTRAL_MODEL = os.getenv("OLLAMA_MISTRAL_MODEL", "mistral:7b-instruct")
OLLAMA_DEEPSEEK_MODEL = os.getenv("OLLAMA_DEEPSEEK_MODEL", "deepseek-r1:8b")
OLLAMA_GEMMA_MODEL = os.getenv("OLLAMA_GEMMA_MODEL", "gemma2:9b")

# Debug output (only written on failure)
DEBUG_DIR = Path(os.getenv("JUDGE_DEBUG_DIR", "data/evaluation/debug"))
DEBUG_DIR.mkdir(parents=True, exist_ok=True)

# Final fallback default (must be valid output)
DEFAULT_SCORES: dict[str, int] = {
    "coherence": 3,
    "consistency": 3,
    "relevance": 3,
    "fluency": 3,
}

# Status labels (for aggregation / QA)
STATUS_SUCCESS = "success"
STATUS_REPAIRED = "repaired"
STATUS_FALLBACK = "fallback"

JUDGE_PROMPT = """
You are a form-filling evaluator for summarization quality.

You will be given a SOURCE text and a SUMMARY. Evaluate the SUMMARY against the SOURCE on four metrics.

Evaluation Criteria (1–5):
- Coherence: The collective quality of all sentences. The summary should be well-structured and well-organized. It should not be a heap of related information, but should build from sentence to sentence to a coherent body of information about a topic. (DUC / Dang, 2005)
- Consistency: The factual alignment between the summary and the source. A factually consistent summary contains only statements that are entailed by the source document. Penalize hallucinated facts or contradictions.
- Fluency: The quality of individual sentences. Sentences should have no formatting problems, capitalization errors, or obviously ungrammatical text (e.g., fragments, missing components) that make the text difficult to read. (DUC / Dang, 2005)
- Relevance: Selection of important content from the source. The summary should include only important information from the source. Penalize redundancies and excess/unimportant information.

Evaluation Steps:
1) Read the SOURCE and identify the main topic and key points.
2) Read the SUMMARY and compare it against the SOURCE.
3) Score each metric strictly according to the criteria above.
4) Use the full 1–5 scale when appropriate; do not default to 3.

Scoring:
- Each score MUST be an integer token in {1,2,3,4,5}.

Return ONLY valid JSON in this exact format:
{
  "coherence": 1|2|3|4|5,
  "consistency": 1|2|3|4|5,
  "relevance": 1|2|3|4|5,
  "fluency": 1|2|3|4|5
}

IMPORTANT:
- Output ONLY the JSON object.
- Do NOT include explanations.
- Do NOT output reasoning, steps, or any other text.
- Do NOT use markdown or code fences.
- If you output anything other than JSON, you fail.

""".strip()


def _extract_first_json_object(text: str) -> Optional[str]:
    """
    Extract the first complete JSON object {...} from text using brace matching.
    This avoids the "first { to last }" bug when multiple JSON objects appear.
    Returns None if not found.
    """
    if not text:
        return None
    start = text.find("{")
    if start == -1:
        return None

    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        else:
            if ch == '"':
                in_str = True
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return text[start:i + 1]
    return None


def _parse_json_strict(text: str) -> Any:
    if text is None:
        raise ValueError("Model returned None content")

    text = text.strip()
    if not text:
        raise ValueError("Model returned empty content")

    # 1) Remove <think>...</think> blocks
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()

    # 2) Remove markdown code fences like ```json ... ```
    text = re.sub(r"```(?:json)?\s*", "", text).replace("```", "").strip()

    # 3) Try direct JSON parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # 4) Extract first complete {...} JSON object (brace matching)
    candidate = _extract_first_json_object(text)
    if candidate:
        return json.loads(candidate)

    # 5) If still failing, show raw content for debugging
    raise ValueError(f"Could not parse JSON. Raw output was:\n{text}")


def _normalize_and_validate_scores(obj: Any) -> dict:
    """
    Ensures we always return:
      {"coherence": int(1..5), "consistency": int(1..5), "relevance": int(1..5), "fluency": int(1..5)}
    """
    if not isinstance(obj, dict):
        raise ValueError(f"Judge JSON is not an object/dict: {type(obj).__name__}")

    # normalize keys: strip + lower
    norm: dict[str, Any] = {}
    for k, v in obj.items():
        kk = k.strip().lower() if isinstance(k, str) else str(k).strip().lower()
        norm[kk] = v

    required = ["coherence", "consistency", "relevance", "fluency"]
    missing = [k for k in required if k not in norm]
    if missing:
        raise KeyError(f"Missing keys: {missing}. Got keys={list(norm.keys())}")

    out: dict[str, int] = {}
    for k in required:
        v = norm[k]

        # Accept "4" as string
        if isinstance(v, str):
            sv = v.strip()
            if sv.isdigit():
                v = int(sv)

        if not isinstance(v, int):
            raise ValueError(f"Value for '{k}' is not int: {repr(norm[k])}")

        if v not in (1, 2, 3, 4, 5):
            raise ValueError(f"Value for '{k}' not in 1..5: {v}")

        out[k] = v

    return out


def _build_prompt(source_text: str, summary_text: str) -> str:
    return (
        f"{JUDGE_PROMPT}\n\n"
        f"SOURCE:\n{source_text.strip()}\n\n"
        f"SUMMARY:\n{summary_text.strip()}"
    )


def _safe_slug(s: str) -> str:
    s = (s or "").strip()
    if not s:
        return "unknown"
    s = re.sub(r"[^a-zA-Z0-9._-]+", "_", s)
    return s[:80] if len(s) > 80 else s


def _run_name_from_path(run_name: Optional[str]) -> Optional[str]:
    """
    Accept either:
      - "001_mega_summary" (already a name)
      - "data/input/001_mega_summary.json" (path)
    and returns a clean stem ("001_mega_summary") when possible.
    """
    if not run_name:
        return None
    raw = run_name.strip()
    if not raw:
        return None

    try:
        p = Path(raw)
        if p.suffix:
            return p.stem
        return raw
    except Exception:
        return raw


def _write_debug_output(
    *,
    backend: str,
    model: str,
    stage: str,
    run_name: Optional[str] = None,
    level: Optional[str] = None,
    article_batch_id: Optional[str] = None,
    cluster_id: Optional[str] = None,
    category: Optional[str] = None,
    text: Optional[str] = None,
) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    rn = _run_name_from_path(run_name)
    run = _safe_slug(rn or "unknown_run")

    lvl = _safe_slug(level or "NA")
    bid = _safe_slug(article_batch_id or "NA")
    cid = _safe_slug(cluster_id or "NA")
    cat = _safe_slug(category or "NA")

    mdl = _safe_slug(model)
    bkd = _safe_slug(backend)
    stg = _safe_slug(stage)

    filename = f"{bkd}_{mdl}_{run}_{lvl}_{bid}_{cid}_{cat}_{stg}_{ts}.txt"
    path = DEBUG_DIR / filename

    payload = text if (text is not None and text.strip()) else "<EMPTY OUTPUT>\n"
    path.write_text(payload, encoding="utf-8")
    return str(path)


def _ollama_chat(
    *,
    model: str,
    messages: list[dict[str, Any]],
    temperature: float,
    max_tokens: int,
) -> str:
    """
    Calls local Ollama chat endpoint.

    Improvements:
    - Force JSON output via `format: "json"` when supported.
    - If Ollama returns an error due to unsupported `format`, retry without it.
    - If `message.content` is empty but `message.thinking` exists, return thinking for debugging.
    """
    payload_with_format = {
        "model": model,
        "messages": messages,
        "stream": False,
        "format": "json",  # try force JSON
        "options": {
            "temperature": temperature,
            "num_predict": max_tokens,
        },
    }

    def _do_post(payload: dict) -> dict:
        resp = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json=payload,
            timeout=180,
        )
        resp.raise_for_status()
        return resp.json()

    try:
        data = _do_post(payload_with_format)
    except Exception:
        # Retry without format if the server rejects it
        payload_no_format = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        data = _do_post(payload_no_format)

    msg = data.get("message") or {}
    content = (msg.get("content") or "").strip()
    thinking = (msg.get("thinking") or "").strip()

    if content:
        return content

    if thinking:
        return (
            "[THINKING_ONLY_OUTPUT]\n"
            "The model did not emit assistant content.\n"
            "Below is the raw reasoning output:\n\n"
            f"{thinking}"
        )

    return ""


def _as_meta_return(
    scores: dict[str, int],
    *,
    status: str,
    debug: Optional[dict] = None,
    error: Optional[str] = None,
) -> dict:
    return {
        "scores": scores,
        "status": status,
        "debug": debug or {},
        "error": error,
    }


def _judge(
    model: str,
    source_text: str,
    summary_text: str,
    *,
    temperature: float = 0,
    max_tokens: int = 200,
    use_system: bool = True,
    repair_max_tokens: int = 120,
    run_name: Optional[str] = None,
    # debug meta (optional)
    level: Optional[str] = None,
    article_batch_id: Optional[str] = None,
    cluster_id: Optional[str] = None,
    category: Optional[str] = None,
    # NEW: allow callers (aggregator) to receive status/debug metadata
    return_meta: bool = False,
) -> Union[dict, Dict[str, Any]]:
    prompt = _build_prompt(source_text, summary_text)

    def _call(messages: list[dict], *, t: float, mt: int, stage: str) -> str:
        try:
            if JUDGE_BACKEND == "ollama":
                return _ollama_chat(model=model, messages=messages, temperature=t, max_tokens=mt)

            if client is None:
                raise RuntimeError("HF client not initialized; set HF_TOKEN or use JUDGE_BACKEND=ollama")

            resp = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=t,
                max_tokens=mt,
            )
            return resp.choices[0].message.content or ""
        except Exception as e:
            dbg_path = _write_debug_output(
                backend=JUDGE_BACKEND,
                model=model,
                stage=f"{stage}_request_error",
                run_name=run_name,
                level=level,
                article_batch_id=article_batch_id,
                cluster_id=cluster_id,
                category=category,
                text=f"{type(e).__name__}: {e}",
            )
            raise RuntimeError(f"{e} (debug saved to {dbg_path})") from e

    # --------------------
    # Attempt 1
    # --------------------
    messages: list[dict[str, str]] = []
    if use_system:
        messages.append({"role": "system", "content": "You are a strict, rubric-based evaluator. Output JSON only."})
    messages.append({"role": "user", "content": prompt})

    try:
        text = _call(messages, t=temperature, mt=max_tokens, stage="attempt1")
    except Exception as e_call:
        # Absolute fallback: never error
        dbg = _write_debug_output(
            backend=JUDGE_BACKEND,
            model=model,
            stage="final_fallback_used_call_error",
            run_name=run_name,
            level=level,
            article_batch_id=article_batch_id,
            cluster_id=cluster_id,
            category=category,
            text=f"CALL ERROR: {type(e_call).__name__}: {e_call}\nReturning DEFAULT_SCORES={DEFAULT_SCORES}",
        )
        scores = dict(DEFAULT_SCORES)
        if return_meta:
            return _as_meta_return(scores, status=STATUS_FALLBACK, debug={"call_error": dbg}, error=str(e_call))
        return scores

    try:
        parsed = _parse_json_strict(text)
        scores = _normalize_and_validate_scores(parsed)
        if return_meta:
            return _as_meta_return(scores, status=STATUS_SUCCESS, debug={}, error=None)
        return scores
    except Exception as e1:
        dbg_path1 = _write_debug_output(
            backend=JUDGE_BACKEND,
            model=model,
            stage="attempt1_raw_output",
            run_name=run_name,
            level=level,
            article_batch_id=article_batch_id,
            cluster_id=cluster_id,
            category=category,
            text=text,
        )

        # --------------------
        # Repair attempt
        # --------------------
        repair_prompt = (
            "Convert the following text into VALID JSON with EXACTLY these keys:\n"
            "coherence, consistency, relevance, fluency\n"
            "Each value must be an integer in {1,2,3,4,5}.\n"
            "Output ONLY the JSON object. No other text.\n\n"
            f"TEXT:\n{text}"
        )
        repair_messages: list[dict[str, str]] = []
        if use_system:
            repair_messages.append({"role": "system", "content": "Output JSON only."})
        repair_messages.append({"role": "user", "content": repair_prompt})

        try:
            text2 = _call(repair_messages, t=0, mt=repair_max_tokens, stage="repair")
        except Exception as e_call2:
            dbg = _write_debug_output(
                backend=JUDGE_BACKEND,
                model=model,
                stage="final_fallback_used_repair_call_error",
                run_name=run_name,
                level=level,
                article_batch_id=article_batch_id,
                cluster_id=cluster_id,
                category=category,
                text=(
                    f"REPAIR CALL ERROR: {type(e_call2).__name__}: {e_call2}\n"
                    f"attempt1_debug={dbg_path1}\nReturning DEFAULT_SCORES={DEFAULT_SCORES}"
                ),
            )
            scores = dict(DEFAULT_SCORES)
            if return_meta:
                return _as_meta_return(
                    scores,
                    status=STATUS_FALLBACK,
                    debug={"attempt1": dbg_path1, "repair_call_error": dbg},
                    error=str(e_call2),
                )
            return scores

        try:
            parsed2 = _parse_json_strict(text2)
            scores = _normalize_and_validate_scores(parsed2)
            if return_meta:
                # repaired success: include attempt1 debug pointer for traceability
                return _as_meta_return(scores, status=STATUS_REPAIRED, debug={"attempt1": dbg_path1}, error=None)
            return scores
        except Exception as e2:
            dbg_path2 = _write_debug_output(
                backend=JUDGE_BACKEND,
                model=model,
                stage="repair_raw_output",
                run_name=run_name,
                level=level,
                article_batch_id=article_batch_id,
                cluster_id=cluster_id,
                category=category,
                text=text2,
            )

            # FINAL FALLBACK: never error; return default neutral scores.
            dbg_final = _write_debug_output(
                backend=JUDGE_BACKEND,
                model=model,
                stage="final_fallback_used",
                run_name=run_name,
                level=level,
                article_batch_id=article_batch_id,
                cluster_id=cluster_id,
                category=category,
                text=(
                    "FINAL FALLBACK USED. Returning DEFAULT_SCORES.\n\n"
                    f"attempt1_debug={dbg_path1}\n"
                    f"repair_debug={dbg_path2}\n"
                    f"attempt1_error={type(e1).__name__}: {e1}\n"
                    f"repair_error={type(e2).__name__}: {e2}\n"
                    f"DEFAULT_SCORES={DEFAULT_SCORES}\n"
                ),
            )

            scores = dict(DEFAULT_SCORES)
            if return_meta:
                return _as_meta_return(
                    scores,
                    status=STATUS_FALLBACK,
                    debug={"attempt1": dbg_path1, "repair": dbg_path2, "final": dbg_final},
                    error=f"attempt1={type(e1).__name__}: {e1} | repair={type(e2).__name__}: {e2}",
                )
            return scores


# Public wrappers (same interface)
def judge_with_qwen(source_text: str, summary_text: str, **kwargs: Any) -> dict:
    chosen = OLLAMA_QWEN_MODEL if JUDGE_BACKEND == "ollama" else QWEN_MODEL
    return _judge(chosen, source_text, summary_text, temperature=0, use_system=True, **kwargs)


def judge_with_mistral(source_text: str, summary_text: str, **kwargs: Any) -> dict:
    chosen = OLLAMA_MISTRAL_MODEL if JUDGE_BACKEND == "ollama" else MISTRAL_MODEL
    return _judge(chosen, source_text, summary_text, temperature=0, use_system=True, **kwargs)


def judge_with_deepseek(source_text: str, summary_text: str, **kwargs: Any) -> dict:
    chosen = OLLAMA_DEEPSEEK_MODEL if JUDGE_BACKEND == "ollama" else DEEPSEEK_MODEL
    # DeepSeek recommends: no system prompt. For local deepseek-r1, also prefer no system.
    return _judge(chosen, source_text, summary_text, temperature=0, use_system=False, **kwargs)


def judge_with_gemma(source_text: str, summary_text: str, **kwargs: Any) -> dict:
    chosen = OLLAMA_GEMMA_MODEL if JUDGE_BACKEND == "ollama" else GEMMA_MODEL
    return _judge(chosen, source_text, summary_text, temperature=0, use_system=True, **kwargs)
