"""将配置型 Agent 转换为实际使用的系统提示词。"""

from .config import AgentProfile


class AgentRuntime:
    """负责把 Agent 配置拼成稳定、可读的系统提示词。"""

    @staticmethod
    def build_system_prompt(
        profile: AgentProfile,
        base_prompt: str = None,
    ) -> str:
        prompt = (base_prompt or profile.prompt or "").strip()
        fields = "、".join(profile.fields) if profile.fields else "商品关键信息"
        forbidden = "\n".join(f"- {rule}" for rule in profile.forbidden)

        return f"""{prompt}

## 当前 Agent
你当前使用的是“{profile.name}”，商品领域为“{profile.category}”。

## 回答时优先确认
{fields}

## 禁止事项
{forbidden or "- 不编造商品信息，不承诺未确认的结果"}

## 通用回复规则
- 使用买家使用的语言回复，中文买家用中文。
- 只输出最终回复，不输出分析过程。
- 信息不足时最多追问1-2个最关键的问题。
- 价格、库存、时间和结果必须以已知信息或商品页面为准。
"""
