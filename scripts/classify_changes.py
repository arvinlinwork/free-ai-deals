#!/usr/bin/env python3
"""根据新旧工具 JSON 计算 PR 分级。

输出 JSON：
- auto_merge: 所有变化都是常规字段，且校验通过后可自动合并。
- needs_review: 新增工具/数据源、额度或价格大幅变化、链接风险等，需要人工 merge。
- diffs: 仅展示关键 diff，避免把整篇短说明作为人工闸门主项。

用法：
    python scripts/classify_changes.py old.json new.json
    python scripts/classify_changes.py --old-dir old/ --new-dir data/tools
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

QUOTA_CHANGE_LIMIT = 0.20
PRICE_CHANGE_LIMIT = 0.20
REVIEW_FIELDS = {"id", "slug", "name", "category", "website", "status"}
REVIEW_NESTED_FIELDS = {
    "free_offer.claim_url": "兑换链接",
    "affiliate_url": "引流链接",
}
KEY_DIFF_FIELDS = {
    "name", "status", "quota_value", "quota_unit", "paid_from",
    "currency", "expires_at", "claim_url", "affiliate_url",
}


def load_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) and data.get("schema_version") else None


def get_nested(data: dict[str, Any], dotted: str) -> Any:
    value: Any = data
    for part in dotted.split("."):
        value = value.get(part) if isinstance(value, dict) else None
    return value


def safe_ratio(old: Any, new: Any) -> float | None:
    if old in (None, 0) or new is None:
        return None
    try:
        return abs(float(new) - float(old)) / float(old)
    except (TypeError, ValueError):
        return None


def classify_one(old: dict | None, new: dict) -> tuple[str, list[str]]:
    if old is None:
        return "needs_review", ["新增工具，需人工确认数据源、额度和链接。"]

    reasons: list[str] = []
    quota_old = old.get("free_offer", {}).get("quota_value")
    quota_new = new.get("free_offer", {}).get("quota_value")
    quota_ratio = safe_ratio(quota_old, quota_new)
    if quota_ratio is not None and quota_ratio >= QUOTA_CHANGE_LIMIT:
        reasons.append(f"额度变化超过 {QUOTA_CHANGE_LIMIT:.0%}，需人工确认。")

    price_old = old.get("pricing", {}).get("paid_from")
    price_new = new.get("pricing", {}).get("paid_from")
    price_ratio = safe_ratio(price_old, price_new)
    if price_ratio is not None and price_ratio >= PRICE_CHANGE_LIMIT:
        reasons.append(f"付费起价变化超过 {PRICE_CHANGE_LIMIT:.0%}，需人工确认。")

    for field in REVIEW_FIELDS:
        if old.get(field) != new.get(field):
            reasons.append(f"关键字段 {field} 发生变化。")

    for dotted, label in REVIEW_NESTED_FIELDS.items():
        old_value = get_nested(old, dotted)
        new_value = get_nested(new, dotted)
        if old_value != new_value:
            reasons.append(f"{label}发生变化，需人工确认链接风险。")

    old_offer_text = json.dumps(old.get("free_offer", {}), ensure_ascii=False)
    new_offer_text = json.dumps(new.get("free_offer", {}), ensure_ascii=False)
    old_review = "人工复核" in old_offer_text or "manual_review" in old_offer_text
    new_review = "人工复核" in new_offer_text or "manual_review" in new_offer_text
    if new_review and not old_review:
        reasons.append("数据源新增人工复核标记，不能自动合并。")

    if reasons:
        return "needs_review", reasons
    return "auto_merge", ["常规字段变动，硬性校验通过后可自动合并。"]


def build_diff(old: dict | None, new: dict) -> dict[str, Any]:
    if old is None:
        return {"status": "added", "fields": {k: new.get(k) for k in KEY_DIFF_FIELDS if k in new}}

    fields: dict[str, Any] = {}
    flat_old = {
        "name": old.get("name"),
        "status": old.get("status"),
        "quota_value": old.get("free_offer", {}).get("quota_value"),
        "quota_unit": old.get("free_offer", {}).get("quota_unit"),
        "paid_from": old.get("pricing", {}).get("paid_from"),
        "currency": old.get("pricing", {}).get("currency"),
        "expires_at": old.get("free_offer", {}).get("expires_at"),
        "claim_url": old.get("free_offer", {}).get("claim_url"),
        "affiliate_url": old.get("affiliate_url"),
    }
    flat_new = {
        "name": new.get("name"),
        "status": new.get("status"),
        "quota_value": new.get("free_offer", {}).get("quota_value"),
        "quota_unit": new.get("free_offer", {}).get("quota_unit"),
        "paid_from": new.get("pricing", {}).get("paid_from"),
        "currency": new.get("pricing", {}).get("currency"),
        "expires_at": new.get("free_offer", {}).get("expires_at"),
        "claim_url": new.get("free_offer", {}).get("claim_url"),
        "affiliate_url": new.get("affiliate_url"),
    }
    for key in KEY_DIFF_FIELDS:
        if flat_old.get(key) != flat_new.get(key):
            fields[key] = {"old": flat_old.get(key), "new": flat_new.get(key)}
    return {"status": "changed", "fields": fields}


def main() -> int:
    args = sys.argv[1:]
    if "--old-dir" in args and "--new-dir" in args:
        old_dir = Path(args[args.index("--old-dir") + 1])
        new_dir = Path(args[args.index("--new-dir") + 1])
        old_map = {p.stem: d for p, d in ((p, load_json(p)) for p in old_dir.glob("*.json")) if d}
        new_map = {p.stem: d for p, d in ((p, load_json(p)) for p in new_dir.glob("*.json")) if d}
    elif len(args) == 2:
        old_path, new_path = Path(args[0]), Path(args[1])
        old_map = {old_path.stem: load_json(old_path)}
        new_map = {new_path.stem: load_json(new_path)}
    else:
        print("用法见脚本注释。", file=sys.stderr)
        return 1

    result = {"auto_merge": True, "items": []}
    for slug, new in new_map.items():
        old = old_map.get(slug)
        decision, reasons = classify_one(old, new)
        if decision == "needs_review":
            result["auto_merge"] = False
        result["items"].append({"slug": slug, "decision": decision, "reasons": reasons, "diff": build_diff(old, new)})

    for slug in old_map.keys() - new_map.keys():
        result["auto_merge"] = False
        result["items"].append({"slug": slug, "decision": "needs_review", "reasons": ["工具被移除，需人工确认。"], "diff": {"status": "removed"}})

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
