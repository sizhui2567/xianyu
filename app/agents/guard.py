"""Agent 回复发送前的统一规则校验。"""

import re
from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class GuardResult:
    allowed: bool
    reasons: List[str]


class ResponseGuard:
    """只做轻量、确定性的规则校验，不引入第二次模型调用。"""

    _GUARANTEED_SUCCESS = re.compile(
        r"保证抢到|百分百有票|百分之百有票|100%\s*(?:抢到|有票)|稳了|一定能抢到|绝对有票",
        re.IGNORECASE,
    )
    _PRICE = re.compile(
        r"(?:¥\s*\d+(?:\.\d+)?|\d+(?:\.\d+)?\s*(?:元|块钱|人民币|rmb))",
        re.IGNORECASE,
    )

    def validate(
        self,
        reply: str,
        profile: Any,
        item_info: Dict[str, Any] = None,
    ) -> GuardResult:
        del item_info
        text = str(reply or "").strip()
        reasons = []
        if not text:
            reasons.append("empty")
        if self._GUARANTEED_SUCCESS.search(text):
            reasons.append("guaranteed_success")
        if self._PRICE.search(text):
            reasons.append("price")

        forbidden = (
            profile.get("forbidden", [])
            if isinstance(profile, dict)
            else getattr(profile, "forbidden", [])
        )
        for rule in forbidden or []:
            rule_text = str(rule).strip()
            if rule_text and rule_text in text:
                reasons.append("forbidden")
                break

        return GuardResult(allowed=not reasons, reasons=reasons)

    def repair(self, reply: str, result: GuardResult) -> str:
        """将明显违规的 Agent 回复替换为可发送的保守回复。"""
        if result.allowed:
            return str(reply or "").strip()
        if "price" in result.reasons:
            return "价格以当前商品链接页面标注为准哦，具体可以看一下商品描述~"
        if "guaranteed_success" in result.reasons:
            return "抢票结果无法提前保证，我们会按流程尽力操作，具体以实际结果为准哦。"
        return "这部分需要以商品页面和实际情况为准，我先帮您确认一下哦。"
