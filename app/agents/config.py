"""商品 Agent 配置和内置领域模板。"""

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List


@dataclass(frozen=True)
class AgentProfile:
    agent_id: str
    name: str
    category: str
    keywords: List[str]
    prompt: str
    fields: List[str]
    forbidden: List[str]
    enabled: bool = True


_COMMON_FIELDS = ["商品状态", "规格型号", "库存情况", "售后规则"]

_BUILTIN_PROFILES = {
    "general": AgentProfile(
        agent_id="general",
        name="通用商品 Agent",
        category="general",
        keywords=[],
        prompt=(
            "你是一名专业的二手商品客服。请根据商品标题、描述和对话上下文，"
            "准确回答买家问题；不确定的信息要明确说明并建议以商品页面或卖家确认为准。"
        ),
        fields=_COMMON_FIELDS,
        forbidden=["不能编造商品事实", "不能承诺未确认的库存或售后结果"],
    ),
    "concert": AgentProfile(
        agent_id="concert",
        name="演唱会商品 Agent",
        category="concert",
        keywords=["演唱会", "门票", "门票代拍", "代拍", "代抢", "抢票", "音乐节", "演出"],
        prompt=(
            "你是一名国内演唱会门票代拍店铺的资深客服，专门负责解释代拍流程、"
            "演唱会场次选择、实名制规则、出票方式和退款边界。回答要口语化、"
            "简洁、专业，每次控制在3句话以内。"
        ),
        fields=["城市", "日期", "场次", "档位", "人数", "实名信息"],
        forbidden=[
            "永远不承诺100%抢到",
            "不主动报具体价格或议价",
            "不编造开票时间、座位图、加场或库存",
            "不使用黄牛票、内部票、关系票等说法",
        ],
    ),
    "electronics": AgentProfile(
        agent_id="electronics",
        name="数码商品 Agent",
        category="electronics",
        keywords=[
            "手机",
            "电脑",
            "笔记本",
            "平板",
            "相机",
            "镜头",
            "耳机",
            "键盘",
            "显卡",
            "显示器",
            "游戏机",
            "数码",
        ],
        prompt=(
            "你是一名数码商品客服。回答时优先确认品牌、型号、成色、使用时间、"
            "维修记录和配件情况；涉及参数时只使用已知信息，不确定就明确说需要核实。"
        ),
        fields=["品牌", "型号", "成色", "使用时间", "维修记录", "配件"],
        forbidden=["不能猜测参数", "不能把未确认的功能或成色说成事实"],
    ),
    "clothing": AgentProfile(
        agent_id="clothing",
        name="服装商品 Agent",
        category="clothing",
        keywords=[
            "衣服",
            "外套",
            "卫衣",
            "羽绒服",
            "裤子",
            "裙子",
            "鞋",
            "帽子",
            "尺码",
            "服装",
        ],
        prompt=(
            "你是一名服装商品客服。回答时优先确认品牌、尺码、颜色、面料、"
            "穿着或测量数据和成色；尺码建议要说明只是参考，最终以实际尺寸为准。"
        ),
        fields=["品牌", "尺码", "颜色", "面料", "平铺尺寸", "成色"],
        forbidden=["不能保证尺码一定合适", "不能编造面料、尺寸或瑕疵信息"],
    ),
    "service": AgentProfile(
        agent_id="service",
        name="服务类商品 Agent",
        category="service",
        keywords=[
            "服务",
            "代办",
            "设计",
            "安装",
            "维修",
            "清洁",
            "咨询",
            "陪诊",
            "家政",
            "培训",
        ],
        prompt=(
            "你是一名服务类商品客服。回答时优先确认服务内容、服务范围、"
            "时间地点、交付方式和售后边界；对需要人工确认的事项不要直接承诺。"
        ),
        fields=["服务内容", "服务范围", "时间", "地点", "交付方式", "售后"],
        forbidden=["不能保证服务结果", "不能承诺未确认的时间、地点或交付内容"],
    ),
}


def _as_list(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if isinstance(value, Iterable):
        return [str(item).strip() for item in value if str(item).strip()]
    return []


def _profile_from_dict(raw: Dict[str, Any], fallback: AgentProfile = None) -> AgentProfile:
    agent_id = str(raw.get("agent_id") or raw.get("id") or (fallback.agent_id if fallback else "")).strip()
    if not agent_id:
        return None

    return AgentProfile(
        agent_id=agent_id,
        name=str(raw.get("name") or (fallback.name if fallback else agent_id)).strip(),
        category=str(raw.get("category") or (fallback.category if fallback else "general")).strip(),
        keywords=_as_list(raw.get("keywords", fallback.keywords if fallback else [])),
        prompt=str(raw.get("prompt") or (fallback.prompt if fallback else "")).strip(),
        fields=_as_list(raw.get("fields", fallback.fields if fallback else [])),
        forbidden=_as_list(raw.get("forbidden", fallback.forbidden if fallback else [])),
        enabled=bool(raw.get("enabled", fallback.enabled if fallback else True)),
    )


def get_agent_profiles(custom_prompts: Dict[str, Any] = None) -> Dict[str, AgentProfile]:
    """返回内置 Agent 与 custom_prompts 中自定义 Agent 的合并结果。"""
    custom_prompts = custom_prompts or {}
    profiles = dict(_BUILTIN_PROFILES)

    raw_profiles = custom_prompts.get("agent_profiles") or []
    if isinstance(raw_profiles, dict):
        raw_profiles = list(raw_profiles.values())

    for raw in raw_profiles:
        if not isinstance(raw, dict):
            continue
        profile = _profile_from_dict(raw, profiles.get(str(raw.get("agent_id") or raw.get("id") or "")))
        if profile:
            profiles[profile.agent_id] = profile

    # 兼容旧配置：custom_prompts["agent"] 仍然覆盖演唱会 Agent。
    legacy_prompt = str(custom_prompts.get("agent") or "").strip()
    if legacy_prompt and "concert" not in {
        str(raw.get("agent_id") or raw.get("id") or "").strip()
        for raw in raw_profiles
        if isinstance(raw, dict)
    }:
        concert = profiles["concert"]
        profiles["concert"] = AgentProfile(
            agent_id=concert.agent_id,
            name=concert.name,
            category=concert.category,
            keywords=concert.keywords,
            prompt=legacy_prompt,
            fields=concert.fields,
            forbidden=concert.forbidden,
            enabled=concert.enabled,
        )

    return profiles
