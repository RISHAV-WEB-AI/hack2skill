"""Model evaluation harness: Frontier VLM APIs (Gemini/OpenAI/OpenRouter) + deterministic baselines."""

from __future__ import annotations

import base64
import os
import random
import re
import time
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

import requests

from .schema import VisualTask


def normalize_prediction(raw: str, answer_type: str, choices: List[str]) -> str:
    """Extract canonical token from free-form VLM output."""
    text = raw.strip()
    if not text:
        return ""

    # Check exact match first
    upper = text.upper()
    if upper in [c.upper() for c in choices]:
        for c in choices:
            if c.upper() == upper:
                return c

    if answer_type == "pin_label":
        matches = re.findall(r"\bIN_\d+\b", upper)
        if matches:
            return matches[-1]

    if answer_type == "yes_no":
        matches = re.findall(r"\b(YES|NO)\b", upper)
        if matches:
            return matches[-1]

    if answer_type == "binary":
        matches = re.findall(r"\b([01])\b", upper)
        if matches:
            return matches[-1]

    if answer_type == "integer":
        matches = re.findall(r"\b(\d+)\b", upper)
        if matches:
            return matches[-1]

    # Fallback: last line token
    last = upper.splitlines()[-1].strip(" .,:;`*\"'")
    return last


def _encode_image_b64(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def query_gemini_vlm(
    prompt: str,
    image_path: Optional[str],
    api_key: str,
    model: str = "gemini-2.5-flash",
) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    parts: List[Dict[str, Any]] = [{"text": prompt}]
    if image_path is not None:
        parts.append(
            {
                "inline_data": {
                    "mime_type": "image/png",
                    "data": _encode_image_b64(image_path),
                }
            }
        )
    payload = {
        "contents": [{"parts": parts}],
        "generationConfig": {
            "temperature": 0.0,
            "maxOutputTokens": 2048,
            "thinkingConfig": {"thinkingBudget": 1024},
        },
    }
    for attempt in range(6):
        resp = requests.post(url, json=payload, timeout=60)
        if resp.status_code in (429, 503) and attempt < 5:
            wait_s = 6.0 * (attempt + 1)
            print(f"    [rate-limit {resp.status_code}] sleeping {wait_s:.0f}s...", flush=True)
            time.sleep(wait_s)
            continue
        resp.raise_for_status()
        break
    data = resp.json()
    cands = data.get("candidates", [])
    if not cands:
        return ""
    out_parts = cands[0].get("content", {}).get("parts", [])
    # Skip thought parts if present, keep visible answer text
    visible = [p.get("text", "") for p in out_parts if not p.get("thought")]
    if not visible:
        visible = [p.get("text", "") for p in out_parts]
    return "".join(visible).strip()


def query_openai_compatible_vlm(
    prompt: str,
    image_path: Optional[str],
    api_key: str,
    base_url: str,
    model: str,
) -> str:
    content: List[Dict[str, Any]] = [{"type": "text", "text": prompt}]
    if image_path is not None:
        b64 = _encode_image_b64(image_path)
        content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}})
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": content}],
        "temperature": 0.0,
        "max_tokens": 64,
    }
    resp = requests.post(f"{base_url.rstrip('/')}/chat/completions", headers=headers, json=payload, timeout=45)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"].strip()


def evaluate_baseline_random(tasks: List[VisualTask], seed: int = 42) -> Dict[str, Any]:
    rng = random.Random(seed)
    records = []
    for t in tasks:
        pred = rng.choice(t.choices)
        records.append(
            {
                "task_id": t.task_id,
                "archetype": t.archetype,
                "difficulty": t.difficulty,
                "ground_truth": t.answer,
                "prediction": pred,
                "correct": pred == t.answer,
            }
        )
    return _summarize_eval("Uniform Random Chance", "offline_baseline", records)


def evaluate_baseline_majority(tasks: List[VisualTask]) -> Dict[str, Any]:
    """Blind majority-class baseline per archetype (upper bound for label skew)."""
    by_arch: Dict[str, Counter] = {}
    for t in tasks:
        by_arch.setdefault(t.archetype, Counter())[t.answer] += 1
    major = {arch: cnt.most_common(1)[0][0] for arch, cnt in by_arch.items()}
    records = []
    for t in tasks:
        pred = major[t.archetype]
        records.append(
            {
                "task_id": t.task_id,
                "archetype": t.archetype,
                "difficulty": t.difficulty,
                "ground_truth": t.answer,
                "prediction": pred,
                "correct": pred == t.answer,
            }
        )
    return _summarize_eval("Blind Majority-Class", "offline_baseline", records)


def evaluate_vlm_provider(
    tasks: List[VisualTask],
    provider: str,
    model: str,
    api_key: str,
    blind_text_only: bool = False,
    max_tasks: Optional[int] = None,
) -> Dict[str, Any]:
    """Run live evaluation of a multimodal model (or blind text-only ablation) via API."""
    subset = tasks[:max_tasks] if max_tasks else tasks
    records = []
    for idx, t in enumerate(subset, start=1):
        img = None if blind_text_only else t.image_path
        raw = ""
        err = None
        try:
            if provider == "gemini":
                raw = query_gemini_vlm(t.question, img, api_key=api_key, model=model)
            elif provider == "openrouter":
                raw = query_openai_compatible_vlm(
                    t.question, img, api_key=api_key, base_url="https://openrouter.ai/api/v1", model=model
                )
            elif provider == "openai":
                raw = query_openai_compatible_vlm(
                    t.question, img, api_key=api_key, base_url="https://api.openai.com/v1", model=model
                )
            else:
                raise ValueError(f"Unsupported provider: {provider}")
        except Exception as exc:
            err = re.sub(r"key=[^&\s]+", "key=REDACTED", str(exc))

        pred = normalize_prediction(raw, t.answer_type, t.choices)
        ok = pred == t.answer
        print(f"    [{idx}/{len(subset)}] {t.task_id}: gt={t.answer} pred={pred} ok={ok}" + (f" err={err}" if err else ""), flush=True)
        records.append(
            {
                "task_id": t.task_id,
                "archetype": t.archetype,
                "difficulty": t.difficulty,
                "ground_truth": t.answer,
                "raw_response": raw,
                "prediction": pred,
                "correct": ok,
                "error": err,
            }
        )
        time.sleep(0.5)

    label = f"{model} ({'Blind Text-Only' if blind_text_only else 'Vision+Text'})"
    return _summarize_eval(label, provider, records)


def _summarize_eval(model_label: str, mode: str, records: List[Dict[str, Any]]) -> Dict[str, Any]:
    n = len(records)
    correct = sum(1 for r in records if r["correct"])
    by_arch: Dict[str, Dict[str, Any]] = {}
    by_diff: Dict[str, Dict[str, Any]] = {}

    for r in records:
        a = r["archetype"]
        d = r["difficulty"]
        by_arch.setdefault(a, {"correct": 0, "total": 0})
        by_arch[a]["total"] += 1
        by_arch[a]["correct"] += int(r["correct"])

        by_diff.setdefault(d, {"correct": 0, "total": 0})
        by_diff[d]["total"] += 1
        by_diff[d]["correct"] += int(r["correct"])

    for bucket in list(by_arch.values()) + list(by_diff.values()):
        bucket["accuracy"] = round(bucket["correct"] / max(1, bucket["total"]), 4)

    return {
        "model": model_label,
        "mode": mode,
        "total": n,
        "correct": correct,
        "accuracy": round(correct / max(1, n), 4),
        "by_archetype": by_arch,
        "by_difficulty": by_diff,
        "records": records,
    }


def evaluate_pair_consistency(
    tasks: List[VisualTask],
    base_eval: Dict[str, Any],
    provider: str,
    model: str,
    api_key: str,
    sample_size: int = 10,
) -> Dict[str, Any]:
    """Evaluate a VLM on Counterfactual and Visual Invariance twins for a balanced sample."""
    base_by_id = {r["task_id"]: r for r in base_eval.get("records", [])}
    subset = tasks[:sample_size]
    cf_correct = 0
    cf_flip_consistent = 0
    inv_correct = 0
    inv_consistent = 0
    details: List[Dict[str, Any]] = []

    for t in subset:
        base_rec = base_by_id.get(t.task_id, {})
        base_pred = base_rec.get("prediction", "")
        cf = t.counterfactual_pair or {}
        inv = t.invariance_pair or {}

        cf_pred = ""
        if cf.get("status") == "verified" and cf.get("image_path"):
            try:
                raw_cf = (
                    query_gemini_vlm(cf["question"], cf["image_path"], api_key=api_key, model=model)
                    if provider == "gemini"
                    else ""
                )
                cf_pred = normalize_prediction(raw_cf, t.answer_type, t.choices)
            except Exception:
                cf_pred = ""
            time.sleep(0.3)

        inv_pred = ""
        if inv.get("status") == "verified" and inv.get("image_path"):
            try:
                raw_inv = (
                    query_gemini_vlm(t.question, inv["image_path"], api_key=api_key, model=model)
                    if provider == "gemini"
                    else ""
                )
                inv_pred = normalize_prediction(raw_inv, t.answer_type, t.choices)
            except Exception:
                inv_pred = ""
            time.sleep(0.3)

        cf_ok = cf_pred == cf.get("counterfactual_answer")
        cf_cons = bool(base_rec.get("correct")) and cf_ok
        inv_ok = inv_pred == inv.get("invariance_answer")
        inv_cons = bool(base_rec.get("correct")) and inv_ok

        cf_correct += int(cf_ok)
        cf_flip_consistent += int(cf_cons)
        inv_correct += int(inv_ok)
        inv_consistent += int(inv_cons)

        details.append(
            {
                "task_id": t.task_id,
                "archetype": t.archetype,
                "base_gt": t.answer,
                "base_pred": base_pred,
                "cf_gt": cf.get("counterfactual_answer"),
                "cf_pred": cf_pred,
                "cf_both_correct": cf_cons,
                "inv_gt": inv.get("invariance_answer"),
                "inv_pred": inv_pred,
                "inv_both_correct": inv_cons,
            }
        )

    n = max(1, len(subset))
    return {
        "model": model,
        "sample_size": len(subset),
        "counterfactual_accuracy": round(cf_correct / n, 4),
        "counterfactual_pair_consistency": round(cf_flip_consistent / n, 4),
        "invariance_accuracy": round(inv_correct / n, 4),
        "invariance_pair_consistency": round(inv_consistent / n, 4),
        "details": details,
    }


def detect_available_provider() -> Optional[Tuple[str, str, str]]:
    """Return (provider, model, api_key) if an API key is configured in environment."""
    if os.environ.get("GEMINI_API_KEY"):
        return ("gemini", "gemini-2.5-flash", os.environ["GEMINI_API_KEY"])
    if os.environ.get("OPENROUTER_API_KEY"):
        return ("openrouter", "google/gemini-2.5-flash", os.environ["OPENROUTER_API_KEY"])
    if os.environ.get("OPENAI_API_KEY"):
        return ("openai", "gpt-4o-mini", os.environ["OPENAI_API_KEY"])
    return None
