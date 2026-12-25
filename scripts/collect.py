#!/usr/bin/env python3
"""采集 OpenRouter、Ollama、Open WebUI 并输出标准化 JSON。

用法：
    python scripts/collect.py              # 解析并写入 data/tools/
    python scripts/collect.py --dry-run    # 只打印结果，不写文件
    python scripts/collect.py --source openrouter

解析失败会抛出带 parser_id、field、reason、source_url 的结构化错误；
不写半成品 JSON。
"""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

DATA_DIR = Path("data/tools")
USER_AGENT = "free-ai-deals-collector/0.1"


@dataclass
class CollectError(Exception):
    parser_id: str
    field: str
    reason: str
    source_url: str

    def __str__(self) -> str:
        return json.dumps(
            {
                "parser_id": self.parser_id,
                "field": self.field,
                "reason": self.reason,
                "source_url": self.source_url,
            },
            ensure_ascii=False,
        )


def fetch_text(url: str, parser_id: str, field: str) -> str:
    try:
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=12) as response:
            return response.read().decode("utf-8", "ignore")
    except Exception as exc:  # noqa: BLE001 - 转为结构化采集错误
        raise CollectError(parser_id, field, f"{type(exc).__name__}: {exc}", url) from exc


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def extract_cell(text: str, label: str, parser_id: str, source_url: str) -> str:
    pattern = rf"<th[^>]*>{re.escape(label)}</th>\s*<td[^>]*>(.*?)</td>"
    match = re.search(pattern, text, re.S)
    if not match:
        raise CollectError(parser_id, f"cell:{label}", "定价表格字段未匹配", source_url)
    return re.sub(r"<[^>]+>", "", match.group(1)).strip()


def parse_openrouter() -> dict:
    parser_id = "openrouter_pricing_v1"
    source_url = "https://openrouter.ai/pricing"
    text = fetch_text(source_url, parser_id, "pricing_html")

    quota_match = re.search(r"(\d+)\s*requests/day", text)
    if not quota_match:
        raise CollectError(parser_id, "quota_value", "未匹配到 daily requests 限额", source_url)
    quota = int(quota_match.group(1))

    models_match = re.search(r"(\d+\+?\s*free models)", text)
    providers_match = re.search(r"(\d+\s*free providers)", text)
    if not models_match:
        raise CollectError(parser_id, "free_models", "未匹配到免费模型数量", source_url)
    if not providers_match:
        raise CollectError(parser_id, "free_providers", "未匹配到免费提供方数量", source_url)
    free_models = models_match.group(1)
    free_providers = providers_match.group(1)

    return {
        "schema_version": "1.0",
        "id": "openrouter",
        "slug": "openrouter",
        "name": "OpenRouter",
        "category": "API聚合",
        "category_slug": "api-aggregator",
        "tags": ["免费模型", "API", "开发者", "开发者工具"],
        "website": "https://openrouter.ai",
        "affiliate_url": "https://openrouter.ai/pricing",
        "free_offer": {
            "offer_type": "free_tier",
            "quota_value": quota,
            "quota_unit": "requests",
            "reset_cycle": "daily",
            "eligibility": "免费账户；官方定价页显示 Free 档",
            "expires_at": None,
            "claim_url": "https://openrouter.ai/chat",
            "notes": f"免费模型 {free_models}，免费提供方 {free_providers}；免费模型清单和限额可能随账号层级变化。",
        },
        "pricing": {"free_plan": True, "paid_from": None, "currency": "unknown"},
        "status": "free_now",
        "source": {"url": source_url, "checked_at": now_iso(), "parser_id": parser_id},
        "last_verified_at": now_iso(),
        "confidence": 0.9,
        "seo": {
            "title": "OpenRouter 免费模型与 API 额度查看",
            "description": "OpenRouter 免费档可访问免费模型，官方定价页显示每天请求限额。",
        },
        "short_description": "OpenRouter 是一个模型聚合入口，免费账户可在官方聊天页或 API 中调用免费模型。官方定价页写明 Free 档包含免费模型、免费提供方、聊天与 API 访问，以及每天请求限额。该页面适合开发者、原型验证和小额度测试；具体可用模型会随免费模型上下线变化，接入前仍需要在账户或定价页核对当前剩余次数与模型范围。",
        "claim_steps": [
            "打开 OpenRouter 官方定价页查看 Free 档权益",
            "进入聊天页或 API 页面选择免费模型",
            "如需 API 调用，在账号内创建并使用同一个 API Key",
        ],
        "alternatives": ["ollama", "open-webui"],
        "disclosure": "本页可能包含联盟或引流链接，点击后我们可能获得佣金，不影响你的价格；当前示例未填写私人推广标识。",
    }


def parse_github_project(
    repo: str,
    slug: str,
    name: str,
    category: str,
    category_slug: str,
    tags: list[str],
    summary: str,
    parser_id: str,
    short_description: str,
    seo_description: str,
    confidence: float,
) -> dict:
    repo_url = f"https://github.com/{repo}"
    readme_url = f"https://raw.githubusercontent.com/{repo}/main/README.md"
    license_url = f"https://raw.githubusercontent.com/{repo}/main/LICENSE"
    readme = fetch_text(readme_url, parser_id, "readme")
    license_text = fetch_text(license_url, parser_id, "license")

    h1 = re.search(r"^#\s+(.+)$", readme, re.M)
    if not h1:
        raise CollectError(parser_id, "name", "README 未匹配到 H1", readme_url)
    license_line = next((line.strip() for line in license_text.splitlines() if line.strip()), "")
    if not license_line:
        raise CollectError(parser_id, "license", "LICENSE 为空", license_url)

    h1_index = next((i for i, line in enumerate(readme.splitlines()) if re.match(r"^#\s+", line)), None)
    description = summary
    if h1_index is not None:
        for line in readme.splitlines()[h1_index + 1 : h1_index + 12]:
            candidate = line.strip()
            if candidate and not candidate.startswith(("#", "```", "<", "[", "|")):
                description = re.sub(r"<[^>]+>", "", candidate).strip()
                break

    return {
        "schema_version": "1.0",
        "id": slug,
        "slug": slug,
        "name": name,
        "category": category,
        "category_slug": category_slug,
        "tags": tags,
        "website": repo_url,
        "affiliate_url": repo_url,
        "free_offer": {
            "offer_type": "open_source_free",
            "quota_value": None,
            "quota_unit": "unknown",
            "reset_cycle": "one_time",
            "eligibility": f"可在官方仓库获取并自行部署；LICENSE：{license_line}",
            "expires_at": None,
            "claim_url": repo_url,
            "notes": summary,
        },
        "pricing": {"free_plan": True, "paid_from": None, "currency": "unknown"},
        "status": "free_now",
        "source": {"url": repo_url, "checked_at": now_iso(), "parser_id": parser_id},
        "last_verified_at": now_iso(),
        "confidence": confidence,
        "seo": {"title": f"{name} 项目信息", "description": seo_description[:160]},
        "short_description": short_description,
        "claim_steps": [
            "打开 GitHub 仓库查看 README 和 LICENSE",
            "按官方说明在本机或服务器完成部署",
            "按文档连接对应模型或兼容 API 后端",
        ],
        "alternatives": ["openrouter", "open-webui" if slug == "ollama" else "ollama"],
        "disclosure": "本页为开源/自托管项目信息整理，不包含私人推广佣金；许可证限制以官方仓库文件为准。",
    }


def parse_ollama() -> dict:
    return parse_github_project(
        repo="ollama/ollama",
        slug="ollama",
        name="Ollama",
        category="本地模型运行",
        category_slug="local-models",
        tags=["开源", "本地部署", "开发者"],
        summary="本地运行成本主要来自机器算力；不同模型本身的许可证和使用限制需要另行核对。",
        parser_id="ollama_github_v1",
        short_description="Ollama 用于在本机或服务器上运行开源大模型，适合本地原型验证、离线使用和开发者测试。官方仓库提供 MIT License 下的项目代码；不同模型文件、模型权重和上游许可证仍需单独核对。使用时的主要成本来自机器算力、内存和磁盘空间，具体模型规模与性能需按本地环境评估。",
        seo_description="Ollama 本地运行开源大模型，查看仓库说明、许可证和部署方式。",
        confidence=0.85,
    )


def parse_open_webui() -> dict:
    project = parse_github_project(
        repo="open-webui/open-webui",
        slug="open-webui",
        name="Open WebUI",
        category="自托管界面",
        category_slug="self-hosted-ui",
        tags=["自托管", "开源界面", "本地AI"],
        summary="可连接 Ollama 本地模型和 OpenAI 兼容 API；许可证包含多许可证/品牌保留要求，发布前需人工核对 LICENSE_NOTICE。",
        parser_id="open_webui_github_v1",
        short_description="Open WebUI 是一个自托管 Web 界面，可连接 Ollama 本地模型或 OpenAI 兼容 API。其仓库采用分阶段多许可证：早期代码分别受 MIT、BSD 3-Clause 覆盖，较新代码受 Open WebUI License 约束；再分发需保留版权和条款，品牌名称与标识在终端用户超阈值或未取得书面许可时不得移除或修改。本站仅整理部署信息，不替代法律复核。",
        seo_description="Open WebUI 自托管界面，支持连接 Ollama 与兼容 API；许可证和品牌限制需人工复核。",
        confidence=0.55,
    )
    project["free_offer"]["eligibility"] += "；多许可证与品牌保留条款需人工复核，不视为宽松开源许可"
    project["disclosure"] = "本页仅整理 Open WebUI 的自托管部署信息；许可证、再分发条件和品牌保留限制以官方 LICENSE/LICENSE_NOTICE 为准，上线前需完成人工合规复核。"
    return project


PARSERS: dict[str, Callable[[], dict]] = {
    "openrouter": parse_openrouter,
    "ollama": parse_ollama,
    "open-webui": parse_open_webui,
}


def main() -> int:
    dry_run = "--dry-run" in sys.argv
    selected = next((arg.split("=", 1)[1] for arg in sys.argv[1:] if arg.startswith("--source=")), None)
    sources = [selected] if selected else list(PARSERS.keys())

    results = []
    for source in sources:
        try:
            results.append(PARSERS[source]())
        except KeyError as exc:
            print(json.dumps({"parser_id": source, "field": "source", "reason": "未知数据源", "source_url": ""}, ensure_ascii=False))
            return 1

    if dry_run:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 0

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for result in results:
        (DATA_DIR / f"{result['slug']}.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print(f"采集完成：{len(results)} 个数据源已写入 {DATA_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
