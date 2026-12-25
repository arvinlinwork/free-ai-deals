#!/usr/bin/env python3
"""采集已核验 AI 工具并输出标准化 JSON。

用法：
    python scripts/collect.py              # 解析并写入 data/tools/
    python scripts/collect.py --dry-run    # 只打印结果，不写文件
    python scripts/collect.py --source=openrouter

解析失败会抛出带 parser_id、field、reason、source_url 的结构化错误；
不写半成品 JSON。额度、价格和许可证以官方页面/仓库为准。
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


def github_raw(repo: str, filename: str, branches: list[str], parser_id: str, field: str) -> str:
    errors: list[str] = []
    for branch in branches:
        url = f"https://raw.githubusercontent.com/{repo}/{branch}/{filename}"
        try:
            return fetch_text(url, parser_id, field)
        except CollectError as exc:
            errors.append(str(exc))
    raise CollectError(parser_id, field, "全部分支均读取失败；" + " | ".join(errors), f"https://github.com/{repo}")


def parse_verified_web_record(record: dict, parser_id: str, required_markers: list[str] | None = None) -> dict:
    source_url = record["source"]["url"]
    text = fetch_text(source_url, parser_id, "official_page").lower()
    missing = [marker for marker in (required_markers or []) if marker.lower() not in text]
    if missing:
        raise CollectError(parser_id, "official_markers", f"官方页面缺少标记：{missing}", source_url)

    result = json.loads(json.dumps(record, ensure_ascii=False))
    result["source"] = {"url": source_url, "checked_at": now_iso(), "parser_id": parser_id}
    result["last_verified_at"] = now_iso()
    return result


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

    return {
        "schema_version": "1.0",
        "id": "openrouter",
        "slug": "openrouter",
        "name": "OpenRouter",
        "category": "API 与开发者",
        "category_slug": "api-developers",
        "tags": ["免费模型", "API", "开发者", "开发者工具"],
        "website": "https://openrouter.ai",
        "free_offer": {
            "offer_type": "free_tier",
            "quota_value": quota,
            "quota_unit": "requests",
            "reset_cycle": "daily",
            "eligibility": "免费账户；官方定价页显示 Free 档",
            "expires_at": None,
            "claim_url": "https://openrouter.ai/chat",
            "notes": f"免费模型 {models_match.group(1)}，免费提供方 {providers_match.group(1)}；免费模型清单和限额可能随账号层级变化。",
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
        "alternatives": ["groq", "localai"],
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
    alternatives: list[str],
    branches: list[str] | None = None,
) -> dict:
    branches = branches or ["main", "master"]
    repo_url = f"https://github.com/{repo}"
    readme = github_raw(repo, "README.md", branches, parser_id, "readme")
    license_text = github_raw(repo, "LICENSE", branches, parser_id, "license")

    license_line = next((line.strip() for line in license_text.splitlines() if line.strip()), "")
    if not license_line:
        raise CollectError(parser_id, "license", "LICENSE 为空", repo_url)

    return {
        "schema_version": "1.0",
        "id": slug,
        "slug": slug,
        "name": name,
        "category": category,
        "category_slug": category_slug,
        "tags": tags,
        "website": repo_url,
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
        "alternatives": alternatives,
    }


def parse_ollama() -> dict:
    return parse_github_project(
        repo="ollama/ollama",
        slug="ollama",
        name="Ollama",
        category="本地推理",
        category_slug="local-inference",
        tags=["开源", "本地部署", "开发者"],
        summary="本地运行成本主要来自机器算力；不同模型本身的许可证和使用限制需要另行核对。",
        parser_id="ollama_github_v1",
        short_description="Ollama 用于在本机或服务器上运行开源大模型，适合本地原型验证、离线使用和开发者测试。官方仓库提供 MIT License 下的项目代码；不同模型文件、模型权重和上游许可证仍需单独核对。使用时的主要成本来自机器算力、内存和磁盘空间，具体模型规模与性能需按本地环境评估。",
        seo_description="Ollama 本地运行开源大模型，查看仓库说明、许可证和部署方式。",
        confidence=0.85,
        alternatives=["llama-cpp", "localai"],
    )


def parse_open_webui() -> dict:
    project = parse_github_project(
        repo="open-webui/open-webui",
        slug="open-webui",
        name="Open WebUI",
        category="自托管应用",
        category_slug="self-hosted-apps",
        tags=["自托管", "开源界面", "本地AI"],
        summary="可连接 Ollama 本地模型和 OpenAI 兼容 API；许可证包含多许可证/品牌保留要求，发布前需人工核对 LICENSE_NOTICE。",
        parser_id="open_webui_github_v1",
        short_description="Open WebUI 是一个自托管 Web 界面，可连接 Ollama 本地模型或 OpenAI 兼容 API。其仓库采用分阶段多许可证：早期代码分别受 MIT、BSD 3-Clause 覆盖，较新代码受 Open WebUI License 约束；再分发需保留版权和条款，品牌名称与标识在终端用户超阈值或未取得书面许可时不得移除或修改。本站仅整理部署信息，不替代法律复核。",
        seo_description="Open WebUI 自托管界面，支持连接 Ollama 与兼容 API；许可证和品牌限制需人工复核。",
        confidence=0.55,
        alternatives=["librechat", "anything-llm"],
    )
    project["free_offer"]["eligibility"] += "；多许可证与品牌保留条款需人工复核，不视为宽松开源许可"
    return project


def parse_claude() -> dict:
    record = {
        "schema_version": "1.0",
        "id": "claude",
        "slug": "claude",
        "name": "Claude",
        "category": "聊天助手",
        "category_slug": "chat-assistants",
        "tags": ["对话助手", "网页版", "代码辅助"],
        "website": "https://claude.ai",
        "free_offer": {
            "offer_type": "free_tier",
            "quota_value": None,
            "quota_unit": "unknown",
            "reset_cycle": "unknown",
            "eligibility": "免费账户；官方定价页列出 Free 档，标注 Free for everyone",
            "expires_at": None,
            "claim_url": "https://claude.ai",
            "notes": "Free 档包含网页/移动端对话、代码、内容创作、网页搜索、记忆、文件创建等能力；用量限制和可用模型随官方政策变化。",
        },
        "pricing": {"free_plan": True, "paid_from": None, "currency": "unknown"},
        "status": "free_now",
        "source": {"url": "https://www.anthropic.com/pricing", "checked_at": "", "parser_id": "claude_pricing_v1"},
        "confidence": 0.75,
        "seo": {
            "title": "Claude 免费档与官方价格查看",
            "description": "Claude 免费档可在官方网页体验对话、代码辅助和内容创作；用量与模型以官方页面为准。",
        },
        "short_description": "Claude 是 Anthropic 提供的对话式 AI 助手，免费账户可在官方网页或客户端体验基础对话、代码辅助、内容创作、文件处理和网页搜索等能力。官方定价页单列 Free 档并标注 $0，Pro 与 Max 档提供更多用量；具体可用模型、使用频率和功能边界会随官方政策调整，接入前应以官方定价页和账户内限制为准。",
        "claim_steps": [
            "打开 Anthropic 官方定价页查看 Free、Pro 与 Max 档差异",
            "进入 Claude 官方网页或客户端登录免费账户",
            "在对话页核对当前可用模型和用量限制",
        ],
        "alternatives": ["huggingchat", "openrouter"],
    }
    return parse_verified_web_record(record, "claude_pricing_v1", ["free", "$0", "try claude"])


def parse_groq() -> dict:
    record = {
        "schema_version": "1.0",
        "id": "groq",
        "slug": "groq",
        "name": "Groq",
        "category": "API 与开发者",
        "category_slug": "api-developers",
        "tags": ["API", "开发者", "推理服务"],
        "website": "https://groq.com",
        "free_offer": {
            "offer_type": "free_tier",
            "quota_value": None,
            "quota_unit": "unknown",
            "reset_cycle": "unknown",
            "eligibility": "开发者可免费开始；免费速率限制、模型范围和计费以官方控制台为准",
            "expires_at": None,
            "claim_url": "https://groq.com/pricing",
            "notes": "定价页列出模型输入/输出 Token 价格，并提供免费开始入口；本站未记录具体每日免费额度。",
        },
        "pricing": {"free_plan": True, "paid_from": None, "currency": "unknown"},
        "status": "free_now",
        "source": {"url": "https://groq.com/pricing", "checked_at": "", "parser_id": "groq_pricing_v1"},
        "confidence": 0.7,
        "seo": {
            "title": "Groq 开发者 API 价格与免费入口",
            "description": "Groq 提供高速推理模型 API，定价页列出 Token 单价；免费额度与限制以官方控制台为准。",
        },
        "short_description": "Groq 面向开发者提供高速推理服务和模型 API，官方定价页列出多款模型的输入、输出 Token 价格，并提供免费开始入口。适合原型验证、脚本调用和小流量测试；免费额度、速率限制、可用模型和地区限制需要在官方控制台或文档内核对，API 用量超出免费范围后可能产生计费，具体单价以定价页为准。",
        "claim_steps": [
            "打开 Groq 官方定价页查看模型 Token 单价",
            "进入控制台注册开发者账户并创建 API Key",
            "在文档或控制台核对速率限制、模型范围和计费规则",
        ],
        "alternatives": ["openrouter", "localai"],
    }
    return parse_verified_web_record(record, "groq_pricing_v1")


def parse_huggingchat() -> dict:
    record = {
        "schema_version": "1.0",
        "id": "huggingchat",
        "slug": "huggingchat",
        "name": "HuggingChat",
        "category": "聊天助手",
        "category_slug": "chat-assistants",
        "tags": ["开源模型", "网页对话", "模型体验"],
        "website": "https://huggingface.co/chat",
        "free_offer": {
            "offer_type": "free_tier",
            "quota_value": None,
            "quota_unit": "unknown",
            "reset_cycle": "unknown",
            "eligibility": "免费账户；基于开源模型的网页对话",
            "expires_at": None,
            "claim_url": "https://huggingface.co/chat",
            "notes": "页面说明由开源 AI 模型驱动，可自动选择模型或直接选择可用开源模型；具体模型与额度以官方页面为准。",
        },
        "pricing": {"free_plan": True, "paid_from": None, "currency": "unknown"},
        "status": "free_now",
        "source": {"url": "https://huggingface.co/chat", "checked_at": "", "parser_id": "huggingchat_chat_v1"},
        "confidence": 0.7,
        "seo": {
            "title": "HuggingChat 开源模型网页对话",
            "description": "HuggingChat 基于开源 AI 模型提供网页对话，可自动选择模型或手动选择可用模型。",
        },
        "short_description": "HuggingChat 是 Hugging Face 提供的网页对话应用，基于开源 AI 模型运行。用户可使用自动模型选择，也可以从可用开源模型中直接选择适合任务的模型进行对话。适合体验开源模型、比较不同模型回答和快速试写内容；模型可用性、上下文长度、联网或插件能力会随平台更新，使用前应以官方聊天页和模型说明为准。",
        "claim_steps": [
            "打开 HuggingChat 官方聊天页",
            "选择自动模型或可用开源模型",
            "在对话前查看模型说明和页面内限制",
        ],
        "alternatives": ["claude", "librechat"],
    }
    return parse_verified_web_record(record, "huggingchat_chat_v1", ["huggingchat", "open source"])


def parse_librechat() -> dict:
    return parse_github_project(
        repo="LibreChat-AI/LibreChat",
        slug="librechat",
        name="LibreChat",
        category="自托管应用",
        category_slug="self-hosted-apps",
        tags=["自托管", "聊天界面", "开源"],
        summary="可自托管的聊天前端，可连接多种模型后端；模型与上游服务许可证需另行核对。",
        parser_id="librechat_github_v1",
        short_description="LibreChat 是一个可自托管的开源聊天前端，用于聚合和连接多种模型后端，适合需要独立界面、会话管理和自托管部署的用户。官方仓库提供 MIT License 下的项目代码；实际接入的模型、上游 API 服务和外部服务条款仍需单独核对。部署成本主要来自服务器、网络和后端模型算力，具体功能以官方 README 和文档为准。",
        seo_description="LibreChat 自托管开源聊天前端，可连接多种模型后端；许可证与外部服务条款需另行核对。",
        confidence=0.82,
        alternatives=["open-webui", "anything-llm"],
        branches=["main"],
    )


def parse_llama_cpp() -> dict:
    return parse_github_project(
        repo="ggml-org/llama.cpp",
        slug="llama-cpp",
        name="llama.cpp",
        category="本地推理",
        category_slug="local-inference",
        tags=["本地推理", "C/C++", "开源"],
        summary="用 C/C++ 实现大模型推理，适合 CPU/本地环境部署；模型权重许可证需另行核对。",
        parser_id="llama_cpp_github_v1",
        short_description="llama.cpp 是用 C/C++ 实现的大模型推理项目，面向本地、CPU 和嵌入式等资源受限场景，常用于开源模型本地运行、量化推理和兼容后端部署。官方仓库提供 MIT License 下的项目代码；模型权重、模型格式和上游许可证仍需单独核对。实际性能取决于硬件内存、磁盘和计算能力，部署前应查看对应模型文档。",
        seo_description="llama.cpp 用 C/C++ 实现本地大模型推理，查看仓库说明、许可证和部署方式。",
        confidence=0.85,
        alternatives=["ollama", "localai"],
        branches=["master"],
    )


def parse_anything_llm() -> dict:
    return parse_github_project(
        repo="Mintplex-Labs/anything-llm",
        slug="anything-llm",
        name="AnythingLLM",
        category="自托管应用",
        category_slug="self-hosted-apps",
        tags=["自托管", "知识库", "应用"],
        summary="一体化 AI 应用，支持文档、知识库和模型连接；模型与外部服务条款需另行核对。",
        parser_id="anything_llm_github_v1",
        short_description="AnythingLLM 是一体化 AI 应用，面向本地或自托管场景整理文档、知识库、对话和模型连接能力，适合团队或个人搭建私有问答原型。官方仓库提供 MIT License 下的项目代码；实际接入的模型、向量存储、外部 API 和数据处理条款需单独核对。部署环境要求和功能配置以官方 README、文档为准。",
        seo_description="AnythingLLM 自托管 AI 应用，支持文档、知识库和模型连接；许可证与服务条款需核对。",
        confidence=0.82,
        alternatives=["open-webui", "librechat"],
        branches=["master"],
    )


def parse_localai() -> dict:
    return parse_github_project(
        repo="mudler/LocalAI",
        slug="localai",
        name="LocalAI",
        category="本地推理",
        category_slug="local-inference",
        tags=["本地推理", "兼容API", "开源"],
        summary="在自有硬件上运行本地 AI 后端，提供兼容 API 能力；模型与许可证需另行核对。",
        parser_id="localai_github_v1",
        short_description="LocalAI 面向自有硬件提供本地 AI 后端，支持文档、模型和代理类任务，并提供兼容 API 接入方式，适合离线部署、内网测试和本地服务原型。官方仓库提供 MIT License 下的项目代码；具体模型权重、推理框架和上游许可证需单独核对。硬件资源、模型大小和性能表现需按实际环境评估。",
        seo_description="LocalAI 在自有硬件运行本地 AI 后端，提供兼容 API；模型许可证需另行核对。",
        confidence=0.82,
        alternatives=["ollama", "llama-cpp"],
        branches=["master"],
    )


PARSERS: dict[str, Callable[[], dict]] = {
    "openrouter": parse_openrouter,
    "ollama": parse_ollama,
    "open-webui": parse_open_webui,
    "claude": parse_claude,
    "groq": parse_groq,
    "huggingchat": parse_huggingchat,
    "librechat": parse_librechat,
    "llama-cpp": parse_llama_cpp,
    "anything-llm": parse_anything_llm,
    "localai": parse_localai,
}


def main() -> int:
    dry_run = "--dry-run" in sys.argv
    selected = next((arg.split("=", 1)[1] for arg in sys.argv[1:] if arg.startswith("--source=")), None)
    sources = [selected] if selected else list(PARSERS.keys())

    results = []
    for source in sources:
        try:
            results.append(PARSERS[source]())
        except KeyError:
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
