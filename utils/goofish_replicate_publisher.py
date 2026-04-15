import asyncio
import mimetypes
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import urlparse, urlunparse

import aiohttp
import yaml
from loguru import logger
from playwright.async_api import async_playwright
from app.core.runtime_paths import resolve_project_path


class GoofishReplicateError(Exception):
    """濠㈣泛绉撮崺銏ゅ矗閹存繄婵炵繝鑳堕埢濂告煥濞嗘帡濡"""


class GoofishReplicatePublisher:
    """閻忓繐妫欏闈涒攦閹版珜闁告繀妞掓穱濠囧箒瀹曟劙鎳涙慨鈺傜箙閸樻牠宕氭导瀛橈紳濡ゅ摜鍘у畷鐘碘偓纭呮硾瑜板倻鏁崘鈧濡"""

    PUBLISH_URL = "https://seller.goofish.com/?site=COMMONPRO#/seller-item/publish"
    SELLER_HOME_URL = "https://seller.goofish.com/?site=COMMONPRO#/seller-home"

    DEFAULT_SELECTORS: Dict[str, Any] = {
        "publish_entry_texts": ["发布", "发闲置", "去发布", "发布宝贝"],
        "publish_success_texts": ["发布成功", "宝贝发布成功", "出售中", "已上架"],
        "category_target_text": "其他闲置",
        "title_keywords": ["标题", "title", "商品标题"],
        "title_selectors": [
            "input[placeholder*='标题']",
            "textarea[placeholder*='标题']",
            "input[name*='title']",
            "textarea[name*='title']",
            "[data-name*='title'] input",
            "[data-name*='title'] textarea",
            "[contenteditable='true'][placeholder*='标题']",
            "[contenteditable='true'][aria-label*='标题']",
        ],
        "description_keywords": ["文案", "描述", "详情", "description"],
        "description_selectors": [
            "textarea[placeholder*='描述']",
            "textarea[placeholder*='详情']",
            "textarea[name*='desc']",
            "textarea[name*='description']",
            "[data-name*='desc'] textarea",
            "[data-name*='description'] textarea",
            "[contenteditable='true'][placeholder*='描述']",
            "[contenteditable='true'][aria-label*='描述']",
            "[contenteditable='true'][data-placeholder*='描述']",
        ],
        "sale_price_keywords": ["价格", "price", "售价", "卖价", "现价"],
        "sale_price_selectors": [
            "input[placeholder*='售价']",
            "input[placeholder*='价格']",
            "input[name*='price']",
            "input[name*='salePrice']",
            "input[data-name*='price']",
        ],
        "origin_price_keywords": ["原价", "划线价", "参考价"],
        "origin_price_selectors": [
            "input[placeholder*='原价']",
            "input[placeholder*='划线']",
            "input[name*='origin']",
            "input[name*='marketPrice']",
            "input[data-name*='origin']",
        ],
        "stock_keywords": ["库存", "数量", "件数", "stock"],
        "stock_selectors": [
            "input[placeholder*='库存']",
            "input[placeholder*='数量']",
            "input[name*='stock']",
            "input[name*='quantity']",
            "input[data-name*='stock']",
        ],
        "location_keywords": ["发货地", "所在地", "地址", "location"],
        "location_selectors": [
            "input[placeholder*='发货地']",
            "input[placeholder*='所在地']",
            "input[placeholder*='地址']",
            "input[name*='location']",
            "input[name*='address']",
            "input[data-name*='location']",
        ],
        "category_keywords": ["分类", "类目", "商品分类"],
        "publish_button_texts": ["立即发布", "发布", "确认发布"],
    }

    def __init__(self, cookie_string: str, cookie_id: str = "unknown", headless: bool = False):
        self.cookie_string = str(cookie_string or "").strip()
        self.cookie_id = cookie_id or "unknown"
        self.headless = bool(headless)
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
        self._temp_dir: Optional[tempfile.TemporaryDirectory] = None
        self.selector_config = self._load_selector_overrides()
        self.stock_default = self._env_int("PUBLISH_STOCK_DEFAULT", 1)
        self.location_mode = str(os.getenv("PUBLISH_LOCATION_MODE", "auto") or "auto").strip().lower()
        self.price_factor = self._env_float("PUBLISH_PRICE_FACTOR", 1.0)
        self.price_offset = self._env_float("PUBLISH_PRICE_OFFSET", 0.0)
        self.fill_origin_price = self._env_bool("PUBLISH_FILL_ORIGINAL_PRICE", False)
        self._dialog_count = 0

    @staticmethod
    def _env_bool(name: str, default: bool) -> bool:
        raw = str(os.getenv(name, str(default)) or "").strip().lower()
        if raw in {"1", "true", "yes", "on"}:
            return True
        if raw in {"0", "false", "no", "off"}:
            return False
        return bool(default)

    @staticmethod
    def _env_int(name: str, default: int) -> int:
        raw = str(os.getenv(name, str(default)) or "").strip()
        try:
            return int(raw)
        except Exception:
            return int(default)

    @staticmethod
    def _env_float(name: str, default: float) -> float:
        raw = str(os.getenv(name, str(default)) or "").strip()
        try:
            return float(raw)
        except Exception:
            return float(default)

    @classmethod
    def _merge_selector_config(cls, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        merged = dict(base)
        for key, value in (override or {}).items():
            if isinstance(value, dict) and isinstance(merged.get(key), dict):
                nested = dict(merged.get(key) or {})
                nested.update(value)
                merged[key] = nested
            else:
                merged[key] = value
        return merged

    @classmethod
    def _load_selector_overrides(cls) -> Dict[str, Any]:
        config_path = resolve_project_path("utils", "publish_selectors.yaml", must_exist=True)
        if config_path is None:
            config_path = Path(__file__).with_name("publish_selectors.yaml")
        merged = dict(cls.DEFAULT_SELECTORS)
        if not config_path.exists():
            return merged

        try:
            loaded = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
            if not isinstance(loaded, dict):
                logger.warning(f"闁告瑦鍨电粩鐑芥焻婢跺闁革絻鍔戦崢銈囩磾閻楃韫囨梹锟ラ柡浣哥墳缁辨繆绠涢悾灞炬: {config_path}")
                return merged
            return cls._merge_selector_config(merged, loaded)
        except Exception as e:
            logger.warning(f"闁告梻濮惧ù鍥矗閹存繄闂佺€氥劑宕抽妸鈺佸赋缂傚啨浜奸悹鎰╁劵缁辨繃鎷呯捄銊︽殢濮掓稒闂佹澘绉堕悿? {e}")
            return merged

    async def _emit_progress(
        self,
        callback: Optional[Callable[[str], Any]],
        message: str
    ) -> None:
        if callback is None:
            return
        result = callback(message)
        if asyncio.iscoroutine(result):
            await result

    @staticmethod
    def _parse_cookie_string(cookie_string: str) -> List[Dict[str, str]]:
        cookies: List[Dict[str, str]] = []
        for cookie_pair in str(cookie_string or "").split(";"):
            if "=" not in cookie_pair:
                continue
            name, value = cookie_pair.split("=", 1)
            name = name.strip()
            value = value.strip()
            if not name:
                continue
            cookies.append(
                {
                    "name": name,
                    "value": value,
                    "domain": ".goofish.com",
                    "path": "/",
                }
            )
        return cookies

    async def _init_browser(self) -> None:
        if not self.cookie_string:
            raise GoofishReplicateError("Cookie is empty or invalid")

        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-blink-features=AutomationControlled",
            ],
        )
        self.context = await self.browser.new_context(
            viewport={"width": 1440, "height": 980},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
        )
        cookies = self._parse_cookie_string(self.cookie_string)
        if not cookies:
            raise GoofishReplicateError("Cookie is empty or invalid")
        await self.context.add_cookies(cookies)
        self.context.on("page", lambda new_page: asyncio.create_task(self._handle_new_page(new_page)))
        self.page = await self.context.new_page()
        await self._bind_page_runtime(self.page)

    async def close(self) -> None:
        try:
            if self.page:
                await self.page.close()
        except Exception:
            pass
        try:
            if self.context:
                await self.context.close()
        except Exception:
            pass
        try:
            if self.browser:
                await self.browser.close()
        except Exception:
            pass
        try:
            if self.playwright:
                await self.playwright.stop()
        except Exception:
            pass
        self.page = None
        self.context = None
        self.browser = None
        self.playwright = None
        if self._temp_dir:
            try:
                self._temp_dir.cleanup()
            except Exception:
                pass
            self._temp_dir = None

    async def _bind_page_runtime(self, page: Any) -> None:
        if not page:
            return
        try:
            page.on("dialog", lambda dialog: asyncio.create_task(self._handle_dialog(dialog)))
        except Exception:
            pass

    async def _handle_dialog(self, dialog: Any) -> None:
        self._dialog_count += 1
        try:
            dialog_type = str(getattr(dialog, "type", "") or "").strip()
            dialog_msg = str(getattr(dialog, "message", "") or "").strip()
            logger.warning(f"[{self.cookie_id}] page dialog detected ({dialog_type}): {dialog_msg[:120]}")
            await dialog.accept()
        except Exception:
            try:
                await dialog.dismiss()
            except Exception:
                pass

    async def _handle_new_page(self, new_page: Any) -> None:
        try:
            await self._bind_page_runtime(new_page)
            try:
                await new_page.wait_for_load_state("domcontentloaded", timeout=15000)
            except Exception:
                pass
            if new_page and not new_page.is_closed():
                url = str(getattr(new_page, "url", "") or "").lower()
                if "seller.goofish.com" in url or "goofish.com" in url:
                    self.page = new_page
        except Exception:
            pass

    async def _sync_active_page(self) -> None:
        if not self.context:
            return
        try:
            alive_pages = [p for p in (self.context.pages or []) if not p.is_closed()]
        except Exception:
            return
        if not alive_pages:
            return
        publish_page = next((p for p in alive_pages if "seller-item/publish" in str(p.url or "").lower()), None)
        if publish_page:
            self.page = publish_page
            return
        seller_page = next((p for p in alive_pages if "seller.goofish.com" in str(p.url or "").lower()), None)
        if seller_page:
            self.page = seller_page
            return
        if not self.page or self.page.is_closed():
            self.page = alive_pages[-1]

    @staticmethod
    def _normalize_text(value: Any) -> str:
        return str(value or "").strip()

    @staticmethod
    def _to_float(value: Any) -> Optional[float]:
        text = str(value or "").strip()
        if not text:
            return None
        text = text.replace("濡", "").replace("闁", "").replace(",", "").strip()
        try:
            return float(text)
        except Exception:
            return None

    @staticmethod
    def _format_price(value: float) -> str:
        normalized = round(float(value), 2)
        if int(normalized) == normalized:
            return str(int(normalized))
        return f"{normalized:.2f}"

    @staticmethod
    def _normalize_url(url: str) -> str:
        text = str(url or "").strip()
        if not text:
            return ""
        if text.startswith("//"):
            return f"https:{text}"
        if text.startswith("http://img.alicdn.com/"):
            return "https://img.alicdn.com/" + text[len("http://img.alicdn.com/"):]
        if text.startswith("http://gw.alicdn.com/"):
            return "https://gw.alicdn.com/" + text[len("http://gw.alicdn.com/"):]
        return text

    @staticmethod
    def _build_image_url_candidates(image_url: str) -> List[str]:
        normalized = GoofishReplicatePublisher._normalize_url(image_url)
        if not normalized:
            return []

        candidates: List[str] = []

        def _add_candidate(value: str) -> None:
            value = GoofishReplicatePublisher._normalize_url(value)
            if value and value not in candidates:
                candidates.append(value)
            if value.startswith("http://"):
                https_value = "https://" + value[len("http://"):]
                if https_value not in candidates:
                    candidates.append(https_value)

        _add_candidate(normalized)

        try:
            parsed = urlparse(normalized)
            if parsed.scheme and parsed.netloc:
                if parsed.query:
                    without_query = urlunparse(parsed._replace(query="", fragment=""))
                    _add_candidate(without_query)

                host = (parsed.netloc or "").lower()
                if host.endswith("alicdn.com"):
                    path = parsed.path or ""
                    if path.lower().endswith(".webp"):
                        non_webp_path = path[:-5]
                        _add_candidate(urlunparse(parsed._replace(path=non_webp_path, query="", fragment="")))

                    base_match = re.match(
                        r"(?is)^(?P<base>.+?\.(?:jpg|jpeg|png|gif|bmp))(?:_[^/?#]+)*(?:\.webp)?$",
                        path,
                    )
                    if base_match:
                        base_path = base_match.group("base")
                        _add_candidate(urlunparse(parsed._replace(path=base_path, query="", fragment="")))
        except Exception:
            pass

        deduped: List[str] = []
        for url in candidates:
            if url and url not in deduped:
                deduped.append(url)
        return deduped

    @staticmethod
    def _deduplicate_urls(urls: List[str]) -> List[str]:
        result: List[str] = []
        for url in urls:
            normalized = GoofishReplicatePublisher._normalize_url(url)
            if normalized and normalized not in result:
                result.append(normalized)
        return result

    async def _is_on_publish_page(self) -> bool:
        await self._sync_active_page()
        if not self.page or self.page.is_closed():
            return False
        try:
            return "seller-item/publish" in str(self.page.url or "").lower()
        except Exception:
            return False

    async def _dismiss_common_overlays(self) -> None:
        if not self.page:
            return
        script = """
        () => {
            const closeTexts = [
                '闁瑰瓨鍨归悡锟犳焼閹捐尙鍟?, '闁诲劦娴滅偓绂?, '闁稿繑濞婂Λ?, '缂佸绉撮幃?, '濞寸姰鍎遍幃妤呭礃瀹?, '闁告艾鏈崜?,
                '缁?, '闁告瑦鐗楃粔?, '缂佸绉撮幃妤呭礃瀹?, '濞戞挸闁告劕绉?, '闁哄棗鍊风粭?, '閻犲搫鐤囩换?
            ];
            let clicked = 0;
            const clickNode = (node) => {
                try {
                    if (!node) return false;
                    const style = window.getComputedStyle(node);
                    if (style.display === 'none' || style.visibility === 'hidden') return false;
                    node.click();
                    return true;
                } catch (_) {
                    return false;
                }
            };

            const closeSelectors = [
                '.next-dialog-close',
                '.ant-modal-close',
                '.ant-modal-close-x',
                '[aria-label="闁稿繑濞婂Λ?]',
                '.btn-close',
                '.close',
                '.next-dialog .next-icon-close',
                '.next-dialog [role="button"][class*="close"]'
            ];
            for (const selector of closeSelectors) {
                document.querySelectorAll(selector).forEach((node) => {
                    if (clickNode(node)) clicked += 1;
                });
            }

            const clickable = Array.from(document.querySelectorAll('button, a, span, div[role="button"]'));
            for (const node of clickable) {
                const txt = String(node.textContent || '').trim();
                if (!txt) continue;
                if (closeTexts.some(t => txt.includes(t))) {
                    if (clickNode(node)) clicked += 1;
                }
            }
            return clicked;
        }
        """
        try:
            clicked = int(await self.page.evaluate(script) or 0)
            if clicked > 0:
                await self.page.wait_for_timeout(600)
        except Exception:
            pass

    async def _click_text_target(self, text: str) -> bool:
        await self._sync_active_page()
        if not self.page or self.page.is_closed():
            return False
        target = str(text or "").strip()
        if not target:
            return False

        candidates = [
            f"button:has-text('{target}')",
            f"a:has-text('{target}')",
            f"[role='button']:has-text('{target}')",
            f"text={target}",
        ]
        pages_and_frames = [self.page]
        try:
            pages_and_frames.extend(self.page.frames)
        except Exception:
            pass

        for container in pages_and_frames:
            for selector in candidates:
                try:
                    locator = container.locator(selector).first
                    if await locator.count() == 0:
                        continue
                    await locator.scroll_into_view_if_needed(timeout=1500)
                    await locator.click(timeout=1800)
                    await self.page.wait_for_timeout(800)
                    await self._sync_active_page()
                    await self._dismiss_common_overlays()
                    return True
                except Exception:
                    continue
        return False

    async def _ensure_publish_page(self) -> None:
        await self._sync_active_page()
        if not self.page or self.page.is_closed():
            raise GoofishReplicateError("replicate workflow failed")

        try:
            await self.page.goto(self.PUBLISH_URL, wait_until="domcontentloaded", timeout=60000)
            await self.page.wait_for_timeout(1500)
            await self._dismiss_common_overlays()
            await self._sync_active_page()
            if await self._is_on_publish_page():
                return
        except Exception:
            pass

        try:
            await self.page.goto(self.SELLER_HOME_URL, wait_until="domcontentloaded", timeout=60000)
            await self.page.wait_for_timeout(1200)
            await self._dismiss_common_overlays()
        except Exception:
            pass

        for text in self.selector_config.get("publish_entry_texts", []):
            if await self._click_text_target(str(text or "")):
                await self.page.wait_for_timeout(1200)
                await self._sync_active_page()
                await self._dismiss_common_overlays()
                if await self._is_on_publish_page():
                    return

        await self.page.goto(self.PUBLISH_URL, wait_until="domcontentloaded", timeout=60000)
        await self.page.wait_for_timeout(1800)
        await self._dismiss_common_overlays()
        await self._sync_active_page()
        if not await self._is_on_publish_page():
            raise GoofishReplicateError("replicate workflow failed")

    async def _fill_by_label_keywords(self, keywords: List[str], value: str, multiline: bool = False) -> bool:
        await self._sync_active_page()
        if not self.page or self.page.is_closed():
            return False
        text = str(value or "")
        if text == "":
            return False

        script = """
        ({ keywords, value, multiline }) => {
            const keywordList = (keywords || []).map(k => String(k || '').toLowerCase()).filter(Boolean);
            if (!keywordList.length) return false;

            const nodes = Array.from(document.querySelectorAll('input, textarea, [contenteditable=\"true\"]'));
            const getHint = (el) => {
                const attrs = [
                    el.getAttribute('placeholder'),
                    el.getAttribute('aria-label'),
                    el.getAttribute('name'),
                    el.getAttribute('id'),
                    el.getAttribute('data-name'),
                    el.getAttribute('title')
                ];
                const nearby = el.closest('label, .form-item, .form-row, .next-form-item, .form-group, .ant-form-item');
                if (nearby) attrs.push(nearby.textContent || '');
                const prev = el.previousElementSibling;
                if (prev) attrs.push(prev.textContent || '');
                return attrs.join(' ').toLowerCase();
            };

            for (const el of nodes) {
                const hint = getHint(el);
                if (!keywordList.some(k => hint.includes(k))) continue;
                if (el.hasAttribute('disabled') || el.getAttribute('aria-disabled') === 'true') continue;
                const tag = (el.tagName || '').toLowerCase();
                if (tag === 'input' && multiline) continue;
                try {
                    el.focus();
                    if (el.isContentEditable) {
                        el.innerText = String(value ?? '');
                        el.dispatchEvent(new Event('input', { bubbles: true }));
                        el.dispatchEvent(new Event('change', { bubbles: true }));
                        return true;
                    }
                    el.value = String(value ?? '');
                    el.dispatchEvent(new Event('input', { bubbles: true }));
                    el.dispatchEvent(new Event('change', { bubbles: true }));
                    return true;
                } catch (_) {}
            }
            return false;
        }
        """
        frames = []
        try:
            frames = [self.page.main_frame, *self.page.frames]
        except Exception:
            frames = [self.page.main_frame]

        for frame in frames:
            try:
                if bool(await frame.evaluate(script, {"keywords": keywords, "value": text, "multiline": multiline})):
                    return True
            except Exception:
                continue
        return False

    async def _fill_by_selectors(self, selectors: List[str], value: str, multiline: bool = False) -> bool:
        await self._sync_active_page()
        if not self.page or self.page.is_closed():
            return False
        text = str(value or "")
        if text == "":
            return False

        selector_list = [str(selector or "").strip() for selector in (selectors or []) if str(selector or "").strip()]
        if not selector_list:
            return False

        try:
            frames = [self.page.main_frame, *self.page.frames]
        except Exception:
            frames = [self.page.main_frame]

        set_value_script = """
        ({ value, multiline }) => {
            const target = document.activeElement;
            if (!target) return false;
            const tag = String(target.tagName || '').toLowerCase();
            if (target.isContentEditable) {
                target.innerText = String(value ?? '');
                target.dispatchEvent(new Event('input', { bubbles: true }));
                target.dispatchEvent(new Event('change', { bubbles: true }));
                return true;
            }
            if (tag === 'textarea') {
                target.value = String(value ?? '');
                target.dispatchEvent(new Event('input', { bubbles: true }));
                target.dispatchEvent(new Event('change', { bubbles: true }));
                return true;
            }
            if (tag === 'input') {
                const type = String(target.getAttribute('type') || '').toLowerCase();
                if (type && ['checkbox', 'radio', 'file', 'button', 'submit'].includes(type)) return false;
                target.value = String(value ?? '');
                target.dispatchEvent(new Event('input', { bubbles: true }));
                target.dispatchEvent(new Event('change', { bubbles: true }));
                return true;
            }
            return false;
        }
        """

        for frame in frames:
            for selector in selector_list:
                try:
                    locator = frame.locator(selector).first
                    if await locator.count() == 0:
                        continue
                    await locator.scroll_into_view_if_needed(timeout=1200)
                except Exception:
                    continue

                try:
                    await locator.click(timeout=1500)
                except Exception:
                    pass

                try:
                    tag_name = await locator.evaluate("node => String(node.tagName || '').toLowerCase()")
                except Exception:
                    tag_name = ""

                try:
                    if tag_name in {"input", "textarea"}:
                        if tag_name == "input" and multiline:
                            continue
                        await locator.fill(text, timeout=2000)
                        return True
                except Exception:
                    pass

                try:
                    if bool(await frame.evaluate(set_value_script, {"value": text, "multiline": multiline})):
                        return True
                except Exception:
                    continue

        return False

    async def _fill_field(self, field_prefix: str, value: str, multiline: bool = False) -> bool:
        selector_key = f"{field_prefix}_selectors"
        keyword_key = f"{field_prefix}_keywords"
        selectors = list(self.selector_config.get(selector_key) or [])
        if selectors and await self._fill_by_selectors(selectors, value, multiline=multiline):
            return True
        keywords = list(self.selector_config.get(keyword_key) or [])
        if keywords and await self._fill_by_label_keywords(keywords, value, multiline=multiline):
            return True
        return False

    async def _inspect_field(self, keywords: List[str]) -> Dict[str, Any]:
        await self._sync_active_page()
        if not self.page or self.page.is_closed():
            return {"found": False, "value": "", "required": False}

        script = """
        ({ keywords }) => {
            const keywordList = (keywords || []).map(k => String(k || '').toLowerCase()).filter(Boolean);
            if (!keywordList.length) return { found: false, value: '', required: false };
            const nodes = Array.from(document.querySelectorAll('input, textarea, [contenteditable=\"true\"]'));

            const collectHint = (el) => {
                const attrs = [
                    el.getAttribute('placeholder'),
                    el.getAttribute('aria-label'),
                    el.getAttribute('name'),
                    el.getAttribute('id'),
                    el.getAttribute('data-name'),
                    el.getAttribute('title')
                ];
                const group = el.closest('label, .form-item, .form-row, .next-form-item, .form-group, .ant-form-item');
                if (group) attrs.push(group.textContent || '');
                const prev = el.previousElementSibling;
                if (prev) attrs.push(prev.textContent || '');
                return attrs.join(' ').toLowerCase();
            };

            const isRequired = (el) => {
                if (el.required) return true;
                if ((el.getAttribute('aria-required') || '').toLowerCase() === 'true') return true;
                const group = el.closest('label, .form-item, .form-row, .next-form-item, .form-group, .ant-form-item');
                const text = (group ? group.textContent : '') || '';
                return text.includes('*') || text.includes('闊洤鎳庨敐");
            };

            for (const el of nodes) {
                const hint = collectHint(el);
                if (!keywordList.some(k => hint.includes(k))) continue;
                let value = '';
                if (el.isContentEditable) {
                    value = (el.innerText || '').trim();
                } else {
                    value = String(el.value || '').trim();
                }
                return { found: true, value, required: isRequired(el) };
            }
            return { found: false, value: '', required: false };
        }
        """
        frames = []
        try:
            frames = [self.page.main_frame, *self.page.frames]
        except Exception:
            frames = [self.page.main_frame]

        for frame in frames:
            try:
                result = await frame.evaluate(script, {"keywords": keywords})
            except Exception:
                continue
            if not isinstance(result, dict):
                continue
            found = bool(result.get("found"))
            if found:
                return {
                    "found": True,
                    "value": str(result.get("value") or "").strip(),
                    "required": bool(result.get("required")),
                }
        return {"found": False, "value": "", "required": False}

    async def _set_category_target(self, target_text: str) -> bool:
        await self._sync_active_page()
        if not self.page or self.page.is_closed():
            return False
        target_text = str(target_text or "").strip()
        if not target_text:
            return False

        await self._dismiss_common_overlays()
        category_keywords = list(self.selector_config.get("category_keywords") or [])
        category_opened = await self._click_text_target("闁告帒妫涚悮") or await self._click_text_target("缂佸吹濞")
        if not category_opened and category_keywords:
            await self._fill_by_label_keywords(category_keywords, target_text, multiline=False)
            await self.page.wait_for_timeout(500)

        if await self._click_text_target(target_text):
            await self.page.wait_for_timeout(600)
            return True

        try:
            updated = await self.page.evaluate(
                """
                (targetText) => {
                    const selectors = [
                        'input[name*=\"category\"]',
                        'input[name*=\"catId\"]',
                        'input[name*=\"categoryId\"]',
                        'select[name*=\"category\"]',
                    ];
                    let count = 0;
                    for (const selector of selectors) {
                        for (const node of document.querySelectorAll(selector)) {
                            try {
                                node.value = String(targetText);
                                node.dispatchEvent(new Event('input', { bubbles: true }));
                                node.dispatchEvent(new Event('change', { bubbles: true }));
                                count += 1;
                            } catch (_) {}
                        }
                    }
                    return count;
                }
                """,
                target_text,
            )
            return int(updated or 0) > 0
        except Exception:
            return False

    async def _set_category_by_id(self, category_id: str) -> bool:
        await self._sync_active_page()
        if not self.page or self.page.is_closed():
            return False
        category_id = str(category_id or "").strip()
        if not category_id:
            return False

        script = """
        (categoryId) => {
            const selectors = [
                'input[name*="categoryId"]',
                'input[name*="catId"]',
                'input[name*="channelCatId"]',
                'input[id*="categoryId"]',
                'input[id*="catId"]',
                'select[name*="categoryId"]',
                'select[name*="catId"]',
                '[data-name*="categoryId"] input',
                '[data-name*="catId"] input'
            ];
            let updated = 0;
            for (const selector of selectors) {
                const nodes = document.querySelectorAll(selector);
                for (const node of nodes) {
                    try {
                        if (node.disabled) continue;
                        node.value = String(categoryId);
                        node.dispatchEvent(new Event('input', { bubbles: true }));
                        node.dispatchEvent(new Event('change', { bubbles: true }));
                        updated += 1;
                    } catch (_) {}
                }
            }
            return updated;
        }
        """
        try:
            frames = [self.page.main_frame, *self.page.frames]
        except Exception:
            frames = [self.page.main_frame]

        for frame in frames:
            try:
                updated = int(await frame.evaluate(script, category_id) or 0)
                if updated > 0:
                    await self.page.wait_for_timeout(500)
                    return True
            except Exception:
                continue
        return False

    def _build_location_candidate(self, item_payload: Dict[str, Any]) -> str:
        draft = item_payload.get("draft") if isinstance(item_payload, dict) else {}
        item = item_payload.get("item") if isinstance(item_payload, dict) else {}
        candidate_text = "\n".join(
            [
                str((draft or {}).get("description") or ""),
                str((draft or {}).get("title") or ""),
                str((item or {}).get("keyword") or ""),
                str((item or {}).get("title") or ""),
                str((item or {}).get("link") or ""),
            ]
        ).strip()
        if not candidate_text:
            return ""

        match = re.search(
            r"(??|??|??|??|??|??|??|[\u4e00-\u9fa5]{2,8}(?:?|?|???|?????)?)",
            candidate_text,
        )
        if match:
            return match.group(1)
        return ""

    def _resolve_image_urls(self, item_payload: Dict[str, Any]) -> List[str]:
        draft = item_payload.get("draft") if isinstance(item_payload, dict) else {}
        item = item_payload.get("item") if isinstance(item_payload, dict) else {}
        preferred = (draft or {}).get("preferred_image_urls") or []
        item_images = (item or {}).get("image_urls") or []
        fallback_images = item_payload.get("images") or []
        main_image = str(item_payload.get("main_image") or "").strip()
        if not main_image:
            main_image = str((item or {}).get("main_image") or "").strip()
        source = preferred if preferred else (item_images if item_images else fallback_images)
        if not isinstance(source, list):
            source = []
        merged: List[str] = []
        if main_image:
            merged.append(main_image)
        merged.extend([str(url or "").strip() for url in source if str(url or "").strip()])
        return self._deduplicate_urls(merged)

    def _resolve_title_description_price(self, item_payload: Dict[str, Any]) -> Tuple[str, str, str, Optional[str]]:
        draft = item_payload.get("draft") if isinstance(item_payload, dict) else {}
        item = item_payload.get("item") if isinstance(item_payload, dict) else {}

        title = self._normalize_text((draft or {}).get("title")) or self._normalize_text(item_payload.get("title")) or self._normalize_text((item or {}).get("title"))
        description = self._normalize_text((draft or {}).get("description")) or self._normalize_text(item_payload.get("description")) or self._normalize_text((item or {}).get("description"))

        draft_price = self._to_float((draft or {}).get("price"))
        item_price = self._to_float((item or {}).get("price")) or self._to_float(item_payload.get("source_price"))
        computed_price = None
        if draft_price is not None:
            computed_price = draft_price
        elif item_price is not None:
            computed_price = (item_price * self.price_factor) + self.price_offset
            if computed_price < 0:
                computed_price = 0.0

        price = self._format_price(computed_price) if computed_price is not None else self._normalize_text(item_payload.get("price"))

        origin_price: Optional[str] = None
        if self.fill_origin_price and item_price is not None and computed_price is not None:
            origin_price = self._format_price(max(item_price, computed_price))
        elif self.fill_origin_price and item_price is not None:
            origin_price = self._format_price(item_price)

        return title, description, price, origin_price

    async def _download_images(self, image_urls: List[str], max_count: int = 9) -> List[str]:
        self._temp_dir = tempfile.TemporaryDirectory(prefix="goofish_replicate_")
        save_dir = Path(self._temp_dir.name)
        cleaned_urls = [str(url or "").strip() for url in (image_urls or []) if str(url or "").strip()]
        cleaned_urls = cleaned_urls[: max(1, min(max_count, 20))]
        if not cleaned_urls:
            raise GoofishReplicateError("replicate workflow failed")

        downloaded: List[str] = []
        failed_details: List[str] = []
        request_headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
            "Referer": "https://www.goofish.com/",
            "Origin": "https://www.goofish.com",
        }
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            for idx, image_url in enumerate(cleaned_urls, start=1):
                candidates = self._build_image_url_candidates(image_url)
                if not candidates:
                    failed_details.append(f"闁哄啰濮甸弲銉╁炊閸撗冮梺鍓у亾鐢? {image_url}")
                    continue

                downloaded_this_one = False
                last_error = ""
                for candidate in candidates:
                    for attempt in range(2):
                        try:
                            async with session.get(candidate, headers=request_headers, allow_redirects=True) as response:
                                if response.status != 200:
                                    last_error = f"HTTP {response.status}: {candidate}"
                                    if response.status in (403, 420, 429) and attempt == 0:
                                        await asyncio.sleep(0.6)
                                        continue
                                    break

                                content = await response.read()
                                if not content:
                                    last_error = f"闁搞儱澧芥晶鏍ㄧ▔鐎ｇグ濞戞捁娅ｉ埞? {candidate}"
                                    break

                                guessed_ext = ""
                                content_type = (response.headers.get("Content-Type") or "").split(";")[0].strip()
                                if content_type:
                                    guessed_ext = mimetypes.guess_extension(content_type) or ""
                                if not guessed_ext:
                                    parsed = urlparse(candidate)
                                    ext_from_path = Path(parsed.path).suffix
                                    guessed_ext = ext_from_path if ext_from_path else ".jpg"

                                file_path = save_dir / f"replicate_{idx:02d}{guessed_ext}"
                                file_path.write_bytes(content)
                                downloaded.append(str(file_path))
                                downloaded_this_one = True
                                break
                        except Exception as e:
                            last_error = f"{candidate} -> {e}"
                            if attempt == 0:
                                await asyncio.sleep(0.4)
                                continue
                            break
                    if downloaded_this_one:
                        break

                if not downloaded_this_one:
                    error_text = last_error or f"闁搞儱澧芥晶鏍ㄧ▔鐎ｇグ濠㈡儼绮剧憴? {image_url}"
                    failed_details.append(error_text)
                    logger.warning(f"[{self.cookie_id}] image download failed, skipped: {error_text}")

        if not downloaded:
            err_msg = failed_details[0] if failed_details else "image download failed, please retry later"
            raise GoofishReplicateError(f"image download failed, please retry later: {err_msg}")
        return downloaded

    async def _upload_images(self, image_paths: List[str]) -> bool:
        await self._sync_active_page()
        if not self.page or self.page.is_closed():
            raise GoofishReplicateError("replicate workflow failed")
        if not image_paths:
            raise GoofishReplicateError("replicate workflow failed")

        frames = []
        try:
            frames = [self.page.main_frame, *self.page.frames]
        except Exception:
            frames = [self.page.main_frame]

        async def _try_upload() -> bool:
            for frame in frames:
                try:
                    inputs = await frame.query_selector_all("input[type='file']")
                except Exception:
                    inputs = []
                for input_el in inputs:
                    try:
                        await input_el.set_input_files(image_paths)
                        return True
                    except Exception:
                        continue
            return False

        if await _try_upload():
            return True

        # 闂佸妼閸ㄥ孩銇勯悽鍛婃〃闂傚洠鍋撻悷鏇氱閸樻盯鎮欓崗澶嗗亾濠婂嫬娼戦柛鏃傚Т濞存﹢鎮?濞戞挸锕ｇ槐鍫曞炊閸撗冮柍銉︾箖婢х姵瀵煎鐦弶?input
        await self._click_text_target("??")
        await self._click_text_target("婵烇綀婵偤宕堕崜褍")
        await self._click_text_target("??")
        await self.page.wait_for_timeout(800)
        await self._sync_active_page()
        if await _try_upload():
            return True

        raise GoofishReplicateError("replicate workflow failed")

    async def _take_screenshot(self) -> str:
        if not self.page:
            return ""
        if not self._temp_dir:
            self._temp_dir = tempfile.TemporaryDirectory(prefix="goofish_replicate_")
        shot_path = Path(self._temp_dir.name) / "publish_dry_run.png"
        try:
            await self.page.screenshot(path=str(shot_path), full_page=True)
            return str(shot_path)
        except Exception:
            return ""

    async def _validate_publish_blockers(self, *, category_ok: bool, location_filled: bool) -> List[str]:
        blockers: List[str] = []
        if not category_ok:
            blockers.append("publish precheck blocker")

        price_field = await self._inspect_field(list(self.selector_config.get("sale_price_keywords") or []))
        if price_field.get("found") and not str(price_field.get("value") or "").strip():
            blockers.append("publish precheck blocker")

        stock_field = await self._inspect_field(list(self.selector_config.get("stock_keywords") or []))
        if self.stock_default > 0 and stock_field.get("found") and not str(stock_field.get("value") or "").strip():
            blockers.append("publish precheck blocker")

        location_field = await self._inspect_field(list(self.selector_config.get("location_keywords") or []))
        if location_field.get("found") and location_field.get("required") and not location_filled:
            blockers.append("publish precheck blocker")
        return blockers

    async def _click_publish_and_verify(self) -> bool:
        if not self.page:
            return False

        clicked = False
        for text in list(self.selector_config.get("publish_button_texts") or []):
            if await self._click_text_target(str(text or "")):
                clicked = True
                break
        if not clicked:
            return False

        await self.page.wait_for_timeout(2500)

        page_content = ""
        try:
            page_content = await self.page.content()
        except Exception:
            page_content = ""

        success_texts = list(self.selector_config.get("publish_success_texts") or [])
        if any(str(keyword or "") and str(keyword) in page_content for keyword in success_texts):
            return True
        return not await self._is_on_publish_page()

    async def replicate(
        self,
        item_payload: Dict[str, Any],
        progress_callback: Optional[Callable[[str], Any]] = None,
    ) -> Dict[str, Any]:
        """
        濠㈣泛绉撮崺銏ゅ矗閹存繄婵炵繝鑳堕埢濂告晬閸喐鏆滈柟?dry_run闁?
        - dry_run=true: 濞戞挸绉堕崑锝夊礄鐠囨彃绲洪悽鍠涚槐婵嬪箣濞存﹢鐛幆鎵闁搞儳鍋涚欢鐔哥閸濆嫪绱ｉ柛娆愬灥缁?
        - dry_run=false: 闁圭瑳鍡涘矗閹存繄闁告挸绉瑰Ο鍡涘棘閻楀孩瀹€瀣闂佷亢缁诲啴宕ユ惔锝呬化闁告垼瑜板倻鏁崘銊ㄥ珯闁哄稄绻濋悰娆戠磼閹惧浜?
        """
        warnings: List[str] = []
        try:
            await self._emit_progress(progress_callback, "running: replicate workflow")
            dry_run = bool(item_payload.get("dry_run", True))

            await self._emit_progress(progress_callback, "running: replicate workflow")
            await self._init_browser()
            if not self.page:
                raise GoofishReplicateError("replicate workflow failed")

            await self._emit_progress(progress_callback, "running: replicate workflow")
            await self._ensure_publish_page()

            await self._emit_progress(progress_callback, "running: replicate workflow")
            image_urls = self._resolve_image_urls(item_payload)
            local_image_paths = await self._download_images(image_urls)
            await self._upload_images(local_image_paths)
            await self.page.wait_for_timeout(1200)

            title, description, price, origin_price = self._resolve_title_description_price(item_payload)

            await self._emit_progress(progress_callback, "running: replicate workflow")
            title_ok = False
            if title:
                title_ok = await self._fill_field("title", title, multiline=False)
            if not title_ok:
                warnings.append("auto fill partially failed, please verify manually")

            await self._emit_progress(progress_callback, "running: replicate workflow")
            desc_ok = False
            if description:
                desc_ok = await self._fill_field("description", description, multiline=True)
            if not desc_ok:
                warnings.append("auto fill partially failed, please verify manually")

            await self._emit_progress(progress_callback, "running: replicate workflow")
            category_target = str(self.selector_config.get("category_target_text") or "????").strip()
            category_ok = await self._set_category_target(category_target)
            source_category_id = str(
                item_payload.get("category_id")
                or (item_payload.get("item") or {}).get("category_id")
                or ""
            ).strip()
            if not category_ok and source_category_id:
                await self._emit_progress(progress_callback, "running: replicate workflow")
                category_ok = await self._set_category_by_id(source_category_id)
            if not category_ok:
                raise GoofishReplicateError("replicate workflow failed")

            await self._emit_progress(progress_callback, "running: replicate workflow")
            price_ok = False
            if price:
                price_ok = await self._fill_field("sale_price", price, multiline=False)
            if not price_ok:
                warnings.append("auto fill partially failed, please verify manually")

            if self.fill_origin_price and origin_price:
                origin_ok = await self._fill_field("origin_price", origin_price, multiline=False)
                if not origin_ok:
                    warnings.append("auto fill partially failed, please verify manually")

            await self._emit_progress(progress_callback, "running: replicate workflow")
            if self.stock_default > 0:
                stock_filled = await self._fill_field(
                    "stock",
                    str(self.stock_default),
                    multiline=False
                )
                if not stock_filled:
                    warnings.append("auto fill partially failed, please verify manually")

            location_filled = True
            if self.location_mode not in {"off", "none", "disabled"}:
                await self._emit_progress(progress_callback, "running: replicate workflow")
                location_candidate = self._build_location_candidate(item_payload)
                if location_candidate:
                    location_filled = await self._fill_field(
                        "location",
                        location_candidate,
                        multiline=False
                    )
                else:
                    location_filled = False
                if not location_filled:
                    warnings.append("auto fill partially failed, please verify manually")

            target_url = self.page.url or self.PUBLISH_URL
            if dry_run:
                screenshot_path = await self._take_screenshot()
                extra = f"闁挎稒绋掗崺鍛村炊? {screenshot_path}" if screenshot_path else ""
                warn = f"闁挎稒绋掕ぐ浣虹矆? {' / '.join(warnings)}" if warnings else ""
                await self._emit_progress(progress_callback, "running: replicate workflow")
                return {
                    "success": True,
                    "status": "ready_manual_publish",
                    "message": f"dry_run mode: publish button not clicked, page kept for manual publish{extra}{warn}",
                    "target_url": target_url,
                }

            await self._emit_progress(progress_callback, "running: replicate workflow")
            blockers = await self._validate_publish_blockers(
                category_ok=category_ok,
                location_filled=location_filled,
            )
            if blockers:
                raise GoofishReplicateError("replicate workflow failed")

            await self._emit_progress(progress_callback, "running: replicate workflow")
            if not await self._click_publish_and_verify():
                raise GoofishReplicateError("replicate workflow failed")

            return {
                "success": True,
                "status": "ready_manual_publish",
                "message": "publish flow passed verification",
                "target_url": self.page.url or target_url,
            }
        except GoofishReplicateError:
            raise
        except Exception as e:
            logger.error(f"[{self.cookie_id}] replicate publish runtime error: {e}")
            raise GoofishReplicateError(f"濠㈣泛绉撮崺銏ゅ矗閹存繄闁圭瑳鍡楅崒姘卞煑: {e}") from e


