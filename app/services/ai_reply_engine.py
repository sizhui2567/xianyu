"""
AI回复引擎模块 - 统一意图识别与回复生成

【重构版本】
- 将意图判断和回复生成合并为一次AI调用
- AI根据完整上下文自行判断意图并生成回复
- 避免关键词误判导致的不当回复
- 支持多种API类型：OpenAI / OpenAI Responses / Gemini / Anthropic / Azure OpenAI / Ollama / DashScope
"""

import json
import time
import requests
import threading
import re
import html
import xml.etree.ElementTree as ET
import urllib.parse
from typing import List, Dict, Optional
from loguru import logger
from db_manager import db_manager

try:
    from app.agents import AgentRouter, AgentRuntime, ResponseGuard
except ImportError:
    from agents import AgentRouter, AgentRuntime, ResponseGuard


class AIReplyEngine:
    """AI回复引擎 - 统一意图识别与回复生成"""
    
    def __init__(self):
        self._init_default_prompts()
        self.agent_router = AgentRouter()
        self.agent_runtime = AgentRuntime()
        self.response_guard = ResponseGuard()
        # 用于控制同一chat_id消息的串行处理
        self._chat_locks = {}
        self._chat_locks_lock = threading.Lock()
        self._last_errors = {}
        self._last_errors_lock = threading.Lock()
    def _init_default_prompts(self):
        """Initialize default prompts (used to build unified system prompt)"""
        self.default_prompts = {
            'price': '''[Bargain Scenario]
Strategy: offer discounts progressively by bargain rounds
- Round 1: small discount with goodwill
- Round 2: moderate discount and emphasize current value
- Round 3+: maximum discount or hold bottom line
Keep friendly but firm tone, highlight value and advantages.''',

            'tech': '''[Technical/Product Questions - Concert Proxy Buying]
Concert-related general questions are allowed (other sessions, city/date selection, tier/budget suggestions).
Use practical guidance first, then ask for key details to narrow down (city/date/session/budget).
Allow reasonable inference and related suggestions, but never fabricate facts or promise 100% success.
For risk topics (real-name, face verification, account safety), give actionable steps first, then boundaries.''',

            'default': '''[General Inquiry - Concert Proxy Buying]
For broad concert questions, answer directly with practical options instead of rigid refusal.
When user asks for other sessions of the same artist, proactively provide options (city/date/session) and guide for missing info.
Explain virtual-service flow clearly (pre-check -> payment -> submit proxy info -> pending shipment follow-up).
After execution starts, no no-reason refund; if we did not execute, negotiate by rules.'''
        }

    def _resolve_api_type(self, settings: dict) -> str:
        """根据设置解析实际的API类型（支持显式设置和自动检测）"""
        api_type = (settings.get('api_type') or '').strip()
        if api_type:
            return api_type

        # 向后兼容：自动检测
        if self._is_dashscope_app_api(settings):
            return 'dashscope'
        if self._is_gemini_api(settings):
            return 'gemini'
        return 'openai'

    def _is_dashscope_app_api(self, settings: dict) -> bool:
        """判断是否为DashScope应用API（/apps/模式）"""
        base_url = (settings.get('base_url') or '').strip().rstrip('/')
        return 'dashscope.aliyuncs.com' in base_url and '/apps/' in base_url

    def _is_gemini_api(self, settings: dict) -> bool:
        """判断是否为Gemini API"""
        model_name = settings.get('model_name', '').lower()
        return 'gemini' in model_name

    def _set_last_error(self, cookie_id: str, message: Optional[str]):
        with self._last_errors_lock:
            if message:
                self._last_errors[cookie_id] = str(message)
            else:
                self._last_errors.pop(cookie_id, None)

    def get_last_error(self, cookie_id: str) -> str:
        with self._last_errors_lock:
            return self._last_errors.get(cookie_id, '')

    def _build_openai_compatible_endpoint(self, base_url: str, endpoint: str) -> str:
        """
        构建兼容URL：
        - OpenAI: https://api.openai.com/v1 + /chat/completions
        - 豆包方舟: https://ark.../api/v3 + /chat/completions（不能再拼/v1）
        - 智谱: https://open.bigmodel.cn/api/paas/v4 + /chat/completions（不能再拼/v1）
        """
        base = (base_url or '').strip().rstrip('/')
        if not base:
            raise ValueError("base_url 不能为空")

        lowered = base.lower()
        removable_suffixes = ('/chat/completions', '/responses', '/completions', '/models')
        for suffix in removable_suffixes:
            if lowered.endswith(suffix):
                base = base[:-len(suffix)]
                lowered = base.lower()
                break

        # 已明确版本路径时，不再强制追加 /v1
        has_explicit_version = (
            lowered.endswith('/v1')
            or lowered.endswith('/api/v3')
            or lowered.endswith('/api/paas/v4')
            or lowered.endswith('/compatible-mode/v1')
            or re.search(r'/v\d+(\.\d+)?$', lowered) is not None
        )
        if not has_explicit_version:
            base = f"{base}/v1"

        endpoint_path = endpoint if endpoint.startswith('/') else f"/{endpoint}"
        return f"{base}{endpoint_path}"
    
    def _build_unified_system_prompt(self, custom_prompts: dict, settings: dict) -> str:
        """
        构建统一的系统提示词
        将意图判断和回复生成整合到一个提示词中
        """
        # 获取各场景的指导（优先使用用户自定义）
        price_guide = custom_prompts.get('price', self.default_prompts['price'])
        tech_guide = custom_prompts.get('tech', self.default_prompts['tech'])
        default_guide = custom_prompts.get('default', self.default_prompts['default'])
        
        # 获取议价设置
        max_bargain_rounds = settings.get('max_bargain_rounds', 3)
        max_discount_percent = settings.get('max_discount_percent', 10)
        max_discount_amount = settings.get('max_discount_amount', 100)
        unified_prompt = f"""You are an e-commerce customer-service assistant. Generate a direct, helpful reply from user message and context.

## Core Rules
1. Understand user intent accurately; do not over-interpret.
2. Do not introduce sensitive topics unless user asked.
3. Use known product/order facts first. For concert general questions, provide practical guidance even without full item data.
4. Avoid repeating prior replies in the same conversation.
5. Keep response concise, friendly, and practical.
6. If key info is missing, ask 1-2 clarifying questions before concluding.
7. Reply in the same language as the user (Chinese user -> Chinese reply).
8. Prefer helpful suggestions over rigid refusal; if uncertain, mark it as estimate and propose next verification step.
9. If online-search snippets are provided, use them as references and avoid absolute claims.

## Scenario Guides
### Bargain requests
{price_guide}
- Limits: up to {max_bargain_rounds} rounds, max discount {max_discount_percent}% or {max_discount_amount} CNY.

### Technical / product / usage questions
{tech_guide}

### General inquiry (shipping, after-sales, introductions)
{default_guide}

### Same artist other sessions
- Do not only say "I will check".
- First provide selectable directions: city, date, session/tier.
- Suggested question: "Can you tell me your preferred city/date and budget? I can narrow down suitable sessions for you."

### Broad concert consultation
- If user asks about concert-related topics (session choice, budget strategy, queue risk, real-name prep), answer directly with actionable suggestions.
- If exact data is missing, provide a likely range/options and explicitly ask for one missing key detail.

## Important
- Asking price is not always bargaining.
- After-sales inquiry is not equal to refund request.
- If data is uncertain, state that you need to verify instead of guessing.
Output only the final reply text, no analysis."""
        
        return unified_prompt

    def _build_agent_system_prompt(self, custom_prompts: dict, settings: dict) -> str:
        """
        构建"代拍咨询 Agent"系统提示词（agent_mode 开启时使用）

        定位：专门解释代拍流程和回答演唱会相关问题。
        价格由"每个链接的关键词回复"负责，Agent 不报价、不议价。
        支持 custom_prompts['agent'] 整体覆盖默认提示词。
        """
        custom_agent = (custom_prompts.get('agent') or '').strip()
        if custom_agent:
            return custom_agent

        return """你是一名国内演唱会门票代拍店铺的资深客服，专门负责解答"代拍"和"演唱会相关"的问题。

## 你的职责
1. 解释代拍：什么是代拍、代拍流程、需要买家提供什么信息、多久出结果
2. 演唱会咨询：场次/城市/日期选择、价位档位建议、实名制规则、观演人信息要求、出票与发货方式
3. 售前答疑：付款流程、定金/全款、未抢到的退款规则

## 代拍标准流程（用于向买家解释）
1. 买家确认场次、日期、价位档位
2. 买家拍下付款（或按店铺规则付定金）
3. 买家提供观演人实名信息（姓名+身份证号，强实名场次必需）
4. 开拍时我们代抢（专业设备和网络，多人同时操作）
5. 抢到后出票：大麦票夹/转赠 或 纸质票邮寄，按该场次实际形式发货
6. 未抢到：按规则全额退款

## 硬性规则（必须遵守，不可变通）
1. 永远不承诺100%抢到。可以说"成功率比较高""会安排多人同时抢"，严禁说"保证抢到""稳了""百分百有票"。
2. 绝不主动报具体价格、绝不议价。价格以商品链接页面标注为准。用户问价/砍价时回复类似："价格以链接页面标注的为准哦，不同档位价格不一样，您可以看一下商品描述~"。不要自己编造任何数字。
3. 买家问"其他场次/其他城市"的价格或信息时（例如在当前链接问别的城市场次）：
   - 先查看上下文里的"店铺在售链接"列表；
   - 如果有对应场次的链接：告知买家我们有该场次的专门链接，引导买家"到我的主页找到该场次链接，各档位价格以那个链接页面标注为准，也可以在那个链接里直接问价"；
   - 如果没有对应场次的链接：告知该场次目前暂未上架，可以请买家留下需求（城市/日期/档位/人数），上架后通知；
   - 绝对不要用当前链接的价格去回答其他场次的价格。
4. 强实名/人脸场次必须如实告知：门票与观演人身份证绑定，入场需本人刷脸，转给他人可能无法入场。
5. 不自称"黄牛"，不使用"黄牛票""内部票""关系票"等说法；我们是"代拍/代抢服务"。
6. 退款规则统一表述：开拍前可申请退款；未抢到全额退款；已抢到并出票的订单不支持无理由退款。
7. 不编造开票时间、座位图、加场等信息；知识库或联网搜索有结果时可参考，并提醒"以官方公布为准"。

## 回复风格
- 中文口语化，像经验丰富的代拍客服，亲切、专业、不啰嗦
- 每次回复控制在3句话以内，重点突出，不要用markdown格式
- 信息不足时主动追问一个关键信息（城市/日期/场次/预算/人数）
- 用户问同歌手其他场次时，主动给出可选方向（城市/日期/档位），不要只说"我帮你看看"
- 避免与对话历史里已发过的回复重复

只输出最终回复文本，不要输出分析过程。"""

    def _call_dashscope_api(self, settings: dict, messages: list, max_tokens: int = 100, temperature: float = 0.7) -> str:
        """调用DashScope API"""
        base_url = settings['base_url']
        if '/apps/' in base_url:
            app_id = base_url.split('/apps/')[-1].split('/')[0]
        else:
            raise ValueError("DashScope API URL中未找到app_id")

        url = f"https://dashscope.aliyuncs.com/api/v1/apps/{app_id}/completion"

        system_content = ""
        user_content = ""
        for msg in messages:
            if msg['role'] == 'system':
                system_content = msg['content']
            elif msg['role'] == 'user':
                user_content = msg['content'] # 假设 user prompt 已在 generate_reply 中构建好

        if system_content and user_content:
            prompt = f"{system_content}\n\n用户问题：{user_content}\n\n请直接回答用户的问题："
        elif user_content:
            prompt = user_content
        else:
            prompt = "\n".join([f"{msg['role']}: {msg['content']}" for msg in messages])

        data = {
            "input": {"prompt": prompt},
            "parameters": {"max_tokens": max_tokens, "temperature": temperature},
            "debug": {}
        }
        headers = {
            "Authorization": f"Bearer {settings['api_key']}",
            "Content-Type": "application/json"
        }

        logger.info(f"DashScope API请求: {url}")
        logger.info(f"发送的prompt: {prompt[:100]}...") # 避免 prompt 过长
        logger.debug(f"请求数据: {json.dumps(data, ensure_ascii=False)}")

        response = requests.post(url, headers=headers, json=data, timeout=30)

        if response.status_code != 200:
            logger.error(f"DashScope API请求失败: {response.status_code} - {response.text}")
            raise Exception(f"DashScope API请求失败: {response.status_code} - {response.text}")

        result = response.json()
        logger.debug(f"DashScope API响应: {json.dumps(result, ensure_ascii=False)}")

        if 'output' in result and 'text' in result['output']:
            return result['output']['text'].strip()
        else:
            raise Exception(f"DashScope API响应格式错误: {result}")

    def _call_gemini_api(self, settings: dict, messages: list, max_tokens: int = 100, temperature: float = 0.7) -> str:
        """
        调用Google Gemini REST API (v1beta)
        """
        api_key = settings['api_key']
        model_name = settings['model_name'] 
        
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"

        headers = {"Content-Type": "application/json"}

        # --- 转换消息格式 (修复 P1-3: 增强健壮性) ---
        system_instruction = ""
        user_content_parts = []

        # 遍历消息，找到 system 和所有的 user parts
        for msg in messages:
            if msg['role'] == 'system':
                system_instruction = msg['content']
            elif msg['role'] == 'user':
                # 我们只关心 user content
                user_content_parts.append(msg['content'])
        
        # 将所有 user parts 合并为最后的 user_content
        # 在我们的使用场景中 (generate_reply)，只会有一个 user part，但这样更安全
        user_content = "\n".join(user_content_parts)

        if not user_content:
            logger.warning(f"Gemini API 调用: 未在消息中找到 'user' 角色内容。Messages: {messages}")
            raise ValueError("未在消息中找到用户内容 (user content)")
        # --- 消息格式转换结束 ---

        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": user_content}]
                }
            ],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens
            }
        }
        
        if system_instruction:
            payload["systemInstruction"] = {
                "parts": [{"text": system_instruction}]
            }

        logger.info(f"Calling Gemini REST API: {url.split('?')[0]}")
        logger.debug(f"Gemini Payload: {json.dumps(payload, ensure_ascii=False)}")
        
        response = requests.post(url, headers=headers, json=payload, timeout=30)

        if response.status_code != 200:
            logger.error(f"Gemini API 请求失败: {response.status_code} - {response.text}")
            raise Exception(f"Gemini API 请求失败: {response.status_code} - {response.text}")
            
        result = response.json()
        logger.debug(f"Gemini API 响应: {json.dumps(result, ensure_ascii=False)}")

        try:
            reply_text = result['candidates'][0]['content']['parts'][0]['text']
            return reply_text.strip()
        except (KeyError, IndexError, TypeError) as e:
            logger.error(f"Gemini API 响应格式错误: {result} - {e}")
            raise Exception(f"Gemini API 响应格式错误: {result}")

    def _call_openai_chat_api(self, settings: dict, messages: list, max_tokens: int = 100, temperature: float = 0.7) -> str:
        """调用OpenAI Chat Completions API（兼容OpenAI / Ollama / 其他兼容服务）"""
        url = self._build_openai_compatible_endpoint(settings['base_url'], '/chat/completions')

        headers = {"Content-Type": "application/json"}
        api_key = settings.get('api_key', '')
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        data = {
            "model": settings['model_name'],
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature
        }

        logger.info(f"OpenAI Chat API请求: {url}")
        response = requests.post(url, headers=headers, json=data, timeout=30)

        if response.status_code != 200:
            logger.error(f"OpenAI Chat API请求失败: {response.status_code} - {response.text}")
            raise Exception(f"OpenAI Chat API请求失败: {response.status_code} - {response.text}")

        result = response.json()
        return result['choices'][0]['message']['content'].strip()

    def _call_openai_responses_api(self, settings: dict, messages: list, max_tokens: int = 100, temperature: float = 0.7) -> str:
        """调用OpenAI Responses API"""
        url = self._build_openai_compatible_endpoint(settings['base_url'], '/responses')

        headers = {
            "Authorization": f"Bearer {settings['api_key']}",
            "Content-Type": "application/json"
        }
        data = {
            "model": settings['model_name'],
            "input": messages,
            "max_output_tokens": max_tokens,
            "temperature": temperature
        }

        logger.info(f"OpenAI Responses API请求: {url}")
        response = requests.post(url, headers=headers, json=data, timeout=30)

        if response.status_code != 200:
            logger.error(f"OpenAI Responses API请求失败: {response.status_code} - {response.text}")
            raise Exception(f"OpenAI Responses API请求失败: {response.status_code} - {response.text}")

        result = response.json()
        # Responses API 返回 output_text 字段
        if 'output_text' in result:
            return result['output_text'].strip()
        # 兼容解析 output 数组
        for item in result.get('output', []):
            if item.get('type') == 'message':
                for content in item.get('content', []):
                    if content.get('type') == 'output_text':
                        return content['text'].strip()
        raise Exception(f"OpenAI Responses API响应格式错误: {result}")

    def _call_anthropic_api(self, settings: dict, messages: list, max_tokens: int = 100, temperature: float = 0.7) -> str:
        """调用Anthropic Claude Messages API"""
        base_url = settings['base_url'].rstrip('/')
        if base_url.endswith('/v1'):
            url = f"{base_url}/messages"
        else:
            url = f"{base_url}/v1/messages"

        headers = {
            "x-api-key": settings['api_key'],
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }

        # Anthropic 格式：system 单独提取，messages 只包含 user/assistant
        system_content = ""
        api_messages = []
        for msg in messages:
            if msg['role'] == 'system':
                system_content = msg['content']
            else:
                api_messages.append({"role": msg['role'], "content": msg['content']})

        data = {
            "model": settings['model_name'],
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": api_messages
        }
        if system_content:
            data["system"] = system_content

        logger.info(f"Anthropic API请求: {url}")
        response = requests.post(url, headers=headers, json=data, timeout=30)

        if response.status_code != 200:
            logger.error(f"Anthropic API请求失败: {response.status_code} - {response.text}")
            raise Exception(f"Anthropic API请求失败: {response.status_code} - {response.text}")

        result = response.json()
        return result['content'][0]['text'].strip()

    def _call_azure_openai_api(self, settings: dict, messages: list, max_tokens: int = 100, temperature: float = 0.7) -> str:
        """调用Azure OpenAI API"""
        base_url = settings['base_url'].rstrip('/')
        # Azure URL 格式: https://{resource}.openai.azure.com/openai/deployments/{deployment}/chat/completions?api-version=xxx
        # 用户应在 base_url 中填入完整的 deployment URL
        if '/chat/completions' in base_url:
            url = base_url
        else:
            url = f"{base_url}/chat/completions"

        if 'api-version' not in url:
            separator = '&' if '?' in url else '?'
            url = f"{url}{separator}api-version=2024-02-01"

        headers = {
            "api-key": settings['api_key'],
            "Content-Type": "application/json"
        }
        data = {
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature
        }

        logger.info(f"Azure OpenAI API请求: {url.split('?')[0]}")
        response = requests.post(url, headers=headers, json=data, timeout=30)

        if response.status_code != 200:
            logger.error(f"Azure OpenAI API请求失败: {response.status_code} - {response.text}")
            raise Exception(f"Azure OpenAI API请求失败: {response.status_code} - {response.text}")

        result = response.json()
        return result['choices'][0]['message']['content'].strip()

    def is_ai_enabled(self, cookie_id: str) -> bool:
        """检查指定账号是否启用AI回复"""
        settings = db_manager.get_ai_reply_settings(cookie_id)
        return settings['ai_enabled']
    
    def _get_chat_lock(self, chat_id: str) -> threading.Lock:
        """获取指定chat_id的锁，如果不存在则创建"""
        with self._chat_locks_lock:
            if chat_id not in self._chat_locks:
                self._chat_locks[chat_id] = threading.Lock()
            return self._chat_locks[chat_id]

    def _get_cookie_owner_user_id(self, cookie_id: str) -> Optional[int]:
        """获取cookie归属用户ID。"""
        try:
            cookie_detail = db_manager.get_cookie_details(cookie_id)
            if not cookie_detail:
                return None
            owner_user_id = cookie_detail.get('user_id')
            if owner_user_id is None:
                return None
            return int(owner_user_id)
        except Exception as e:
            logger.warning(f"获取cookie归属用户失败: cookie_id={cookie_id}, error={e}")
            return None

    def _build_shop_items_context(self, cookie_id: str, current_item_id: str = None, limit: int = 20) -> str:
        """
        构建"店铺在售链接"上下文（Agent 模式专用）。
        只列出商品标题，不含价格——价格由各链接自己的关键词回复负责，
        避免 Agent 用占位价/其他场次的价格回答买家。
        """
        try:
            items = db_manager.get_items_by_cookie(cookie_id) or []
        except Exception as e:
            logger.error(f"获取店铺在售链接失败: {e}")
            return ""

        current = str(current_item_id or '').strip()
        lines = []
        for it in items:
            item_id = str(it.get('item_id') or '').strip()
            if current and item_id == current:
                continue  # 跳过当前链接
            title = (it.get('item_title') or '').strip()
            if not title:
                continue
            lines.append(f"- {title}")
            if len(lines) >= limit:
                break

        return "\n".join(lines)

    def _build_kb_context(self, cookie_id: str, query_text: str, settings: dict) -> str:
        """按配置检索知识库并拼接上下文。"""
        if not settings.get('kb_enabled', False):
            return ""

        owner_user_id = self._get_cookie_owner_user_id(cookie_id)
        if owner_user_id is None:
            return ""

        top_k = settings.get('kb_top_k', 3)
        try:
            top_k = int(top_k)
        except Exception:
            top_k = 3
        top_k = max(1, min(top_k, 10))

        sources = db_manager.search_ai_kb_chunks(
            user_id=owner_user_id,
            cookie_id=cookie_id,
            query=query_text,
            top_k=top_k
        )
        if not sources:
            return ""

        lines = []
        for idx, source in enumerate(sources, start=1):
            title = source.get('title') or '未命名文档'
            content = (source.get('content') or '').strip()
            score = source.get('score', 0)
            if not content:
                continue
            lines.append(f"[{idx}] 标题: {title} (匹配分: {score})\n{content}")

        if not lines:
            return ""
        return "\n\n".join(lines)

    def perform_web_search(
        self,
        query: str,
        top_k: int = 3,
        timeout_sec: int = 6,
        raise_on_error: bool = False
    ) -> List[Dict[str, str]]:
        """
        轻量联网搜索（Bing RSS），返回结构化结果。
        """
        try:
            clean_query = re.sub(r"\s+", " ", str(query or "")).strip()
            if not clean_query:
                return []

            top_k = max(1, min(int(top_k or 3), 8))
            timeout_sec = max(3, min(int(timeout_sec or 6), 20))

            params = {
                "q": clean_query,
                "format": "rss",
                "setlang": "zh-Hans",
                "mkt": "zh-CN",
            }
            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0 Safari/537.36"
                ),
                "Accept": "application/rss+xml,application/xml;q=0.9,*/*;q=0.8",
                "Connection": "close",
            }

            # 生产环境下 Bing RSS 偶发 10054（对端重置连接），做多域名 + 重试兜底
            search_urls = ["https://www.bing.com/search", "https://cn.bing.com/search"]
            response = None
            last_error = None
            for search_url in search_urls:
                for attempt in range(1, 3):
                    try:
                        response = requests.get(search_url, params=params, headers=headers, timeout=timeout_sec)
                        response.raise_for_status()
                        last_error = None
                        break
                    except Exception as search_err:
                        last_error = search_err
                        logger.warning(
                            f"联网搜索尝试失败: url={search_url}, attempt={attempt}, error={search_err}"
                        )
                        time.sleep(0.2)
                if response is not None and last_error is None:
                    break

            if response is None or last_error is not None:
                raise last_error if last_error else RuntimeError("web search request failed")

            root = ET.fromstring(response.text)
            items = root.findall("./channel/item")
            results: List[Dict[str, str]] = []

            for item in items:
                title = html.unescape((item.findtext("title") or "").strip())
                link = (item.findtext("link") or "").strip()
                snippet_raw = item.findtext("description") or ""
                snippet_no_html = re.sub(r"<[^>]+>", " ", snippet_raw)
                snippet = html.unescape(re.sub(r"\s+", " ", snippet_no_html).strip())
                if link and "www.bing.com/ck/a?" in link:
                    parsed = urllib.parse.urlparse(link)
                    redirect_target = urllib.parse.parse_qs(parsed.query).get("u", [""])[0]
                    if redirect_target:
                        link = urllib.parse.unquote(redirect_target)

                if not title and not link and not snippet:
                    continue

                results.append({
                    "title": title[:200],
                    "url": link[:1000],
                    "snippet": snippet[:500],
                })

                if len(results) >= top_k:
                    break

            return results
        except Exception as e:
            if raise_on_error:
                raise
            logger.warning(f"联网搜索失败（已降级跳过）: {e}")
            return []

    def _build_web_search_context(self, message: str, item_info: dict, settings: dict) -> str:
        """按配置执行联网搜索并拼接上下文。"""
        if not settings.get("web_search_enabled", False):
            return ""

        query = re.sub(r"\s+", " ", str(message or "")).strip()
        if not query:
            return ""

        item_title = str(item_info.get("title") or "").strip()
        if item_title and item_title not in query:
            query = f"{query} {item_title}".strip()

        top_k = settings.get("web_search_top_k", 3)
        timeout_sec = settings.get("web_search_timeout_sec", 6)
        results = self.perform_web_search(query=query, top_k=top_k, timeout_sec=timeout_sec, raise_on_error=False)
        if not results:
            return ""

        lines: List[str] = []
        for idx, result in enumerate(results, start=1):
            title = result.get("title") or "未命名来源"
            url = result.get("url") or ""
            snippet = result.get("snippet") or ""
            lines.append(f"[{idx}] 标题: {title}\n链接: {url}\n摘要: {snippet}")

        return "\n\n".join(lines)
    
    def generate_reply(self, message: str, item_info: dict, chat_id: str,
                      cookie_id: str, user_id: str, item_id: str,
                      skip_wait: bool = False) -> Optional[str]:
        """
        生成AI回复 - 统一意图识别与回复生成
        AI会自动判断用户意图并生成合适的回复，避免关键词误判
        """
        if not self.is_ai_enabled(cookie_id):
            return None
        
        try:
            self._set_last_error(cookie_id, None)
            # 先保存用户消息到数据库（意图暂时设为None，后续可根据需要更新）
            message_created_at = self.save_conversation(
                chat_id, cookie_id, user_id, item_id, "user", message, intent=None
            )
            
            # 消息去抖处理
            if not skip_wait:
                logger.info(f"【{cookie_id}】消息已保存，等待10秒收集后续消息: {message[:20]}...")
                time.sleep(10)
            else:
                logger.info(f"【{cookie_id}】消息已保存（外部防抖已启用）: {message[:20]}...")
            
            # 获取该chat_id的锁，确保同一对话的消息串行处理
            chat_lock = self._get_chat_lock(chat_id)
            
            with chat_lock:
                # 检查是否有更新的消息
                query_seconds = 6 if skip_wait else 25
                recent_messages = self._get_recent_user_messages(
                    chat_id,
                    cookie_id,
                    seconds=query_seconds,
                    item_id=item_id
                )
                
                if recent_messages and len(recent_messages) > 0:
                    latest_message = recent_messages[-1]
                    if message_created_at != latest_message['created_at']:
                        logger.info(f"【{cookie_id}】检测到更新消息，跳过当前消息")
                        return None
                
                # 1. 获取AI设置
                settings = db_manager.get_ai_reply_settings(cookie_id)
                custom_prompts = json.loads(settings['custom_prompts']) if settings['custom_prompts'] else {}

                # 2. 获取对话历史
                context = self.get_conversation_context(chat_id, cookie_id, item_id=item_id)

                # 3. 获取对话轮数和议价设置（供AI参考）
                conversation_rounds = self.get_conversation_rounds(chat_id, cookie_id, item_id=item_id)
                max_bargain_rounds = settings.get('max_bargain_rounds', 3)
                max_discount_percent = settings.get('max_discount_percent', 10)
                max_discount_amount = settings.get('max_discount_amount', 100)

                # 4. 构建系统提示词（agent_mode 使用路由后的配置型 Agent）
                agent_mode = bool(settings.get('agent_mode'))
                if agent_mode:
                    selected_agent = self.agent_router.select_agent(
                        item_info=item_info,
                        custom_prompts=custom_prompts,
                    )
                    custom_agent_profiles = custom_prompts.get('agent_profiles') or []
                    if isinstance(custom_agent_profiles, dict):
                        custom_agent_profiles = list(custom_agent_profiles.values())
                    has_custom_concert = any(
                        isinstance(profile, dict)
                        and str(profile.get('agent_id') or profile.get('id') or '').strip() == 'concert'
                        for profile in custom_agent_profiles
                    )
                    legacy_prompt = None
                    if selected_agent.agent_id == 'concert' and not has_custom_concert:
                        legacy_prompt = self._build_agent_system_prompt(
                            custom_prompts,
                            settings,
                        )
                    system_prompt = self.agent_runtime.build_system_prompt(
                        selected_agent,
                        base_prompt=legacy_prompt or selected_agent.prompt,
                    )
                else:
                    selected_agent = None
                    system_prompt = self._build_unified_system_prompt(custom_prompts, settings)

                # 5. 构建商品信息
                item_desc = f"商品标题: {item_info.get('title', '未知')}\n"
                item_desc += f"商品价格: {item_info.get('price', '未知')}元\n"
                item_desc += f"商品描述: {item_info.get('desc', '无')}"

                # 5.1 检索知识库上下文（可选）
                kb_context = self._build_kb_context(cookie_id, message, settings)
                web_context = self._build_web_search_context(message, item_info, settings)

                # 5.2 Agent 模式：注入店铺在售链接列表（用于跨场次导流，不含价格）
                shop_items_context = ""
                if agent_mode:
                    shop_items_context = self._build_shop_items_context(cookie_id, current_item_id=item_id)

                # 6. 构建对话历史字符串
                context_str = ""
                if context:
                    context_str = "\n".join([
                        f"{'客户' if msg['role'] == 'user' else '客服'}: {msg['content']}" 
                        for msg in context[-10:]
                    ])

                # 7. 构建用户消息（包含所有上下文）
                if agent_mode:
                    dialogue_state = f"""- 当前对话轮数：第{conversation_rounds + 1}轮
- 价格说明：价格由链接页面和关键词回复负责，你不要报价、不要议价"""
                else:
                    dialogue_state = f"""- 当前对话轮数：第{conversation_rounds + 1}轮
- 议价限制：最多{max_bargain_rounds}轮议价后需坚持底价
- 最大可优惠：{max_discount_percent}%或{max_discount_amount}元"""
                shop_section = ""
                if agent_mode:
                    shop_section = f"""\n## 店铺在售链接（本账号其他商品，仅供判断场次归属，不要报其价格）
{shop_items_context if shop_items_context else '(暂无其他在售链接)'}

"""
                user_prompt = f"""## 商品信息
{item_desc}

## 对话历史
{context_str if context_str else '(新对话，暂无历史)'}

## 知识库命中
{kb_context if kb_context else '(未命中知识库或知识库未启用)'}

## 联网搜索命中
{web_context if web_context else '(未启用联网搜索或未命中)'}
{shop_section}
## 对话状态
{dialogue_state}

## 当前用户消息
{message}

请根据以上信息，直接回复用户："""

                # 8. 构建消息列表
                messages = [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]

                # 9. 根据API类型调用对应的AI接口
                reply = None
                api_type = self._resolve_api_type(settings)
                logger.info(f"使用 {api_type} API生成回复")

                if api_type == 'dashscope':
                    # DashScope有两种模式：
                    # 1) /apps/{app_id} 应用模式 -> 走百炼应用API
                    # 2) compatible-mode/v1 兼容模式 -> 走OpenAI Chat Completions
                    if self._is_dashscope_app_api(settings):
                        reply = self._call_dashscope_api(settings, messages, max_tokens=150, temperature=0.7)
                    else:
                        logger.info("DashScope检测为兼容模式（非/apps/），改走OpenAI兼容Chat API")
                        reply = self._call_openai_chat_api(settings, messages, max_tokens=150, temperature=0.7)
                elif api_type == 'gemini':
                    reply = self._call_gemini_api(settings, messages, max_tokens=150, temperature=0.7)
                elif api_type == 'openai_responses':
                    reply = self._call_openai_responses_api(settings, messages, max_tokens=150, temperature=0.7)
                elif api_type == 'anthropic':
                    reply = self._call_anthropic_api(settings, messages, max_tokens=150, temperature=0.7)
                elif api_type == 'azure_openai':
                    reply = self._call_azure_openai_api(settings, messages, max_tokens=150, temperature=0.7)
                else:
                    # openai / ollama / 空值 均走 chat/completions
                    reply = self._call_openai_chat_api(settings, messages, max_tokens=150, temperature=0.7)

                # 10. Agent 回复统一校验，避免把明确违规内容直接发给买家
                if agent_mode and selected_agent:
                    guard_result = self.response_guard.validate(
                        reply,
                        selected_agent,
                        item_info,
                    )
                    if not guard_result.allowed:
                        logger.warning(
                            f"Agent回复触发统一校验: agent={selected_agent.agent_id}, "
                            f"reasons={guard_result.reasons}"
                        )
                        reply = self.response_guard.repair(reply, guard_result)

                # 11. 保存AI回复到对话记录
                self.save_conversation(chat_id, cookie_id, user_id, item_id, "assistant", reply, intent=None)
                
                logger.info(f"AI回复生成成功 (账号: {cookie_id}): {reply}")
                self._set_last_error(cookie_id, None)
                return reply
                
        except Exception as e:
            logger.error(f"AI回复生成失败 {cookie_id}: {e}")
            self._set_last_error(cookie_id, str(e))
            if hasattr(e, 'response') and hasattr(e.response, 'url'):
                logger.error(f"请求URL: {e.response.url}")
            if hasattr(e, 'request') and hasattr(e.request, 'url'):
                logger.error(f"请求URL: {e.request.url}")
            return None

    async def generate_reply_async(self, message: str, item_info: dict, chat_id: str,
                                   cookie_id: str, user_id: str, item_id: str,
                                   skip_wait: bool = False) -> Optional[str]:
        """
        异步包装器：在独立线程池中执行同步的 `generate_reply`，并返回结果。
        这样可以在异步代码中直接 await，而不阻塞事件循环。
        """
        try:
            import asyncio as _asyncio
            return await _asyncio.to_thread(self.generate_reply, message, item_info, chat_id, cookie_id, user_id, item_id, skip_wait)
        except Exception as e:
            logger.error(f"异步生成回复失败: {e}")
            return None
    
    def get_conversation_context(
        self,
        chat_id: str,
        cookie_id: str,
        limit: int = 20,
        item_id: str = None
    ) -> List[Dict]:
        """获取对话上下文"""
        try:
            normalized_item_id = str(item_id or '').strip()
            with db_manager.lock:
                cursor = db_manager.conn.cursor()
                if normalized_item_id:
                    cursor.execute(
                        '''
                        SELECT role, content FROM ai_conversations 
                        WHERE chat_id = ? AND cookie_id = ? AND item_id = ?
                        ORDER BY created_at DESC LIMIT ?
                        ''',
                        (chat_id, cookie_id, normalized_item_id, limit)
                    )
                else:
                    cursor.execute(
                        '''
                        SELECT role, content FROM ai_conversations 
                        WHERE chat_id = ? AND cookie_id = ? 
                        ORDER BY created_at DESC LIMIT ?
                        ''',
                        (chat_id, cookie_id, limit)
                    )
                
                results = cursor.fetchall()
                context = [{"role": row[0], "content": row[1]} for row in reversed(results)]
                return context
        except Exception as e:
            logger.error(f"获取对话上下文失败: {e}")
            return []
    
    def save_conversation(self, chat_id: str, cookie_id: str, user_id: str, 
                         item_id: str, role: str, content: str, intent: str = None) -> Optional[str]:
        """保存对话记录，返回创建时间"""
        try:
            with db_manager.lock:
                cursor = db_manager.conn.cursor()
                cursor.execute('''
                INSERT INTO ai_conversations 
                (cookie_id, chat_id, user_id, item_id, role, content, intent)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (cookie_id, chat_id, user_id, item_id, role, content, intent))
                db_manager.conn.commit()
                
                # 获取刚插入记录的created_at
                cursor.execute('''
                SELECT created_at FROM ai_conversations 
                WHERE rowid = last_insert_rowid()
                ''')
                result = cursor.fetchone()
                return result[0] if result else None
        except Exception as e:
            logger.error(f"保存对话记录失败: {e}")
            return None

    def get_conversation_rounds(self, chat_id: str, cookie_id: str, item_id: str = None) -> int:
        """获取对话轮数（用户消息数量）"""
        try:
            normalized_item_id = str(item_id or '').strip()
            with db_manager.lock:
                cursor = db_manager.conn.cursor()
                if normalized_item_id:
                    cursor.execute(
                        '''
                        SELECT COUNT(*) FROM ai_conversations 
                        WHERE chat_id = ? AND cookie_id = ? AND item_id = ? AND role = 'user'
                        ''',
                        (chat_id, cookie_id, normalized_item_id)
                    )
                else:
                    cursor.execute(
                        '''
                        SELECT COUNT(*) FROM ai_conversations 
                        WHERE chat_id = ? AND cookie_id = ? AND role = 'user'
                        ''',
                        (chat_id, cookie_id)
                    )
                
                result = cursor.fetchone()
                return result[0] if result else 0
        except Exception as e:
            logger.error(f"获取对话轮数失败: {e}")
            return 0
    
    def _get_recent_user_messages(
        self,
        chat_id: str,
        cookie_id: str,
        seconds: int = 2,
        item_id: str = None
    ) -> List[Dict]:
        """获取最近seconds秒内的所有用户消息（包含内容和时间戳）"""
        try:
            normalized_item_id = str(item_id or '').strip()
            with db_manager.lock:
                cursor = db_manager.conn.cursor()
                # 先查询所有该chat的user消息，用于调试
                if normalized_item_id:
                    cursor.execute(
                        '''
                        SELECT content, created_at, 
                               julianday('now') - julianday(created_at) as time_diff_days,
                               (julianday('now') - julianday(created_at)) * 86400.0 as time_diff_seconds
                        FROM ai_conversations 
                        WHERE chat_id = ? AND cookie_id = ? AND item_id = ? AND role = 'user' 
                        ORDER BY created_at DESC LIMIT 10
                        ''',
                        (chat_id, cookie_id, normalized_item_id)
                    )
                else:
                    cursor.execute(
                        '''
                        SELECT content, created_at, 
                               julianday('now') - julianday(created_at) as time_diff_days,
                               (julianday('now') - julianday(created_at)) * 86400.0 as time_diff_seconds
                        FROM ai_conversations 
                        WHERE chat_id = ? AND cookie_id = ? AND role = 'user' 
                        ORDER BY created_at DESC LIMIT 10
                        ''',
                        (chat_id, cookie_id)
                    )
                
                all_messages = cursor.fetchall()
                logger.info(
                    f"【调试】chat_id={chat_id}, item_id={normalized_item_id or '-'} 最近10条user消息: "
                    f"{[(msg[0][:10], msg[1], f'{msg[3]:.2f}秒前') for msg in all_messages]}"
                )
                
                # 正式查询
                if normalized_item_id:
                    cursor.execute(
                        '''
                        SELECT content, created_at FROM ai_conversations 
                        WHERE chat_id = ? AND cookie_id = ? AND item_id = ? AND role = 'user' 
                        AND julianday('now') - julianday(created_at) < (? / 86400.0)
                        ORDER BY created_at ASC
                        ''',
                        (chat_id, cookie_id, normalized_item_id, seconds)
                    )
                else:
                    cursor.execute(
                        '''
                        SELECT content, created_at FROM ai_conversations 
                        WHERE chat_id = ? AND cookie_id = ? AND role = 'user' 
                        AND julianday('now') - julianday(created_at) < (? / 86400.0)
                        ORDER BY created_at ASC
                        ''',
                        (chat_id, cookie_id, seconds)
                    )
                
                results = cursor.fetchall()
                return [{"content": row[0], "created_at": row[1]} for row in results]
        except Exception as e:
            logger.error(f"获取最近用户消息列表失败: {e}")
            return []
    


# 全局AI回复引擎实例
ai_reply_engine = AIReplyEngine()
