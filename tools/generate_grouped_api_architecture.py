#!/usr/bin/env python3
"""
Generate grouped API architecture document.

Input: docs/analysis/API_INTERFACE_ANALYSIS.md
Output: docs/analysis/API_GROUPED_ARCHITECTURE_CN.md
"""

from __future__ import annotations

import datetime as dt
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Endpoint:
    method: str
    path: str
    handler: str
    file: str
    line: str


GROUP_ORDER = ["登录", "订单", "商品", "通知", "管理", "未分组"]


def parse_api_markdown(path: Path) -> list[Endpoint]:
    endpoints: list[Endpoint] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| `"):
            continue
        cols = [c.strip() for c in line.strip("|").split("|")]
        if len(cols) < 6:
            continue
        endpoints.append(
            Endpoint(
                method=cols[0].strip("`"),
                path=cols[1].strip("`"),
                handler=cols[2].strip("`"),
                file=cols[3].strip("`"),
                line=cols[4].strip(),
            )
        )
    return endpoints


def group_endpoint(path: str) -> str:
    p = path.lower()

    if any(
        k in p
        for k in [
            "/login",
            "/logout",
            "/register",
            "/verify",
            "/captcha",
            "/password-login",
            "/qr-login",
            "/login-captcha",
            "/send-verification-code",
        ]
    ):
        return "登录"

    if any(k in p for k in ["/order", "/delivery", "/confirm-delivery", "/api/orders"]):
        return "订单"

    if any(k in p for k in ["/item", "/product", "/upload-image", "/goofish"]):
        return "商品"

    if any(k in p for k in ["/notification", "/send-message", "/message-notifications"]):
        return "通知"

    if any(
        k in p
        for k in [
            "/admin",
            "/system",
            "/user-settings",
            "/logs",
            "/backup",
            "/api/update",
            "/health",
            "/scheduled-tasks",
            "/risk-control",
        ]
    ):
        return "管理"

    return "未分组"


def quote_md(text: str) -> str:
    return text.replace("|", "\\|")


def render_group_table(group_name: str, endpoints: list[Endpoint]) -> list[str]:
    lines = [
        f"## {group_name}接口",
        "",
        f"- 接口数量: {len(endpoints)}",
        "",
        "| Method | Path | Handler | Source | Line |",
        "|---|---|---|---|---:|",
    ]
    for ep in sorted(endpoints, key=lambda x: (x.path, x.method, x.file, x.handler)):
        lines.append(
            f"| `{ep.method}` | `{quote_md(ep.path)}` | `{quote_md(ep.handler)}` | `{quote_md(ep.file)}` | {ep.line} |"
        )
    lines.append("")
    return lines


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    src = root / "docs" / "analysis" / "API_INTERFACE_ANALYSIS.md"
    dst = root / "docs" / "analysis" / "API_GROUPED_ARCHITECTURE_CN.md"

    if not src.exists():
        raise SystemExit(f"Input not found: {src}")

    endpoints = parse_api_markdown(src)
    grouped: dict[str, list[Endpoint]] = defaultdict(list)
    for ep in endpoints:
        grouped[group_endpoint(ep.path)].append(ep)

    ts = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines: list[str] = [
        "# API 分组架构文档",
        "",
        f"- 生成时间: {ts}",
        "- 来源: `docs/analysis/API_INTERFACE_ANALYSIS.md`",
        f"- 接口总数: {len(endpoints)}",
        "",
        "## 分组说明",
        "",
        "- 登录: 登录、注册、验证码、会话认证相关接口",
        "- 订单: 订单查询、同步、发货、状态流转相关接口",
        "- 商品: 商品管理、搜索、上传、搬运发布相关接口",
        "- 通知: 通知渠道、消息模板、消息发送相关接口",
        "- 管理: 管理员、系统设置、日志、备份、更新、定时任务相关接口",
        "",
    ]

    for group in GROUP_ORDER:
        group_items = grouped.get(group, [])
        if not group_items:
            continue
        lines.extend(render_group_table(group, group_items))

    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Generated: {dst}")


if __name__ == "__main__":
    main()

