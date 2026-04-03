#!/usr/bin/env python3
"""
Generate grouped API architecture document with sequence diagrams.
Input: docs/API_INTERFACE_ANALYSIS.md
Output: docs/API_GROUPED_ARCHITECTURE_CN.md
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import datetime as dt


@dataclass
class Endpoint:
    method: str
    path: str
    handler: str
    file: str
    line: str
    decorator: str


GROUP_ORDER = ["登录", "订单", "商品", "通知", "管理", "未分组"]


def parse_api_markdown(path: Path) -> list[Endpoint]:
    items: list[Endpoint] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| `"):
            continue
        cols = [c.strip() for c in line.strip("|").split("|")]
        if len(cols) < 6:
            continue
        items.append(
            Endpoint(
                method=cols[0].strip("`"),
                path=cols[1].strip("`"),
                handler=cols[2].strip("`"),
                file=cols[3].strip("`"),
                line=cols[4].strip(),
                decorator=cols[5].strip("`"),
            )
        )
    return items


def group_endpoint(path: str) -> str:
    p = path.lower()

    # 登录与认证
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
            "/geetest",
            "/send-verification-code",
        ]
    ):
        return "登录"

    # 订单
    if any(k in p for k in ["/order", "/delivery", "/manual-ship", "/confirm-delivery"]):
        return "订单"

    # 商品
    if any(k in p for k in ["/item", "/product", "/publish", "/spider", "/upload-image", "/sales"]):
        return "商品"

    # 通知
    if any(
        k in p
        for k in [
            "/notification",
            "/message-notifications",
            "/send-message",
            "/send-media",
            "/send",
        ]
    ):
        return "通知"

    # 管理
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
            "/status",
            "/risk-control",
            "/scheduled-tasks",
        ]
    ):
        return "管理"

    return "未分组"


def quote_md(s: str) -> str:
    return s.replace("|", "\\|")


def render_group_table(group: str, endpoints: list[Endpoint]) -> list[str]:
    lines = [
        f"## {group}接口",
        "",
        f"- 接口数量: {len(endpoints)}",
        "",
        "| Method | Path | Handler | Source | Line |",
        "|---|---|---|---|---:|",
    ]
    for e in sorted(endpoints, key=lambda x: (x.path, x.method, x.file, x.handler)):
        lines.append(
            f"| `{e.method}` | `{quote_md(e.path)}` | `{quote_md(e.handler)}` | `{quote_md(e.file)}` | {e.line} |"
        )
    lines.append("")
    return lines


def main() -> None:
    root = Path.cwd()
    src = root / "docs" / "API_INTERFACE_ANALYSIS.md"
    dst = root / "docs" / "API_GROUPED_ARCHITECTURE_CN.md"
    if not src.exists():
        raise SystemExit(f"Input not found: {src}")

    endpoints = parse_api_markdown(src)
    grouped: dict[str, list[Endpoint]] = defaultdict(list)
    for ep in endpoints:
        grouped[group_endpoint(ep.path)].append(ep)

    ts = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines: list[str] = [
        "# API 分组架构文档（登录/订单/商品/通知/管理）",
        "",
        f"- 生成时间: {ts}",
        f"- 来源: `docs/API_INTERFACE_ANALYSIS.md`",
        f"- 接口总数: {len(endpoints)}",
        "",
        "## 分组说明",
        "",
        "- 登录: 登录、注册、验证码、会话认证与账号登录流程相关接口。",
        "- 订单: 订单查询、刷新、发货、发货规则相关接口。",
        "- 商品: 商品列表、详情、关键词回复、搜索、发布/擦亮、图片上传相关接口。",
        "- 通知: 消息通知通道、模板、发送测试与消息推送相关接口。",
        "- 管理: 后台管理、系统配置、日志、备份、更新、调度与健康检查接口。",
        "",
        "## 总体时序图",
        "",
        "```mermaid",
        "sequenceDiagram",
        "    participant U as 用户/管理员",
        "    participant FE as 前端/调用方",
        "    participant API as reply_server/bridge_api",
        "    participant SVC as 业务服务层",
        "    participant DB as db_manager(SQLite)",
        "    participant BOT as XianyuAutoAsync",
        "    participant EXT as 闲鱼/通知外部系统",
        "",
        "    U->>FE: 发起操作",
        "    FE->>API: 调用分组接口",
        "    API->>SVC: 路由转业务逻辑",
        "    SVC->>DB: 读写配置/订单/商品/日志",
        "    SVC->>BOT: 调度账号自动化能力",
        "    BOT->>EXT: 与闲鱼或通知端交互",
        "    EXT-->>BOT: 返回结果",
        "    BOT-->>SVC: 处理状态",
        "    SVC-->>API: 组装响应",
        "    API-->>FE: 返回结果",
        "    FE-->>U: 展示状态",
        "```",
        "",
        "## 登录流程时序图",
        "",
        "```mermaid",
        "sequenceDiagram",
        "    participant User as 用户",
        "    participant API as /login /captcha/*",
        "    participant DB as db_manager",
        "    participant SEC as 登录风控/验证码",
        "",
        "    User->>API: POST /login (username,password)",
        "    API->>SEC: 检查IP/账号失败次数",
        "    alt 需要验证码",
        "        API-->>User: 返回 captcha_required=true",
        "        User->>API: GET /captcha/generate",
        "        API-->>User: captcha_id + 图片",
        "        User->>API: POST /login + captcha_code",
        "    end",
        "    API->>DB: 校验用户密码",
        "    DB-->>API: 校验结果",
        "    API-->>User: token / 登录失败原因",
        "```",
        "",
        "## 订单流程时序图",
        "",
        "```mermaid",
        "sequenceDiagram",
        "    participant Admin as 管理员",
        "    participant API as /api/orders/*",
        "    participant OrderSvc as order_status_handler",
        "    participant DB as db_manager",
        "    participant XY as 闲鱼侧",
        "",
        "    Admin->>API: POST /api/orders/{id}/refresh",
        "    API->>OrderSvc: 触发订单状态刷新",
        "    OrderSvc->>XY: 查询最新订单状态",
        "    XY-->>OrderSvc: 返回订单信息",
        "    OrderSvc->>DB: 更新订单记录",
        "    DB-->>OrderSvc: 写入成功",
        "    OrderSvc-->>API: 刷新结果",
        "    API-->>Admin: 最新状态",
        "```",
        "",
        "## 商品流程时序图",
        "",
        "```mermaid",
        "sequenceDiagram",
        "    participant User as 运营用户",
        "    participant API as /items/* /publish/*",
        "    participant ProdSvc as 商品服务",
        "    participant DB as db_manager",
        "    participant BOT as XianyuAutoAsync",
        "    participant XY as 闲鱼侧",
        "",
        "    User->>API: 发起商品查询/更新/发布",
        "    API->>ProdSvc: 参数校验与任务编排",
        "    ProdSvc->>BOT: 执行自动化动作",
        "    BOT->>XY: 获取或提交商品数据",
        "    XY-->>BOT: 返回执行结果",
        "    ProdSvc->>DB: 持久化商品/历史",
        "    DB-->>ProdSvc: 保存成功",
        "    ProdSvc-->>API: 结果对象",
        "    API-->>User: 返回执行状态",
        "```",
        "",
        "## 通知流程时序图",
        "",
        "```mermaid",
        "sequenceDiagram",
        "    participant Event as 业务事件",
        "    participant API as /notification-* /send-*",
        "    participant NotifySvc as 通知服务",
        "    participant DB as db_manager",
        "    participant Channel as 邮件/HTTP/Webhook",
        "",
        "    Event->>API: 触发消息通知",
        "    API->>NotifySvc: 读取模板与通道配置",
        "    NotifySvc->>DB: 查询 channel/template",
        "    DB-->>NotifySvc: 返回配置",
        "    NotifySvc->>Channel: 发送通知",
        "    Channel-->>NotifySvc: 发送结果",
        "    NotifySvc->>DB: 记录通知日志",
        "    NotifySvc-->>API: 发送结果",
        "```",
        "",
        "## 管理流程时序图",
        "",
        "```mermaid",
        "sequenceDiagram",
        "    participant Admin as 管理员",
        "    participant API as /admin/* /system/* /api/update/*",
        "    participant MgmtSvc as 管理服务",
        "    participant DB as db_manager",
        "    participant Updater as auto_updater",
        "",
        "    Admin->>API: 查询日志/用户/配置/更新状态",
        "    API->>MgmtSvc: 管理操作分发",
        "    alt 配置/数据操作",
        "        MgmtSvc->>DB: 读写系统数据",
        "        DB-->>MgmtSvc: 操作结果",
        "    else 更新操作",
        "        MgmtSvc->>Updater: 检查或应用更新",
        "        Updater-->>MgmtSvc: 更新进度/结果",
        "    end",
        "    MgmtSvc-->>API: 管理结果",
        "    API-->>Admin: 响应",
        "```",
        "",
    ]

    for group in GROUP_ORDER:
        lines.extend(render_group_table(group, grouped[group]))

    ungrouped = grouped["未分组"]
    lines.extend(
        [
            "## 使用建议",
            "",
            "1. 日常排障先看登录与管理接口，确认认证、健康检查、配置状态是否正常。",
            "2. 业务联调时按“商品 -> 订单 -> 通知”链路逐段验证。",
            "3. 新增接口后先更新 `API_INTERFACE_ANALYSIS.md`，再重新生成本分组文档。",
            "",
            "## 重生成命令",
            "",
            "```bash",
            "python tools/generate_grouped_api_architecture.py",
            "```",
            "",
            f"> 当前未分组接口数量: {len(ungrouped)}（通常为基础路由、兼容接口或桥接工具接口）",
            "",
        ]
    )

    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Generated: {dst}")


if __name__ == "__main__":
    main()
