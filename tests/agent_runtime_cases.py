from app.agents.guard import ResponseGuard
from app.agents.router import AgentRouter


def test_router_selects_electronics_agent_from_item_title():
    profile = AgentRouter().select_agent(
        {"title": "二手索尼相机 A7M4，带镜头", "desc": ""}
    )

    assert profile.agent_id == "electronics"


def test_router_falls_back_to_general_agent():
    profile = AgentRouter().select_agent(
        {"title": "一件特别的商品", "desc": "暂无可识别的分类信息"}
    )

    assert profile.agent_id == "general"


def test_custom_agent_profile_overrides_builtin_profile():
    custom_prompts = {
        "agent_profiles": [
            {
                "agent_id": "electronics",
                "name": "我的数码客服",
                "category": "electronics",
                "keywords": ["相机"],
                "prompt": "只按我的数码规则回答。",
                "fields": ["品牌", "型号"],
                "forbidden": ["不要猜参数"],
            }
        ]
    }

    profile = AgentRouter().select_agent(
        {"title": "二手相机", "desc": ""},
        custom_prompts=custom_prompts,
    )

    assert profile.name == "我的数码客服"
    assert profile.prompt == "只按我的数码规则回答。"
    assert profile.fields == ["品牌", "型号"]


def test_item_binding_takes_priority_over_title_keyword():
    profile = AgentRouter().select_agent(
        {"item_id": "item-1", "title": "演唱会门票"},
        custom_prompts={"item_bindings": {"item-1": "service"}},
    )

    assert profile.agent_id == "service"


def test_response_guard_blocks_guaranteed_success_claim():
    result = ResponseGuard().validate(
        "放心吧，这场保证抢到，百分百有票。",
        {"agent_id": "concert", "forbidden": []},
        {"title": "演唱会代拍"},
    )

    assert result.allowed is False
    assert "guaranteed_success" in result.reasons


def test_response_guard_blocks_price_in_agent_reply():
    result = ResponseGuard().validate(
        "这款耳机价格是 299 元，直接拍就可以。",
        {"agent_id": "electronics", "forbidden": []},
        {"title": "蓝牙耳机"},
    )

    assert result.allowed is False
    assert "price" in result.reasons
