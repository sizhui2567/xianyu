"""根据商品绑定、分类和标题关键词选择一个商品 Agent。"""

from typing import Any, Dict

from .config import AgentProfile, get_agent_profiles


class AgentRouter:
    """轻量路由器：一次只选择一个最合适的 Agent。"""

    def select_agent(
        self,
        item_info: Dict[str, Any] = None,
        custom_prompts: Dict[str, Any] = None,
    ) -> AgentProfile:
        item_info = item_info or {}
        profiles = get_agent_profiles(custom_prompts)

        item_bindings = (custom_prompts or {}).get("item_bindings") or {}
        item_id = str(item_info.get("item_id") or "").strip()
        if isinstance(item_bindings, dict) and item_id:
            bound_agent_id = str(item_bindings.get(item_id) or "").strip()
            profile = profiles.get(bound_agent_id)
            if profile and profile.enabled:
                return profile

        explicit_agent_id = str(
            item_info.get("agent_id") or item_info.get("agent_type") or ""
        ).strip()
        if explicit_agent_id:
            profile = profiles.get(explicit_agent_id)
            if profile and profile.enabled:
                return profile

        item_category = str(
            item_info.get("category")
            or item_info.get("item_category")
            or item_info.get("agent_category")
            or ""
        ).strip().lower()
        if item_category:
            for profile in profiles.values():
                if profile.enabled and profile.category.lower() == item_category:
                    return profile

        text = " ".join(
            str(item_info.get(key) or "")
            for key in ("title", "desc", "description")
        ).lower()
        best_profile = profiles.get("general")
        best_score = 0
        for profile in profiles.values():
            if not profile.enabled or profile.agent_id == "general":
                continue
            score = sum(1 for keyword in profile.keywords if keyword.lower() in text)
            if score > best_score:
                best_profile = profile
                best_score = score

        return best_profile or profiles["general"]
