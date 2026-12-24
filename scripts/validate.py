#!/usr/bin/env python3
"""Free AI Deals 初版校验脚本。

运行方式：
    python scripts/validate.py data/tools [--check-urls]

- 默认只做本地结构化校验，适合 CI 快速闸门。
- 加 --check-urls 时检查 website、claim_url、source.url、affiliate_url 的可达性；
  网络不可用或超时不会伪造成功。
- 校验失败时退出码非 0；自动合并判断应在全部硬性校验通过后再进行。
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

SLUG_RE = re.compile(r"^[a-z0-9-]+$")
PLACEHOLDER_WORDS = {"待补充", "TODO", "TBD", "占位"}
ABSOLUTE_CLAIMS = ["保证免费", "永久免费", "绝对免费"]
MAX_SOURCE_AGE_HOURS = 72
URL_TIMEOUT_SECONDS = 8
URL_HEADERS = {"User-Agent": "free-ai-deals-validator/0.1"}


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def is_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def check_url(url: str) -> tuple[bool, str]:
    """返回 (是否可达, 说明)。允许 301/302，要求最终落地为 200。"""
    try:
        request = Request(url, headers=URL_HEADERS, method="GET")
        with urlopen(request, timeout=URL_TIMEOUT_SECONDS) as response:
            status = getattr(response, "status", 200)
            return 200 <= status < 400, f"HTTP {status}"
    except URLError as exc:
        return False, f"网络错误：{exc.reason}"
    except TimeoutError:
        return False, "访问超时"
    except Exception as exc:  # noqa: BLE001 - 校验脚本需要把未知异常转成可读失败原因
        return False, f"未知错误：{exc}"


def get_nested(data: dict, dotted: str):
    value = data
    for part in dotted.split("."):
        value = value.get(part) if isinstance(value, dict) else None
    return value


def validate_tool(
    path: Path,
    errors: list[str],
    seen_slugs: set[str],
    seen_sites: set[str],
    check_urls: bool,
):
    try:
        data = load_json(path)
    except json.JSONDecodeError as exc:
        errors.append(f"{path}: JSON 解析失败：{exc}")
        return

    required = [
        "schema_version", "id", "slug", "name", "category", "website",
        "affiliate_url", "free_offer", "pricing", "status", "source",
        "last_verified_at", "seo", "short_description", "claim_steps",
        "disclosure",
    ]
    for field in required:
        if field not in data:
            errors.append(f"{path}: 缺少必填字段 {field}")

    slug = data.get("slug", "")
    if slug and not SLUG_RE.match(slug):
        errors.append(f"{path}: slug 必须为小写 kebab-case：{slug}")
    if slug in seen_slugs:
        errors.append(f"{path}: slug 重复：{slug}")
    seen_slugs.add(slug)

    site = data.get("website", "")
    if site in seen_sites:
        errors.append(f"{path}: website 重复：{site}")
    seen_sites.add(site)

    url_fields = ("website", "affiliate_url", "free_offer.claim_url", "source.url")
    for url_field in url_fields:
        value = get_nested(data, url_field)
        if not value:
            continue
        if not is_url(value):
            errors.append(f"{path}: {url_field} 不是有效 URL：{value}")
        elif check_urls:
            ok, reason = check_url(value)
            if not ok:
                errors.append(f"{path}: {url_field} 不可访问：{value}（{reason}）")

    offer = data.get("free_offer", {})
    quota = offer.get("quota_value")
    if quota is not None and not (0 <= quota <= 100000):
        errors.append(f"{path}: quota_value 超出范围 0-100000：{quota}")

    steps = data.get("claim_steps", [])
    if not isinstance(steps, list) or not (1 <= len(steps) <= 6):
        errors.append(f"{path}: claim_steps 必须为 1-6 条")
    else:
        for step in steps:
            if any(word in step for word in PLACEHOLDER_WORDS):
                errors.append(f"{path}: claim_steps 包含占位词：{step}")

    desc = data.get("short_description", "")
    if isinstance(desc, str) and not (120 <= len(desc) <= 500):
        errors.append(f"{path}: short_description 长度应在 120-500 字，当前 {len(desc)}")
    if any(claim in desc for claim in ABSOLUTE_CLAIMS):
        errors.append(f"{path}: short_description 包含无来源绝对化表述")

    disclosure = data.get("disclosure", "")
    if isinstance(disclosure, str) and len(disclosure) < 10:
        errors.append(f"{path}: disclosure 过短")

    source = data.get("source", {})
    checked_at = source.get("checked_at")
    if checked_at:
        try:
            checked = datetime.fromisoformat(checked_at)
            if checked.tzinfo is None:
                checked = checked.replace(tzinfo=timezone.utc)
            age_hours = (datetime.now(timezone.utc) - checked).total_seconds() / 3600
            if age_hours > MAX_SOURCE_AGE_HOURS:
                errors.append(f"{path}: source.checked_at 超过 {MAX_SOURCE_AGE_HOURS} 小时，需人工确认")
        except ValueError:
            errors.append(f"{path}: checked_at 不是有效日期时间：{checked_at}")

    status = data.get("status")
    expires_at = offer.get("expires_at")
    if expires_at and status != "expired":
        try:
            expires = datetime.fromisoformat(expires_at).date()
            if expires < datetime.now().date():
                errors.append(f"{path}: expires_at 已过期但 status 不是 expired")
        except ValueError:
            errors.append(f"{path}: expires_at 不是有效日期：{expires_at}")


def main() -> int:
    check_urls = "--check-urls" in sys.argv
    data_dir_arg = next((arg for arg in sys.argv[1:] if not arg.startswith("--")), None)
    data_dir = Path(data_dir_arg) if data_dir_arg else Path("data/tools")
    if not data_dir.exists():
        print(f"目录不存在：{data_dir}", file=sys.stderr)
        return 1

    errors: list[str] = []
    seen_slugs: set[str] = set()
    seen_sites: set[str] = set()

    for path in sorted(data_dir.glob("*.json")):
        validate_tool(path, errors, seen_slugs, seen_sites, check_urls)

    if errors:
        print("校验失败：", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    total = len(list(data_dir.glob("*.json")))
    mode = "本地结构化 + URL 可达性" if check_urls else "本地结构化"
    print(f"校验通过（{mode}）：共检查 {total} 个工具文件。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
