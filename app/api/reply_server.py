from fastapi import FastAPI, HTTPException, Depends, status, UploadFile, File, Form, Request, Query, Body
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, StreamingResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import List, Tuple, Optional, Dict, Any, Literal
from urllib.parse import unquote, urlparse, parse_qs, urlencode, urlunparse
import hashlib
import secrets
import time
import json
import os
import re
import requests
from datetime import timedelta, datetime
import uvicorn
import pandas as pd
import io
import asyncio
import queue
from collections import defaultdict

import cookie_manager
from db_manager import db_manager
from file_log_collector import setup_file_logging, get_file_log_collector
from ai_reply_engine import ai_reply_engine
from utils.qr_login import qr_login_manager
from utils.xianyu_utils import trans_cookies, generate_sign
from utils.image_utils import image_manager
from utils.time_utils import (
    get_local_now,
    local_date_to_utc_end_exclusive,
    local_date_to_utc_start,
    utc_timestamp_to_local_date_string,
    utc_timestamp_to_local_datetime,
)
from order_event_hub import order_event_hub, publish_order_update_event
from app.core.runtime_paths import get_runtime_root, resolve_project_path

from loguru import logger

# 刮刮乐远程控制路由
try:
    from api_captcha_remote import router as captcha_router
    CAPTCHA_ROUTER_AVAILABLE = True
except ImportError:
    logger.warning("⚠️ api_captcha_remote 未找到，刮刮乐远程控制功能不可用")
    CAPTCHA_ROUTER_AVAILABLE = False

# 项目根目录与关键字文件路径
PROJECT_ROOT = get_runtime_root()
KEYWORDS_FILE = resolve_project_path("回复关键字.txt", must_exist=True) or (PROJECT_ROOT / "回复关键字.txt")

# 简单的用户认证配置
ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "admin123"  # 系统初始化时的默认密码
SESSION_TOKENS = {}  # 存储会话token: {token: {'user_id': int, 'username': str, 'timestamp': float}}
TOKEN_EXPIRE_TIME = 24 * 60 * 60  # token过期时间：24小时

# HTTP Bearer认证
security = HTTPBearer(auto_error=False)

# 临时免登录开关：默认开启（可通过环境变量 AUTO_ADMIN_LOGIN=false 关闭）
AUTO_ADMIN_LOGIN_DEFAULT = os.getenv('AUTO_ADMIN_LOGIN', 'true')


def is_auto_admin_login_enabled() -> bool:
    value = os.getenv('AUTO_ADMIN_LOGIN', AUTO_ADMIN_LOGIN_DEFAULT)
    return str(value).strip().lower() in {'1', 'true', 'yes', 'on'}


def get_auto_admin_user_info() -> Dict[str, Any]:
    try:
        user = db_manager.get_user_by_username(ADMIN_USERNAME)
        if user:
            return {
                'user_id': user.get('id', 1),
                'username': user.get('username', ADMIN_USERNAME),
                'is_admin': True,
                'timestamp': time.time(),
                'auto_login': True
            }
    except Exception as exc:
        logger.warning(f'获取自动登录管理员信息失败，使用兜底身份: {exc}')

    return {
        'user_id': 1,
        'username': ADMIN_USERNAME,
        'is_admin': True,
        'timestamp': time.time(),
        'auto_login': True
    }

# 扫码登录检查锁 - 防止并发处理同一个session
qr_check_locks = defaultdict(lambda: asyncio.Lock())
qr_check_processed = {}  # 记录已处理的session: {session_id: {'processed': bool, 'timestamp': float}}

# ========================= 防暴力破解配置 =========================
# IP 登录失败记录: {ip: {'attempts': int, 'first_attempt': float, 'last_attempt': float, 'blocked_until': float}}
login_ip_tracker = {}
# 用户名登录失败记录: {username: {'attempts': int, 'first_attempt': float, 'last_attempt': float, 'locked_until': float}}
login_user_tracker = {}
# 永久黑名单IP列表
ip_blacklist = set()

# 验证码存储: {captcha_id: {'code': str, 'created_at': float, 'ip': str}}
captcha_storage = {}
CAPTCHA_EXPIRE_SECONDS = 300  # 验证码5分钟过期
CAPTCHA_REQUIRE_AFTER_FAILURES = 2  # 失败2次后要求验证码

# 防暴力破解参数
BRUTE_FORCE_CONFIG = {
    'ip_max_attempts': 5,           # 单IP最大尝试次数
    'ip_window_seconds': 300,       # IP计数窗口时间（5分钟）
    'ip_block_seconds': 1800,       # IP封禁时间（30分钟）
    'user_max_attempts': 10,        # 单用户名最大尝试次数
    'user_window_seconds': 600,     # 用户名计数窗口时间（10分钟）
    'user_lock_seconds': 3600,      # 用户名锁定时间（1小时）
    'auto_blacklist_threshold': 20, # 自动加入永久黑名单的失败次数阈值
    'response_delay_base': 1,       # 基础响应延迟（秒）
    'response_delay_multiplier': 0.5,  # 每次失败增加的延迟（秒）
    'max_response_delay': 10,       # 最大响应延迟（秒）
    'captcha_require_failures': 2,  # 失败多少次后需要验证码
}

SENSITIVE_FIELD_PATTERNS = [
    re.compile(r'((?:api[_-]?key|secret|token|cookie|password|proxy_pass)\s*[=:]\s*)([^\s,;]+)', re.IGNORECASE),
    re.compile(r'([?&](?:api[_-]?key|secret|token|cookie|password|proxy_pass)=)([^&\s]+)', re.IGNORECASE),
]

ORDER_STATUS_ALIASES = {
    'success': 'completed',
    'finished': 'completed',
    'pending_delivery': 'pending_ship',
    'delivered': 'shipped',
    'closed': 'cancelled',
    'refunded': 'cancelled',
    'canceled': 'cancelled',
    '处理中': 'processing',
    '待付款': 'pending_payment',
    '待发货': 'pending_ship',
    '部分发货': 'partial_success',
    '部分待收尾': 'partial_pending_finalize',
    '已发货': 'shipped',
    '已完成': 'completed',
    '退款中': 'refunding',
    '退款撤销': 'refund_cancelled',
    '已关闭': 'cancelled',
}

SALES_ELIGIBLE_ORDER_STATUSES = {
    'pending_ship',
    'partial_success',
    'partial_pending_finalize',
    'shipped',
    'completed',
}


def mask_sensitive_text(text: Any) -> str:
    raw_text = str(text or '')
    masked_text = raw_text

    def _mask_match(match):
        prefix = match.group(1)
        secret = match.group(2)
        if len(secret) <= 8:
            masked = '***'
        else:
            masked = f"{secret[:3]}***{secret[-2:]}"
        return f"{prefix}{masked}"

    for pattern in SENSITIVE_FIELD_PATTERNS:
        masked_text = pattern.sub(_mask_match, masked_text)

    return masked_text


def mask_cookie_value(cookie_value: str) -> str:
    cookie_value = str(cookie_value or '')
    if not cookie_value:
        return ''
    if len(cookie_value) <= 16:
        return '***'
    return f"{cookie_value[:8]}...{cookie_value[-8:]}"


def mask_secret_value(secret_value: str) -> str:
    secret_value = str(secret_value or '')
    if not secret_value:
        return ''
    if len(secret_value) <= 8:
        return '***'
    return f"{secret_value[:2]}***{secret_value[-2:]}"


def safe_client_error(message: str = '操作失败，请稍后重试') -> str:
    return message


def normalize_order_status_value(status: Any) -> str:
    normalized = str(status or '').strip().lower()
    if not normalized:
        return 'unknown'
    return ORDER_STATUS_ALIASES.get(normalized, normalized)


def is_sales_eligible_order_status(status: Any) -> bool:
    return normalize_order_status_value(status) in SALES_ELIGIBLE_ORDER_STATUSES


def parse_order_amount_value(raw_amount: Any) -> Optional[float]:
    if raw_amount is None:
        return None

    amount_text = str(raw_amount).strip()
    if not amount_text or amount_text.lower() in {'none', 'null', 'nan'}:
        return None

    normalized = re.sub(r'[^\d.-]', '', amount_text)
    if normalized in {'', '-', '.', '-.'}:
        return None

    try:
        return float(normalized)
    except (TypeError, ValueError):
        return None


PROXY_CAPTURE_DEFAULT_KEYWORDS: List[str] = []
PROXY_CAPTURE_MAX_KEYWORDS = 100
PROXY_CAPTURE_KEYWORD_MAX_LEN = 32

NOTIFICATION_EVENT_SETTINGS_KEY_PREFIX = "notification_event_settings:"
NOTIFICATION_EVENT_DEFAULTS: Dict[str, bool] = {
    "message_received": True,
    "order_created": True,
    "proxy_info_captured": True,
    "delivery_result": True,
    "risk_alert": True,
}
NOTIFICATION_EVENT_LABELS: Dict[str, str] = {
    "message_received": "消息通知",
    "order_created": "下单通知",
    "proxy_info_captured": "代拍信息采集通知",
    "delivery_result": "发货结果通知",
    "risk_alert": "风控/Token通知",
}


def normalize_proxy_capture_keywords(raw_value: Any) -> List[str]:
    values: List[str] = []
    if raw_value is None:
        return values

    if isinstance(raw_value, (list, tuple, set)):
        values = [str(v or "").strip() for v in raw_value]
    else:
        text = str(raw_value or "").strip()
        if not text:
            return values
        parsed = None
        if text.startswith("[") and text.endswith("]"):
            try:
                parsed = json.loads(text)
            except Exception:
                parsed = None
        if isinstance(parsed, list):
            values = [str(v or "").strip() for v in parsed]
        else:
            values = [part.strip() for part in re.split(r"[\n\r,，;；|]+", text)]

    normalized: List[str] = []
    for keyword in values:
        if not keyword:
            continue
        clipped = keyword[:PROXY_CAPTURE_KEYWORD_MAX_LEN]
        if clipped not in normalized:
            normalized.append(clipped)
        if len(normalized) >= PROXY_CAPTURE_MAX_KEYWORDS:
            break
    return normalized


def build_notification_event_settings_key(cookie_id: str) -> str:
    return f"{NOTIFICATION_EVENT_SETTINGS_KEY_PREFIX}{str(cookie_id or '').strip()}"


def parse_bool_like(raw_value: Any, default: bool = False) -> bool:
    if isinstance(raw_value, bool):
        return raw_value
    if raw_value is None:
        return bool(default)
    text = str(raw_value).strip().lower()
    if not text:
        return bool(default)
    if text in {"1", "true", "yes", "on", "y", "enable", "enabled"}:
        return True
    if text in {"0", "false", "no", "off", "n", "disable", "disabled"}:
        return False
    return bool(default)


def normalize_notification_event_settings(raw_value: Any) -> Dict[str, bool]:
    normalized = dict(NOTIFICATION_EVENT_DEFAULTS)
    if raw_value is None:
        return normalized

    parsed: Any = raw_value
    if isinstance(raw_value, str):
        text = raw_value.strip()
        if not text:
            return normalized
        try:
            parsed = json.loads(text)
        except Exception:
            return normalized

    if not isinstance(parsed, dict):
        return normalized

    for key, default_value in NOTIFICATION_EVENT_DEFAULTS.items():
        if key in parsed:
            normalized[key] = parse_bool_like(parsed.get(key), default_value)
    return normalized


def format_sse_event(event_name: str, data: Dict[str, Any]) -> str:
    return f"event: {event_name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def cleanup_login_trackers():
    """清理过期的登录追踪记录"""
    current_time = time.time()
    
    # 清理IP追踪记录
    expired_ips = []
    for ip, data in login_ip_tracker.items():
        # 如果封禁已过期且超出窗口时间，则清理
        if data.get('blocked_until', 0) < current_time:
            if current_time - data.get('last_attempt', 0) > BRUTE_FORCE_CONFIG['ip_window_seconds'] * 2:
                expired_ips.append(ip)
    for ip in expired_ips:
        del login_ip_tracker[ip]
    
    # 清理用户名追踪记录
    expired_users = []
    for username, data in login_user_tracker.items():
        if data.get('locked_until', 0) < current_time:
            if current_time - data.get('last_attempt', 0) > BRUTE_FORCE_CONFIG['user_window_seconds'] * 2:
                expired_users.append(username)
    for username in expired_users:
        del login_user_tracker[username]


def check_ip_blocked(client_ip: str) -> tuple[bool, str, int]:
    """
    检查IP是否被封禁
    返回: (是否封禁, 原因, 剩余封禁秒数)
    """
    # 检查永久黑名单
    if client_ip in ip_blacklist:
        return True, "IP已被永久封禁", -1
    
    current_time = time.time()
    
    if client_ip in login_ip_tracker:
        data = login_ip_tracker[client_ip]
        
        # 检查是否在封禁期内
        if data.get('blocked_until', 0) > current_time:
            remaining = int(data['blocked_until'] - current_time)
            return True, f"IP登录失败次数过多，请{remaining}秒后再试", remaining
        
        # 检查窗口内的失败次数
        if current_time - data.get('first_attempt', 0) <= BRUTE_FORCE_CONFIG['ip_window_seconds']:
            if data.get('attempts', 0) >= BRUTE_FORCE_CONFIG['ip_max_attempts']:
                # 触发封禁
                block_duration = BRUTE_FORCE_CONFIG['ip_block_seconds']
                data['blocked_until'] = current_time + block_duration
                logger.warning(f"🚫 IP {client_ip} 登录失败{data['attempts']}次，封禁{block_duration}秒")
                return True, f"登录失败次数过多，请{block_duration}秒后再试", block_duration
    
    return False, "", 0


def check_user_locked(username: str) -> tuple[bool, str, int]:
    """
    检查用户名是否被锁定
    返回: (是否锁定, 原因, 剩余锁定秒数)
    """
    current_time = time.time()
    
    if username in login_user_tracker:
        data = login_user_tracker[username]
        
        # 检查是否在锁定期内
        if data.get('locked_until', 0) > current_time:
            remaining = int(data['locked_until'] - current_time)
            return True, f"账户已被临时锁定，请{remaining}秒后再试", remaining
        
        # 检查窗口内的失败次数
        if current_time - data.get('first_attempt', 0) <= BRUTE_FORCE_CONFIG['user_window_seconds']:
            if data.get('attempts', 0) >= BRUTE_FORCE_CONFIG['user_max_attempts']:
                # 触发锁定
                lock_duration = BRUTE_FORCE_CONFIG['user_lock_seconds']
                data['locked_until'] = current_time + lock_duration
                logger.warning(f"🔒 用户 {username} 登录失败{data['attempts']}次，锁定{lock_duration}秒")
                return True, f"账户登录失败次数过多，已被临时锁定，请{lock_duration}秒后再试", lock_duration
    
    return False, "", 0


def record_login_failure(client_ip: str, username: str):
    """记录登录失败"""
    current_time = time.time()
    
    # 更新IP记录
    if client_ip not in login_ip_tracker:
        login_ip_tracker[client_ip] = {
            'attempts': 0,
            'first_attempt': current_time,
            'last_attempt': current_time,
            'blocked_until': 0
        }
    
    ip_data = login_ip_tracker[client_ip]
    
    # 如果超出窗口时间，重置计数
    if current_time - ip_data['first_attempt'] > BRUTE_FORCE_CONFIG['ip_window_seconds']:
        ip_data['attempts'] = 0
        ip_data['first_attempt'] = current_time
    
    ip_data['attempts'] += 1
    ip_data['last_attempt'] = current_time
    
    # 检查是否需要加入永久黑名单
    if ip_data['attempts'] >= BRUTE_FORCE_CONFIG['auto_blacklist_threshold']:
        ip_blacklist.add(client_ip)
        logger.error(f"⛔ IP {client_ip} 登录失败{ip_data['attempts']}次，已加入永久黑名单！")
    
    # 更新用户名记录
    if username:
        if username not in login_user_tracker:
            login_user_tracker[username] = {
                'attempts': 0,
                'first_attempt': current_time,
                'last_attempt': current_time,
                'locked_until': 0
            }
        
        user_data = login_user_tracker[username]
        
        # 如果超出窗口时间，重置计数
        if current_time - user_data['first_attempt'] > BRUTE_FORCE_CONFIG['user_window_seconds']:
            user_data['attempts'] = 0
            user_data['first_attempt'] = current_time
        
        user_data['attempts'] += 1
        user_data['last_attempt'] = current_time


def record_login_success(client_ip: str, username: str):
    """记录登录成功，重置计数"""
    if client_ip in login_ip_tracker:
        login_ip_tracker[client_ip]['attempts'] = 0
    if username and username in login_user_tracker:
        login_user_tracker[username]['attempts'] = 0


def get_response_delay(client_ip: str) -> float:
    """计算响应延迟时间（失败次数越多，延迟越长）"""
    if client_ip not in login_ip_tracker:
        return 0
    
    attempts = login_ip_tracker[client_ip].get('attempts', 0)
    if attempts <= 1:
        return 0
    
    delay = BRUTE_FORCE_CONFIG['response_delay_base'] + \
            (attempts - 1) * BRUTE_FORCE_CONFIG['response_delay_multiplier']
    return min(delay, BRUTE_FORCE_CONFIG['max_response_delay'])


def is_captcha_required(client_ip: str) -> bool:
    """检查是否需要验证码"""
    if client_ip not in login_ip_tracker:
        return False
    attempts = login_ip_tracker[client_ip].get('attempts', 0)
    return attempts >= BRUTE_FORCE_CONFIG.get('captcha_require_failures', 2)


def generate_captcha_image(code: str) -> bytes:
    """生成验证码图片"""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    import random
    
    # 图片尺寸
    width, height = 150, 50
    
    # 创建图片
    image = Image.new('RGB', (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(image)
    
    # 添加干扰线
    for _ in range(5):
        x1 = random.randint(0, width)
        y1 = random.randint(0, height)
        x2 = random.randint(0, width)
        y2 = random.randint(0, height)
        draw.line([(x1, y1), (x2, y2)], fill=(random.randint(100, 200), random.randint(100, 200), random.randint(100, 200)), width=1)
    
    # 添加干扰点
    for _ in range(50):
        x = random.randint(0, width)
        y = random.randint(0, height)
        draw.point((x, y), fill=(random.randint(0, 150), random.randint(0, 150), random.randint(0, 150)))
    
    # 尝试加载字体，如果失败则使用默认字体
    font = None
    font_paths = [
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/ARIALBD.TTF", 
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    
    for font_path in font_paths:
        try:
            font = ImageFont.truetype(font_path, 32)
            break
        except:
            continue
    
    if font is None:
        # 使用默认字体
        font = ImageFont.load_default()
    
    # 绘制验证码字符
    colors = [
        (0, 0, 139),      # 深蓝
        (139, 0, 0),      # 深红
        (0, 100, 0),      # 深绿
        (139, 69, 19),    # 棕色
        (75, 0, 130),     # 靛蓝
    ]
    
    x_offset = 15
    for i, char in enumerate(code):
        # 随机颜色
        color = random.choice(colors)
        # 随机角度（-15到15度）
        angle = random.randint(-15, 15)
        
        # 创建单个字符的图片用于旋转
        char_image = Image.new('RGBA', (35, 45), (255, 255, 255, 0))
        char_draw = ImageDraw.Draw(char_image)
        char_draw.text((5, 5), char, font=font, fill=color)
        
        # 旋转
        char_image = char_image.rotate(angle, expand=False, fillcolor=(255, 255, 255, 0))
        
        # 粘贴到主图
        y_offset = random.randint(2, 10)
        image.paste(char_image, (x_offset, y_offset), char_image)
        x_offset += 28
    
    # 添加轻微模糊
    image = image.filter(ImageFilter.SMOOTH)
    
    # 转换为bytes
    buffer = io.BytesIO()
    image.save(buffer, format='PNG')
    buffer.seek(0)
    return buffer.getvalue()


def generate_captcha_code(length: int = 4) -> str:
    """生成验证码字符串（排除容易混淆的字符）"""
    # 排除 0, O, 1, I, l 等容易混淆的字符
    chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    return ''.join(secrets.choice(chars) for _ in range(length))


def cleanup_expired_captchas():
    """清理过期的验证码"""
    current_time = time.time()
    expired = [cid for cid, data in captcha_storage.items() 
               if current_time - data['created_at'] > CAPTCHA_EXPIRE_SECONDS]
    for cid in expired:
        del captcha_storage[cid]


def verify_login_captcha(captcha_id: str, captcha_code: str, client_ip: str) -> tuple[bool, str]:
    """
    验证登录验证码
    返回: (是否验证成功, 错误消息)
    """
    if not captcha_id or not captcha_code:
        return False, "请输入验证码"
    
    if captcha_id not in captcha_storage:
        return False, "验证码已过期，请刷新"
    
    captcha_data = captcha_storage[captcha_id]
    
    # 检查是否过期
    if time.time() - captcha_data['created_at'] > CAPTCHA_EXPIRE_SECONDS:
        del captcha_storage[captcha_id]
        return False, "验证码已过期，请刷新"
    
    # 检查IP是否匹配（防止验证码被其他IP使用）
    if captcha_data.get('ip') and captcha_data['ip'] != client_ip:
        return False, "验证码无效，请刷新"
    
    # 验证码比较（忽略大小写）
    if captcha_code.upper() != captcha_data['code'].upper():
        return False, "验证码错误"
    
    # 验证成功后删除验证码（一次性使用）
    del captcha_storage[captcha_id]
    return True, ""


def get_ip_failure_count(client_ip: str) -> int:
    """获取IP的登录失败次数"""
    if client_ip not in login_ip_tracker:
        return 0
    return login_ip_tracker[client_ip].get('attempts', 0)


# 账号密码登录会话管理
password_login_sessions = {}  # {session_id: {'account_id': str, 'account': str, 'show_browser': bool, 'status': str, 'verification_url': str, 'qr_code_url': str, 'slider_instance': object, 'task': asyncio.Task, 'timestamp': float}}
password_login_locks = defaultdict(lambda: asyncio.Lock())

# 闲鱼复刻发布会话管理
goofish_replicate_sessions: Dict[str, Dict[str, Any]] = {}
goofish_replicate_active_users: Dict[int, str] = {}
goofish_replicate_lock = asyncio.Lock()

# 不再需要单独的密码初始化，由数据库初始化时处理


def cleanup_qr_check_records():
    """清理过期的扫码检查记录"""
    current_time = time.time()
    expired_sessions = []

    for session_id, record in qr_check_processed.items():
        # 清理超过1小时的记录
        if current_time - record['timestamp'] > 3600:
            expired_sessions.append(session_id)

    for session_id in expired_sessions:
        if session_id in qr_check_processed:
            del qr_check_processed[session_id]
        if session_id in qr_check_locks:
            del qr_check_locks[session_id]


def load_keywords() -> List[Tuple[str, str]]:
    """读取关键字→回复映射表

    文件格式支持：
        关键字<空格/制表符/冒号>回复内容
    忽略空行和以 # 开头的注释行
    """
    mapping: List[Tuple[str, str]] = []
    if not KEYWORDS_FILE.exists():
        return mapping

    with KEYWORDS_FILE.open('r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            # 尝试用\t、空格、冒号分隔
            if '\t' in line:
                key, reply = line.split('\t', 1)
            elif ' ' in line:
                key, reply = line.split(' ', 1)
            elif ':' in line:
                key, reply = line.split(':', 1)
            else:
                # 无法解析的行，跳过
                continue
            mapping.append((key.strip(), reply.strip()))
    return mapping


KEYWORDS_MAPPING = load_keywords()


# 认证相关模型
class LoginRequest(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None
    email: Optional[str] = None
    verification_code: Optional[str] = None
    captcha_id: Optional[str] = None      # 验证码ID
    captcha_code: Optional[str] = None    # 用户输入的验证码


class LoginResponse(BaseModel):
    success: bool
    token: Optional[str] = None
    message: str
    user_id: Optional[int] = None
    username: Optional[str] = None
    is_admin: Optional[bool] = None
    captcha_required: Optional[bool] = None  # 是否需要验证码


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str
    verification_code: str


class RegisterResponse(BaseModel):
    success: bool
    message: str


class SendCodeRequest(BaseModel):
    email: str
    session_id: Optional[str] = None
    type: Optional[str] = 'register'  # 'register' 或 'login'


class SendCodeResponse(BaseModel):
    success: bool
    message: str


class CaptchaRequest(BaseModel):
    session_id: str


class CaptchaResponse(BaseModel):
    success: bool
    captcha_image: str
    session_id: str
    message: str


class VerifyCaptchaRequest(BaseModel):
    session_id: str
    captcha_code: str


class VerifyCaptchaResponse(BaseModel):
    success: bool
    message: str


def generate_token() -> str:
    """生成随机token"""
    return secrets.token_urlsafe(32)


def verify_token(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> Optional[Dict[str, Any]]:
    """验证token并返回用户信息"""
    auto_login = is_auto_admin_login_enabled()
    if not credentials:
        return get_auto_admin_user_info() if auto_login else None

    token = credentials.credentials
    if token not in SESSION_TOKENS:
        return get_auto_admin_user_info() if auto_login else None

    token_data = SESSION_TOKENS[token]

    # 检查token是否过期
    if time.time() - token_data['timestamp'] > TOKEN_EXPIRE_TIME:
        del SESSION_TOKENS[token]
        return get_auto_admin_user_info() if auto_login else None

    return token_data


def verify_admin_token(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> Dict[str, Any]:
    """验证管理员token"""
    user_info = verify_token(credentials)
    if not user_info:
        raise HTTPException(status_code=401, detail="未授权访问")

    # 检查是否是管理员（优先使用is_admin字段，兼容旧的admin用户名判断）
    is_admin = user_info.get('is_admin', False) or user_info['username'] == ADMIN_USERNAME
    if not is_admin:
        raise HTTPException(status_code=403, detail="需要管理员权限")

    return user_info


def require_auth(user_info: Optional[Dict[str, Any]] = Depends(verify_token)):
    """需要认证的依赖，返回用户信息"""
    if not user_info:
        raise HTTPException(status_code=401, detail="未授权访问")
    return user_info


def get_current_user(user_info: Dict[str, Any] = Depends(require_auth)) -> Dict[str, Any]:
    """获取当前登录用户信息"""
    return user_info


def get_current_user_optional(user_info: Optional[Dict[str, Any]] = Depends(verify_token)) -> Optional[Dict[str, Any]]:
    """获取当前用户信息（可选，不强制要求登录）"""
    return user_info


def get_user_log_prefix(user_info: Dict[str, Any] = None) -> str:
    """获取用户日志前缀"""
    if user_info:
        return f"【{user_info['username']}#{user_info['user_id']}】"
    return "【系统】"


def require_admin(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """要求管理员权限"""
    # 优先使用is_admin字段，兼容旧的admin用户名判断
    is_admin = current_user.get('is_admin', False) or current_user['username'] == 'admin'
    if not is_admin:
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return current_user


def log_with_user(level: str, message: str, user_info: Dict[str, Any] = None):
    """带用户信息的日志记录"""
    prefix = get_user_log_prefix(user_info)
    full_message = f"{prefix} {message}"

    if level.lower() == 'info':
        logger.info(full_message)
    elif level.lower() == 'error':
        logger.error(full_message)
    elif level.lower() == 'warning':
        logger.warning(full_message)
    elif level.lower() == 'debug':
        logger.debug(full_message)
    else:
        logger.info(full_message)


def match_reply(cookie_id: str, message: str) -> Optional[str]:
    """根据 cookie_id 及消息内容匹配回复
    只有启用的账号才会匹配关键字回复
    """
    mgr = cookie_manager.manager
    if mgr is None:
        return None

    # 检查账号是否启用
    if not mgr.get_cookie_status(cookie_id):
        return None  # 禁用的账号不参与自动回复

    # 优先账号级关键字
    if mgr.get_keywords(cookie_id):
        for k, r in mgr.get_keywords(cookie_id):
            if k in message:
                return r

    # 全局关键字
    for k, r in KEYWORDS_MAPPING:
        if k in message:
            return r
    return None


class RequestModel(BaseModel):
    cookie_id: str
    msg_time: str
    user_url: str
    send_user_id: str
    send_user_name: str
    item_id: str
    send_message: str
    chat_id: str


class ResponseData(BaseModel):
    send_msg: str


class ResponseModel(BaseModel):
    code: int
    data: ResponseData


app = FastAPI(
    title="Xianyu Management API",
    version="1.0.0",
    description="闲鱼管理系统API",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 注册刮刮乐远程控制路由
if CAPTCHA_ROUTER_AVAILABLE:
    app.include_router(captcha_router)
    logger.info("✅ 已注册刮刮乐远程控制路由: /api/captcha")
else:
    logger.warning("⚠️ 刮刮乐远程控制路由未注册")

# 初始化文件日志收集器
setup_file_logging()

# 添加一条测试日志
from loguru import logger
logger.info("Web服务器启动，文件日志收集器已初始化")


# 启动定时任务调度器
@app.on_event("startup")
async def start_scheduled_task_checker():
    """应用启动时开启定时任务检查协程"""
    asyncio.create_task(scheduled_task_checker())
    logger.info("定时任务调度器已启动")


# 添加请求日志中间件
@app.middleware("http")
async def log_requests(request, call_next):
    start_time = time.time()

    # 获取用户信息
    user_info = "未登录"
    try:
        # 从请求头中获取Authorization
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            if token in SESSION_TOKENS:
                token_data = SESSION_TOKENS[token]
                # 检查token是否过期
                if time.time() - token_data['timestamp'] <= TOKEN_EXPIRE_TIME:
                    user_info = f"【{token_data['username']}#{token_data['user_id']}】"
    except Exception:
        pass

    logger.info(f"🌐 {user_info} API请求: {request.method} {request.url.path}")

    response = await call_next(request)

    process_time = time.time() - start_time
    logger.info(f"✅ {user_info} API响应: {request.method} {request.url.path} - {response.status_code} ({process_time:.3f}s)")

    return response

# 提供前端静态文件
static_dir_path = resolve_project_path('static', must_exist=True) or (PROJECT_ROOT / 'static')
static_dir_path.mkdir(parents=True, exist_ok=True)
static_dir = str(static_dir_path)

app.mount('/static', StaticFiles(directory=static_dir), name='static')

# 确保图片上传目录存在
uploads_dir = os.path.join(static_dir, 'uploads', 'images')
if not os.path.exists(uploads_dir):
    os.makedirs(uploads_dir, exist_ok=True)
    logger.info(f"创建图片上传目录: {uploads_dir}")

# 健康检查端点
@app.get('/health')
async def health_check():
    """健康检查端点，用于Docker健康检查和负载均衡器"""
    try:
        # 检查Cookie管理器状态
        manager_status = "ok" if cookie_manager.manager is not None else "error"

        # 检查数据库连接
        from db_manager import db_manager
        try:
            db_manager.get_all_cookies()
            db_status = "ok"
        except Exception:
            db_status = "error"

        # 获取系统状态
        import psutil
        cpu_percent = psutil.cpu_percent(interval=1)
        memory_info = psutil.virtual_memory()

        status = {
            "status": "healthy" if manager_status == "ok" and db_status == "ok" else "unhealthy",
            "timestamp": time.time(),
            "services": {
                "cookie_manager": manager_status,
                "database": db_status
            },
            "system": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory_info.percent,
                "memory_available": memory_info.available
            }
        }

        if status["status"] == "unhealthy":
            raise HTTPException(status_code=503, detail=status)

        return status

    except Exception as e:
        return {
            "status": "unhealthy",
            "timestamp": time.time(),
            "error": str(e)
        }


# 重定向根路径到登录页面
@app.get('/', response_class=HTMLResponse)
async def root():
    if is_auto_admin_login_enabled():
        return RedirectResponse(url='/admin', status_code=307)

    login_path = os.path.join(static_dir, 'login.html')
    if os.path.exists(login_path):
        with open(login_path, 'r', encoding='utf-8') as f:
            return HTMLResponse(f.read())
    else:
        return HTMLResponse('<h3>Login page not found</h3>')


# ========================= 验证码API =========================

@app.get('/captcha/generate')
async def generate_captcha(request: Request):
    """生成验证码图片"""
    # 获取客户端IP
    client_ip = request.headers.get('X-Forwarded-For', '').split(',')[0].strip() or \
                request.headers.get('X-Real-IP', '') or \
                request.client.host if request.client else 'unknown'
    
    # 清理过期验证码
    cleanup_expired_captchas()
    
    # 生成验证码
    code = generate_captcha_code(4)
    captcha_id = secrets.token_urlsafe(16)
    
    # 存储验证码
    captcha_storage[captcha_id] = {
        'code': code,
        'created_at': time.time(),
        'ip': client_ip
    }
    
    # 生成图片
    image_bytes = generate_captcha_image(code)
    
    logger.debug(f"🔢 生成验证码: {captcha_id[:8]}... (IP: {client_ip})")
    
    # 返回图片和ID
    return StreamingResponse(
        io.BytesIO(image_bytes),
        media_type="image/png",
        headers={
            "X-Captcha-Id": captcha_id,
            "Cache-Control": "no-cache, no-store, must-revalidate"
        }
    )


@app.get('/captcha/check-required')
async def check_captcha_required(request: Request):
    """检查是否需要验证码"""
    client_ip = request.headers.get('X-Forwarded-For', '').split(',')[0].strip() or \
                request.headers.get('X-Real-IP', '') or \
                request.client.host if request.client else 'unknown'
    
    required = is_captcha_required(client_ip)
    failure_count = get_ip_failure_count(client_ip)
    
    return {
        'required': required,
        'failure_count': failure_count,
        'threshold': BRUTE_FORCE_CONFIG.get('captcha_require_failures', 2)
    }


# ========================= 验证码API结束 =========================


# 登录页面路由
@app.get('/login.html', response_class=HTMLResponse)
async def login_page():
    if is_auto_admin_login_enabled():
        return RedirectResponse(url='/admin', status_code=307)

    login_path = os.path.join(static_dir, 'login.html')
    if os.path.exists(login_path):
        with open(login_path, 'r', encoding='utf-8') as f:
            return HTMLResponse(f.read())
    else:
        return HTMLResponse('<h3>Login page not found</h3>')


@app.get('/login')
async def login_alias():
    # 兼容旧入口
    if is_auto_admin_login_enabled():
        return RedirectResponse(url='/admin', status_code=307)
    return RedirectResponse(url='/login.html', status_code=307)


# 注册页面路由
@app.get('/register.html', response_class=HTMLResponse)
async def register_page():
    # 检查注册是否开启
    from db_manager import db_manager
    registration_enabled = db_manager.get_system_setting('registration_enabled')
    if registration_enabled != 'true':
        return HTMLResponse('''
        <!DOCTYPE html>
        <html>
        <head>
            <title>注册已关闭</title>
            <meta charset="utf-8">
            <style>
                body { font-family: Arial, sans-serif; text-align: center; padding: 50px; }
                .message { color: #666; font-size: 18px; }
                .back-link { margin-top: 20px; }
                .back-link a { color: #007bff; text-decoration: none; }
            </style>
        </head>
        <body>
            <h2>🚫 注册功能已关闭</h2>
            <p class="message">系统管理员已关闭用户注册功能</p>
            <div class="back-link">
                <a href="/">← 返回首页</a>
            </div>
        </body>
        </html>
        ''', status_code=403)

    register_path = os.path.join(static_dir, 'register.html')
    if os.path.exists(register_path):
        with open(register_path, 'r', encoding='utf-8') as f:
            return HTMLResponse(f.read())
    else:
        return HTMLResponse('<h3>Register page not found</h3>')


# 管理页面（不需要服务器端认证，由前端JavaScript处理）
@app.get('/admin', response_class=HTMLResponse)
async def admin_page():
    index_path = os.path.join(static_dir, 'index.html')
    if not os.path.exists(index_path):
        return HTMLResponse('<h3>No front-end found</h3>')
    
    # 获取静态文件的修改时间作为版本号，解决浏览器缓存问题
    def get_file_version(file_path, default='1.0.0'):
        """获取文件的版本号（基于修改时间）"""
        if os.path.exists(file_path):
            try:
                mtime = os.path.getmtime(file_path)
                return str(int(mtime))
            except Exception as e:
                logger.warning(f"获取文件 {file_path} 修改时间失败: {e}")
        return default
    
    app_js_path = os.path.join(static_dir, 'js', 'app.js')
    app_css_path = os.path.join(static_dir, 'css', 'app.css')
    
    js_version = get_file_version(app_js_path, '2.2.0')
    css_version = get_file_version(app_css_path, '1.0.0')
    
    try:
        with open(index_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
            
            # 替换 app.js 的版本号参数
            js_pattern = r'/static/js/app\.js\?v=[^"\'\s>]+'
            js_new_url = f'/static/js/app.js?v={js_version}'
            if re.search(js_pattern, html_content):
                html_content = re.sub(js_pattern, js_new_url, html_content)
                logger.debug(f"已替换 app.js 版本号: {js_version}")
            
            # 为 app.css 添加或更新版本号参数
            css_pattern = r'/static/css/app\.css(\?v=[^"\'\s>]+)?'
            css_new_url = f'/static/css/app.css?v={css_version}'
            html_content = re.sub(css_pattern, css_new_url, html_content)
            
            return HTMLResponse(html_content)
    except Exception as e:
        logger.error(f"读取或处理 index.html 失败: {e}")
        return HTMLResponse('<h3>Error loading page</h3>')
















# 登录接口
@app.post('/login')
async def login(login_request: LoginRequest, request: Request):
    from db_manager import db_manager
    
    # 获取客户端IP（考虑代理）
    client_ip = request.headers.get('X-Forwarded-For', '').split(',')[0].strip() or \
                request.headers.get('X-Real-IP', '') or \
                request.client.host if request.client else 'unknown'
    
    # 定期清理过期记录
    cleanup_login_trackers()
    
    # 检查IP是否被封禁
    ip_blocked, ip_block_reason, ip_remaining = check_ip_blocked(client_ip)
    if ip_blocked:
        logger.warning(f"🚫 IP {client_ip} 尝试登录但已被封禁: {ip_block_reason}")
        return LoginResponse(
            success=False,
            message=ip_block_reason
        )
    
    # 获取登录标识（用户名或邮箱）
    login_identifier = login_request.username or login_request.email or ''
    
    # 检查用户名是否被锁定
    if login_identifier:
        user_locked, user_lock_reason, user_remaining = check_user_locked(login_identifier)
        if user_locked:
            logger.warning(f"🔒 用户 {login_identifier} 尝试登录但账户已锁定 (IP: {client_ip})")
            # 即使锁定也要记录IP的尝试
            record_login_failure(client_ip, login_identifier)
            return LoginResponse(
                success=False,
                message=user_lock_reason,
                captcha_required=True
            )
    
    # 检查是否需要验证码
    captcha_enabled_str = db_manager.get_system_setting('login_captcha_enabled')
    captcha_enabled = captcha_enabled_str == 'true' if captcha_enabled_str is not None else True

    if captcha_enabled:
        # 验证码已开启，需要验证
        captcha_valid, captcha_error = verify_login_captcha(
            login_request.captcha_id,
            login_request.captcha_code,
            client_ip
        )
        if not captcha_valid:
            logger.warning(f"🔢 IP {client_ip} 验证码验证失败: {captcha_error}")
            return LoginResponse(
                success=False,
                message=captcha_error,
                captcha_required=True
            )
        logger.info(f"🔢 IP {client_ip} 验证码验证成功")
    else:
        logger.info(f"🔢 IP {client_ip} 登录验证码已关闭，跳过验证")

    # 判断登录方式
    if login_request.username and login_request.password:
        # 用户名/密码登录
        logger.info(f"【{login_request.username}】尝试用户名登录 (IP: {client_ip})")

        # 统一使用用户表验证（包括admin用户）
        if db_manager.verify_user_password(login_request.username, login_request.password):
            user = db_manager.get_user_by_username(login_request.username)
            if user:
                # 登录成功，重置计数
                record_login_success(client_ip, login_request.username)

                # 获取is_admin状态
                user_is_admin = user.get('is_admin', False)

                # 生成token
                token = generate_token()
                SESSION_TOKENS[token] = {
                    'user_id': user['id'],
                    'username': user['username'],
                    'is_admin': user_is_admin,
                    'timestamp': time.time()
                }

                # 区分管理员和普通用户的日志
                if user_is_admin:
                    logger.info(f"【{user['username']}#{user['id']}】登录成功（管理员）(IP: {client_ip})")
                else:
                    logger.info(f"【{user['username']}#{user['id']}】登录成功 (IP: {client_ip})")

                return LoginResponse(
                    success=True,
                    token=token,
                    message="登录成功",
                    user_id=user['id'],
                    username=user['username'],
                    is_admin=user_is_admin
                )

        # 登录失败，记录失败次数
        record_login_failure(client_ip, login_request.username)
        
        # 计算响应延迟（防止快速暴力破解）
        delay = get_response_delay(client_ip)
        if delay > 0:
            logger.info(f"🐢 IP {client_ip} 登录失败，延迟响应 {delay:.1f} 秒")
            await asyncio.sleep(delay)
        
        logger.warning(f"【{login_request.username}】登录失败：用户名或密码错误 (IP: {client_ip})")
        # 检查下次是否需要验证码
        next_captcha_required = is_captcha_required(client_ip)
        return LoginResponse(
            success=False,
            message="用户名或密码错误",
            captcha_required=next_captcha_required
        )

    elif login_request.email and login_request.password:
        # 邮箱/密码登录
        logger.info(f"【{login_request.email}】尝试邮箱密码登录 (IP: {client_ip})")

        user = db_manager.get_user_by_email(login_request.email)
        if user and db_manager.verify_user_password(user['username'], login_request.password):
            # 登录成功，重置计数
            record_login_success(client_ip, login_request.email)

            # 获取is_admin状态
            user_is_admin = user.get('is_admin', False)

            # 生成token
            token = generate_token()
            SESSION_TOKENS[token] = {
                'user_id': user['id'],
                'username': user['username'],
                'is_admin': user_is_admin,
                'timestamp': time.time()
            }

            if user_is_admin:
                logger.info(f"【{user['username']}#{user['id']}】邮箱登录成功（管理员）(IP: {client_ip})")
            else:
                logger.info(f"【{user['username']}#{user['id']}】邮箱登录成功 (IP: {client_ip})")

            return LoginResponse(
                success=True,
                token=token,
                message="登录成功",
                user_id=user['id'],
                username=user['username'],
                is_admin=user_is_admin
            )

        # 登录失败，记录失败次数
        record_login_failure(client_ip, login_request.email)
        
        # 计算响应延迟
        delay = get_response_delay(client_ip)
        if delay > 0:
            await asyncio.sleep(delay)
        
        logger.warning(f"【{login_request.email}】邮箱登录失败：邮箱或密码错误 (IP: {client_ip})")
        next_captcha_required = is_captcha_required(client_ip)
        return LoginResponse(
            success=False,
            message="邮箱或密码错误",
            captcha_required=next_captcha_required
        )

    elif login_request.email and login_request.verification_code:
        # 邮箱/验证码登录
        logger.info(f"【{login_request.email}】尝试邮箱验证码登录 (IP: {client_ip})")

        # 验证邮箱验证码
        if not db_manager.verify_email_code(login_request.email, login_request.verification_code, 'login'):
            # 验证码错误也记录失败
            record_login_failure(client_ip, login_request.email)
            delay = get_response_delay(client_ip)
            if delay > 0:
                await asyncio.sleep(delay)

            logger.warning(f"【{login_request.email}】验证码登录失败：验证码错误或已过期 (IP: {client_ip})")
            next_captcha_required = is_captcha_required(client_ip)
            return LoginResponse(
                success=False,
                message="验证码错误或已过期",
                captcha_required=next_captcha_required
            )

        # 获取用户信息
        user = db_manager.get_user_by_email(login_request.email)
        if not user:
            logger.warning(f"【{login_request.email}】验证码登录失败：用户不存在 (IP: {client_ip})")
            return LoginResponse(
                success=False,
                message="用户不存在"
            )

        # 登录成功，重置计数
        record_login_success(client_ip, login_request.email)

        # 获取is_admin状态
        user_is_admin = user.get('is_admin', False)

        # 生成token
        token = generate_token()
        SESSION_TOKENS[token] = {
            'user_id': user['id'],
            'username': user['username'],
            'is_admin': user_is_admin,
            'timestamp': time.time()
        }

        if user_is_admin:
            logger.info(f"【{user['username']}#{user['id']}】验证码登录成功（管理员）(IP: {client_ip})")
        else:
            logger.info(f"【{user['username']}#{user['id']}】验证码登录成功 (IP: {client_ip})")

        return LoginResponse(
            success=True,
            token=token,
            message="登录成功",
            user_id=user['id'],
            username=user['username'],
            is_admin=user_is_admin
        )

    else:
        return LoginResponse(
            success=False,
            message="请提供有效的登录信息"
        )


# 验证token接口
@app.get('/verify')
async def verify(user_info: Optional[Dict[str, Any]] = Depends(verify_token)):
    if user_info:
        return {
            "authenticated": True,
            "user_id": user_info['user_id'],
            "username": user_info['username'],
            "is_admin": user_info.get('is_admin', False) or user_info['username'] == ADMIN_USERNAME
        }
    return {"authenticated": False}


# 登出接口
@app.post('/logout')
async def logout(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    if credentials and credentials.credentials in SESSION_TOKENS:
        del SESSION_TOKENS[credentials.credentials]
    return {"message": "已登出"}


# 销售额数据查询接口
@app.get('/api/sales')
async def get_sales_data(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user_info: Optional[Dict[str, Any]] = Depends(verify_token)
):
    """
    获取销售额数据
    - start_date: 开始日期 (格式: YYYY-MM-DD)
    - end_date: 结束日期 (格式: YYYY-MM-DD)
    """
    try:
        from db_manager import db_manager

        current_user_id = (user_info or {}).get('user_id')
        if current_user_id is None:
            raise HTTPException(status_code=401, detail='未登录或登录已过期')

        user_cookies = db_manager.get_all_cookies(current_user_id)
        cookie_ids = list(user_cookies.keys())
        if not cookie_ids:
            return {
                'success': True,
                'data': {
                    'sales': [],
                    'total': 0.0,
                    'count': 0
                },
                'message': '获取销售额数据成功'
            }
        
        # 构建查询
        placeholders = ','.join(['?'] * len(cookie_ids))
        query = f"SELECT amount, created_at, order_status FROM orders WHERE cookie_id IN ({placeholders})"
        params = list(cookie_ids)
        
        if start_date:
            utc_start = local_date_to_utc_start(start_date)
            if not utc_start:
                raise HTTPException(status_code=400, detail='开始日期格式错误，应为 YYYY-MM-DD')
            query += " AND created_at >= ?"
            params.append(utc_start)
        if end_date:
            utc_end_exclusive = local_date_to_utc_end_exclusive(end_date)
            if not utc_end_exclusive:
                raise HTTPException(status_code=400, detail='结束日期格式错误，应为 YYYY-MM-DD')
            query += " AND created_at < ?"
            params.append(utc_end_exclusive)
        
        # 执行查询
        orders = db_manager.execute_query(query, params)
        
        # 处理数据
        sales_by_date = {}
        total_sales = 0.0
        valid_count = 0
        skipped_invalid_amount = 0
        skipped_ineligible_status = 0

        for order in orders:
            amount_str = order[0]
            created_at = order[1]
            order_status = order[2]

            if not is_sales_eligible_order_status(order_status):
                skipped_ineligible_status += 1
                continue

            amount = parse_order_amount_value(amount_str)
            if amount is None:
                skipped_invalid_amount += 1
                continue

            local_date = utc_timestamp_to_local_date_string(created_at)
            if not local_date:
                continue

            total_sales += amount
            valid_count += 1

            if local_date not in sales_by_date:
                sales_by_date[local_date] = 0
            sales_by_date[local_date] += amount

        logger.info(
            f"销售额数据统计完成: valid_count={valid_count}, skipped_invalid_amount={skipped_invalid_amount}, "
            f"skipped_ineligible_status={skipped_ineligible_status}"
        )
        
        # 转换为列表格式
        formatted_data = [
            {
                'date': date,
                'amount': round(amount, 2)
            }
            for date, amount in sorted(sales_by_date.items())
        ]
        
        return {
            'success': True,
            'data': {
                'sales': formatted_data,
                'total': round(total_sales, 2),
                'count': valid_count
            },
            'message': '获取销售额数据成功'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取销售额数据失败: {e}")
        return {
            'success': False,
            'data': None,
            'message': f'获取销售额数据失败: {str(e)}'
        }


# 周销售额和月销售额查询接口
@app.get('/api/sales/summary')
async def get_sales_summary(
    user_info: Optional[Dict[str, Any]] = Depends(verify_token)
):
    """
    获取当日、本周和本月销售额摘要
    """
    try:
        from db_manager import db_manager

        current_user_id = (user_info or {}).get('user_id')
        if current_user_id is None:
            raise HTTPException(status_code=401, detail='未登录或登录已过期')

        user_cookies = db_manager.get_all_cookies(current_user_id)
        cookie_ids = list(user_cookies.keys())
        if not cookie_ids:
            now = get_local_now()
            return {
                'success': True,
                'data': {
                    'today_sales': 0.0,
                    'week_sales': 0.0,
                    'month_sales': 0.0,
                    'update_time': now.strftime('%Y-%m-%d %H:%M:%S')
                },
                'message': '获取销售额摘要成功'
            }
        
        # 计算时间范围
        now = get_local_now()
        
        # 当日开始
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        today_start_str = today_start.strftime('%Y-%m-%d')
        
        # 本周开始（周一）
        week_start = today_start - timedelta(days=today_start.weekday())
        week_start_str = week_start.strftime('%Y-%m-%d')
        
        # 本月开始
        month_start = today_start.replace(day=1)
        month_start_str = month_start.strftime('%Y-%m-%d')
        
        # 单次查询获取所有数据，减少数据库访问
        placeholders = ','.join(['?'] * len(cookie_ids))
        month_start_utc = local_date_to_utc_start(month_start_str)
        query = f"SELECT amount, created_at, order_status FROM orders WHERE created_at >= ? AND cookie_id IN ({placeholders})"
        all_orders = db_manager.execute_query(query, [month_start_utc] + cookie_ids)

        # 计算销售额
        today_sales = 0.0
        week_sales = 0.0
        month_sales = 0.0
        skipped_invalid_amount = 0
        skipped_ineligible_status = 0

        for order in all_orders:
            amount_str = order[0]
            created_at = order[1]
            order_status = order[2]

            if not is_sales_eligible_order_status(order_status):
                skipped_ineligible_status += 1
                continue

            amount = parse_order_amount_value(amount_str)
            if amount is None:
                skipped_invalid_amount += 1
                continue

            local_created_at = utc_timestamp_to_local_datetime(created_at)
            if not local_created_at:
                continue

            if local_created_at >= month_start:
                month_sales += amount

            if local_created_at >= week_start:
                week_sales += amount

            if local_created_at >= today_start:
                today_sales += amount

        logger.info(
            f"销售额摘要统计完成: skipped_invalid_amount={skipped_invalid_amount}, "
            f"skipped_ineligible_status={skipped_ineligible_status}"
        )
        
        today_sales = round(today_sales, 2)
        week_sales = round(week_sales, 2)
        month_sales = round(month_sales, 2)
        
        return {
            'success': True,
            'data': {
                'today_sales': today_sales,
                'week_sales': week_sales,
                'month_sales': month_sales,
                'update_time': now.strftime('%Y-%m-%d %H:%M:%S')
            },
            'message': '获取销售额摘要成功'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取销售额摘要失败: {e}")
        return {
            'success': False,
            'data': None,
            'message': f'获取销售额摘要失败: {str(e)}'
        }


# ========================= 防暴力破解管理API =========================

@app.get('/admin/security/login-stats')
async def get_login_security_stats(admin_user: Dict[str, Any] = Depends(verify_admin_token)):
    """获取登录安全统计信息（仅管理员）"""
    current_time = time.time()
    
    # 统计IP封禁信息
    blocked_ips = []
    for ip, data in login_ip_tracker.items():
        if data.get('blocked_until', 0) > current_time:
            blocked_ips.append({
                'ip': ip,
                'attempts': data.get('attempts', 0),
                'blocked_until': data.get('blocked_until', 0),
                'remaining_seconds': int(data['blocked_until'] - current_time)
            })
    
    # 统计用户锁定信息
    locked_users = []
    for username, data in login_user_tracker.items():
        if data.get('locked_until', 0) > current_time:
            locked_users.append({
                'username': username,
                'attempts': data.get('attempts', 0),
                'locked_until': data.get('locked_until', 0),
                'remaining_seconds': int(data['locked_until'] - current_time)
            })
    
    # 最近失败的IP
    recent_failed_ips = []
    for ip, data in login_ip_tracker.items():
        if data.get('attempts', 0) > 0:
            recent_failed_ips.append({
                'ip': ip,
                'attempts': data.get('attempts', 0),
                'last_attempt': data.get('last_attempt', 0)
            })
    recent_failed_ips.sort(key=lambda x: x['last_attempt'], reverse=True)
    
    return {
        'success': True,
        'data': {
            'blocked_ips': blocked_ips,
            'blocked_ip_count': len(blocked_ips),
            'locked_users': locked_users,
            'locked_user_count': len(locked_users),
            'blacklisted_ips': list(ip_blacklist),
            'blacklist_count': len(ip_blacklist),
            'recent_failed_ips': recent_failed_ips[:20],  # 最近20个
            'config': BRUTE_FORCE_CONFIG
        }
    }


@app.post('/admin/security/unblock-ip/{ip}')
async def unblock_ip(ip: str, admin_user: Dict[str, Any] = Depends(verify_admin_token)):
    """解除IP封禁（仅管理员）"""
    unblocked = False
    
    # 从临时封禁中移除
    if ip in login_ip_tracker:
        login_ip_tracker[ip]['blocked_until'] = 0
        login_ip_tracker[ip]['attempts'] = 0
        unblocked = True
        logger.info(f"🔓 管理员 {admin_user['username']} 解除了IP {ip} 的临时封禁")
    
    # 从永久黑名单中移除
    if ip in ip_blacklist:
        ip_blacklist.discard(ip)
        unblocked = True
        logger.info(f"🔓 管理员 {admin_user['username']} 将IP {ip} 从永久黑名单中移除")
    
    if unblocked:
        return {'success': True, 'message': f'IP {ip} 已解除封禁'}
    else:
        return {'success': False, 'message': f'IP {ip} 未在封禁列表中'}


@app.post('/admin/security/unlock-user/{username}')
async def unlock_user(username: str, admin_user: Dict[str, Any] = Depends(verify_admin_token)):
    """解除用户锁定（仅管理员）"""
    if username in login_user_tracker:
        login_user_tracker[username]['locked_until'] = 0
        login_user_tracker[username]['attempts'] = 0
        logger.info(f"🔓 管理员 {admin_user['username']} 解除了用户 {username} 的锁定")
        return {'success': True, 'message': f'用户 {username} 已解除锁定'}
    else:
        return {'success': False, 'message': f'用户 {username} 未在锁定列表中'}


@app.post('/admin/security/blacklist-ip/{ip}')
async def add_ip_to_blacklist(ip: str, admin_user: Dict[str, Any] = Depends(verify_admin_token)):
    """将IP加入永久黑名单（仅管理员）"""
    ip_blacklist.add(ip)
    logger.warning(f"⛔ 管理员 {admin_user['username']} 将IP {ip} 加入永久黑名单")
    return {'success': True, 'message': f'IP {ip} 已加入永久黑名单'}


@app.post('/admin/security/update-config')
async def update_brute_force_config(
    config: Dict[str, Any],
    admin_user: Dict[str, Any] = Depends(verify_admin_token)
):
    """更新防暴力破解配置（仅管理员）"""
    valid_keys = set(BRUTE_FORCE_CONFIG.keys())
    updated = []
    
    for key, value in config.items():
        if key in valid_keys and isinstance(value, (int, float)):
            BRUTE_FORCE_CONFIG[key] = value
            updated.append(key)
    
    if updated:
        logger.info(f"⚙️ 管理员 {admin_user['username']} 更新了防暴力破解配置: {updated}")
        return {'success': True, 'message': f'已更新配置: {updated}', 'config': BRUTE_FORCE_CONFIG}
    else:
        return {'success': False, 'message': '没有有效的配置项被更新'}


# ========================= 防暴力破解管理API结束 =========================


# 修改管理员密码接口
@app.post('/change-admin-password')
async def change_admin_password(request: ChangePasswordRequest, admin_user: Dict[str, Any] = Depends(verify_admin_token)):
    from db_manager import db_manager

    try:
        # 验证当前密码（使用用户表验证）
        if not db_manager.verify_user_password('admin', request.current_password):
            return {"success": False, "message": "当前密码错误"}

        # 更新密码（使用用户表更新）
        success = db_manager.update_user_password('admin', request.new_password)

        if success:
            logger.info(f"【admin#{admin_user['user_id']}】管理员密码修改成功")
            return {"success": True, "message": "密码修改成功"}
        else:
            return {"success": False, "message": "密码修改失败"}

    except Exception as e:
        logger.error(f"修改管理员密码异常: {e}")
        return {"success": False, "message": "系统错误"}


# 生成图形验证码接口
@app.post('/generate-captcha')
async def generate_captcha(request: CaptchaRequest):
    from db_manager import db_manager

    try:
        # 生成图形验证码
        captcha_text, captcha_image = db_manager.generate_captcha()

        if not captcha_image:
            return CaptchaResponse(
                success=False,
                captcha_image="",
                session_id=request.session_id,
                message="图形验证码生成失败"
            )

        # 保存验证码到数据库
        if db_manager.save_captcha(request.session_id, captcha_text):
            return CaptchaResponse(
                success=True,
                captcha_image=captcha_image,
                session_id=request.session_id,
                message="图形验证码生成成功"
            )
        else:
            return CaptchaResponse(
                success=False,
                captcha_image="",
                session_id=request.session_id,
                message="图形验证码保存失败"
            )

    except Exception as e:
        logger.error(f"生成图形验证码失败: {e}")
        return CaptchaResponse(
            success=False,
            captcha_image="",
            session_id=request.session_id,
            message="图形验证码生成失败"
        )


# 验证图形验证码接口
@app.post('/verify-captcha')
async def verify_captcha(request: VerifyCaptchaRequest):
    from db_manager import db_manager

    try:
        if db_manager.verify_captcha(request.session_id, request.captcha_code):
            return VerifyCaptchaResponse(
                success=True,
                message="图形验证码验证成功"
            )
        else:
            return VerifyCaptchaResponse(
                success=False,
                message="图形验证码错误或已过期"
            )

    except Exception as e:
        logger.error(f"验证图形验证码失败: {e}")
        return VerifyCaptchaResponse(
            success=False,
            message="图形验证码验证失败"
        )


# 发送验证码接口（需要先验证图形验证码）
@app.post('/send-verification-code')
async def send_verification_code(request: SendCodeRequest):
    from db_manager import db_manager

    try:
        # 检查是否已验证图形验证码
        # 通过检查数据库中是否存在已验证的图形验证码记录
        with db_manager.lock:
            cursor = db_manager.conn.cursor()
            current_time = time.time()

            # 查找最近5分钟内该session_id的验证记录
            # 由于验证成功后验证码会被删除，我们需要另一种方式来跟踪验证状态
            # 这里我们检查该session_id是否在最近验证过（通过检查是否有已删除的记录）

            # 为了简化，我们要求前端在验证图形验证码成功后立即发送邮件验证码
            # 或者我们可以在验证成功后设置一个临时标记
            pass

        # 根据验证码类型进行不同的检查
        if request.type == 'register':
            # 注册验证码：检查邮箱是否已注册
            existing_user = db_manager.get_user_by_email(request.email)
            if existing_user:
                return SendCodeResponse(
                    success=False,
                    message="该邮箱已被注册"
                )
        elif request.type == 'login':
            # 登录验证码：检查邮箱是否存在
            existing_user = db_manager.get_user_by_email(request.email)
            if not existing_user:
                return SendCodeResponse(
                    success=False,
                    message="该邮箱未注册"
                )

        # 生成验证码
        code = db_manager.generate_verification_code()

        # 保存验证码到数据库
        if not db_manager.save_verification_code(request.email, code, request.type):
            return SendCodeResponse(
                success=False,
                message="验证码保存失败，请稍后重试"
            )

        # 发送验证码邮件
        if await db_manager.send_verification_email(request.email, code):
            return SendCodeResponse(
                success=True,
                message="验证码已发送到您的邮箱，请查收"
            )
        else:
            return SendCodeResponse(
                success=False,
                message="验证码发送失败，请检查邮箱地址或稍后重试"
            )

    except Exception as e:
        logger.error(f"发送验证码失败: {e}")
        return SendCodeResponse(
            success=False,
            message="发送验证码失败，请稍后重试"
        )


# 用户注册接口
@app.post('/register')
async def register(request: RegisterRequest):
    from db_manager import db_manager

    # 检查注册是否开启
    registration_enabled = db_manager.get_system_setting('registration_enabled')
    if registration_enabled != 'true':
        logger.warning(f"【{request.username}】注册失败: 注册功能已关闭")
        return RegisterResponse(
            success=False,
            message="注册功能已关闭，请联系管理员"
        )

    try:
        logger.info(f"【{request.username}】尝试注册，邮箱: {request.email}")

        # 验证邮箱验证码
        if not db_manager.verify_email_code(request.email, request.verification_code):
            logger.warning(f"【{request.username}】注册失败: 验证码错误或已过期")
            return RegisterResponse(
                success=False,
                message="验证码错误或已过期"
            )

        # 检查用户名是否已存在
        existing_user = db_manager.get_user_by_username(request.username)
        if existing_user:
            logger.warning(f"【{request.username}】注册失败: 用户名已存在")
            return RegisterResponse(
                success=False,
                message="用户名已存在"
            )

        # 检查邮箱是否已注册
        existing_email = db_manager.get_user_by_email(request.email)
        if existing_email:
            logger.warning(f"【{request.username}】注册失败: 邮箱已被注册")
            return RegisterResponse(
                success=False,
                message="该邮箱已被注册"
            )

        # 创建用户
        if db_manager.create_user(request.username, request.email, request.password):
            logger.info(f"【{request.username}】注册成功")
            return RegisterResponse(
                success=True,
                message="注册成功，请登录"
            )
        else:
            logger.error(f"【{request.username}】注册失败: 数据库操作失败")
            return RegisterResponse(
                success=False,
                message="注册失败，请稍后重试"
            )

    except Exception as e:
        logger.error(f"【{request.username}】注册异常: {e}")
        return RegisterResponse(
            success=False,
            message="注册失败，请稍后重试"
        )


# ------------------------- 发送消息接口 -------------------------

# 固定的API秘钥（生产环境中应该从配置文件或环境变量读取）
# 注意：现在从系统设置中读取QQ回复消息秘钥
API_SECRET_KEY = "xianyu_api_secret_2024"  # 保留作为后备

class SendMessageRequest(BaseModel):
    api_key: str
    cookie_id: str
    chat_id: str
    to_user_id: str
    message: str


class SendMessageResponse(BaseModel):
    success: bool
    message: str


def verify_api_key(api_key: str) -> bool:
    """验证API秘钥"""
    try:
        # 从系统设置中获取QQ回复消息秘钥
        from db_manager import db_manager
        qq_secret_key = db_manager.get_system_setting('qq_reply_secret_key')

        # 如果系统设置中没有配置，使用默认值
        if not qq_secret_key:
            qq_secret_key = API_SECRET_KEY

        return api_key == qq_secret_key
    except Exception as e:
        logger.error(f"验证API秘钥时发生异常: {e}")
        # 异常情况下使用默认秘钥验证
        return api_key == API_SECRET_KEY


@app.post('/send-message', response_model=SendMessageResponse)
async def send_message_api(request: SendMessageRequest):
    """发送消息API接口（使用秘钥验证）"""
    try:
        # 清理所有参数中的换行符
        def clean_param(param_str):
            """清理参数中的换行符"""
            if isinstance(param_str, str):
                return param_str.replace('\\n', '').replace('\n', '')
            return param_str

        # 清理所有参数
        cleaned_api_key = clean_param(request.api_key)
        cleaned_cookie_id = clean_param(request.cookie_id)
        cleaned_chat_id = clean_param(request.chat_id)
        cleaned_to_user_id = clean_param(request.to_user_id)
        cleaned_message = clean_param(request.message)

        # 验证API秘钥不能为空
        if not cleaned_api_key:
            logger.warning("API秘钥为空")
            return SendMessageResponse(
                success=False,
                message="API秘钥不能为空"
            )

        # 特殊测试秘钥处理
        if cleaned_api_key == "zhinina_test_key":
            logger.info("使用测试秘钥，直接返回成功")
            return SendMessageResponse(
                success=True,
                message="接口验证成功"
            )

        # 验证API秘钥
        if not verify_api_key(cleaned_api_key):
            logger.warning(f"API秘钥验证失败: {mask_sensitive_text(cleaned_api_key)}")
            return SendMessageResponse(
                success=False,
                message="API秘钥验证失败"
            )

        # 验证必需参数不能为空
        required_params = {
            'cookie_id': cleaned_cookie_id,
            'chat_id': cleaned_chat_id,
            'to_user_id': cleaned_to_user_id,
            'message': cleaned_message
        }

        for param_name, param_value in required_params.items():
            if not param_value:
                logger.warning(f"必需参数 {param_name} 为空")
                return SendMessageResponse(
                    success=False,
                    message=f"参数 {param_name} 不能为空"
                )

        # 直接获取XianyuLive实例，跳过cookie_manager检查
        from XianyuAutoAsync import XianyuLive, ConnectionState
        live_instance = XianyuLive.get_instance(cleaned_cookie_id)

        if not live_instance:
            logger.warning(f"账号实例不存在或未连接: {cleaned_cookie_id}")
            return SendMessageResponse(
                success=False,
                message="账号实例不存在或未连接，请检查账号状态"
            )

        # 检查WebSocket连接状态（使用connection_state作为主要判断依据）
        # connection_state 是项目维护的连接状态，比 ws.closed 更可靠
        if live_instance.connection_state != ConnectionState.CONNECTED:
            logger.warning(f"账号WebSocket连接状态异常: {cleaned_cookie_id}, 状态: {live_instance.connection_state}")
            return SendMessageResponse(
                success=False,
                message=f"账号WebSocket连接状态异常({live_instance.connection_state.value})，请等待重连"
            )
        
        # 额外检查ws对象是否存在
        if not live_instance.ws:
            logger.warning(f"账号WebSocket对象不存在: {cleaned_cookie_id}")
            return SendMessageResponse(
                success=False,
                message="账号WebSocket连接未就绪，请等待重连"
            )

        # 发送消息（使用清理后的所有参数）
        await live_instance.send_msg(
            live_instance.ws,
            cleaned_chat_id,
            cleaned_to_user_id,
            cleaned_message
        )

        logger.info(f"API成功发送消息: {cleaned_cookie_id} -> {cleaned_to_user_id}, 内容: {cleaned_message[:50]}{'...' if len(cleaned_message) > 50 else ''}")

        return SendMessageResponse(
            success=True,
            message="消息发送成功"
        )

    except Exception as e:
        # 使用清理后的参数记录日志
        cookie_id_for_log = clean_param(request.cookie_id) if 'clean_param' in locals() else request.cookie_id
        to_user_id_for_log = clean_param(request.to_user_id) if 'clean_param' in locals() else request.to_user_id
        logger.error(f"API发送消息异常: {cookie_id_for_log} -> {to_user_id_for_log}, 错误: {mask_sensitive_text(e)}")
        return SendMessageResponse(
            success=False,
            message="发送消息失败，请稍后重试"
        )


@app.post("/xianyu/reply", response_model=ResponseModel)
async def xianyu_reply(req: RequestModel):
    msg_template = match_reply(req.cookie_id, req.send_message)
    is_default_reply = False

    if not msg_template:
        # 从数据库获取默认回复
        from db_manager import db_manager
        default_reply_settings = db_manager.get_default_reply(req.cookie_id)

        if default_reply_settings and default_reply_settings.get('enabled', False):
            # 检查是否开启了"只回复一次"功能
            if default_reply_settings.get('reply_once', False):
                # 检查是否已经回复过这个chat_id
                if db_manager.has_default_reply_record(req.cookie_id, req.chat_id):
                    raise HTTPException(status_code=404, detail="该对话已使用默认回复，不再重复回复")

            msg_template = default_reply_settings.get('reply_content', '')
            is_default_reply = True

        # 如果数据库中没有设置或为空，返回错误
        if not msg_template:
            raise HTTPException(status_code=404, detail="未找到匹配的回复规则且未设置默认回复")

    # 按占位符格式化
    try:
        send_msg = msg_template.format(
            send_user_id=req.send_user_id,
            send_user_name=req.send_user_name,
            send_message=req.send_message,
        )
    except Exception:
        # 如果格式化失败，返回原始内容
        send_msg = msg_template

    # 如果是默认回复且开启了"只回复一次"，记录回复记录
    if is_default_reply:
        from db_manager import db_manager
        default_reply_settings = db_manager.get_default_reply(req.cookie_id)
        if default_reply_settings and default_reply_settings.get('reply_once', False):
            db_manager.add_default_reply_record(req.cookie_id, req.chat_id)

    return {"code": 200, "data": {"send_msg": send_msg}}

# ------------------------- 账号 / 关键字管理接口 -------------------------


class CookieIn(BaseModel):
    id: str
    value: str


class CookieStatusIn(BaseModel):
    enabled: bool


class DefaultReplyIn(BaseModel):
    enabled: bool
    reply_content: Optional[str] = None
    reply_once: bool = False


class NotificationChannelIn(BaseModel):
    name: str
    type: str = "qq"
    config: str


class NotificationChannelUpdate(BaseModel):
    name: str
    config: str
    enabled: bool = True


class MessageNotificationIn(BaseModel):
    channel_id: int
    enabled: bool = True


class SystemSettingIn(BaseModel):
    value: str
    description: Optional[str] = None


class SystemSettingCreateIn(BaseModel):
    key: str
    value: str
    description: Optional[str] = None





@app.get("/cookies")
def list_cookies(current_user: Dict[str, Any] = Depends(get_current_user)):
    if cookie_manager.manager is None:
        return []

    # 获取当前用户的cookies
    user_id = current_user['user_id']
    from db_manager import db_manager
    user_cookies = db_manager.get_all_cookies(user_id)
    return list(user_cookies.keys())


@app.get("/cookies/details")
def get_cookies_details(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取所有Cookie的详细信息（包括值和状态）"""
    if cookie_manager.manager is None:
        return []

    # 获取当前用户的cookies
    user_id = current_user['user_id']
    from db_manager import db_manager
    user_cookies = db_manager.get_all_cookies(user_id)

    result = []
    for cookie_id, cookie_value in user_cookies.items():
        cookie_enabled = cookie_manager.manager.get_cookie_status(cookie_id)
        auto_confirm = db_manager.get_auto_confirm(cookie_id)
        auto_comment = db_manager.get_auto_comment(cookie_id)
        # 获取备注信息
        cookie_details = db_manager.get_cookie_details(cookie_id)
        remark = cookie_details.get('remark', '') if cookie_details else ''
        username = cookie_details.get('username', '') if cookie_details else ''
        has_password = bool(cookie_details.get('password')) if cookie_details else False

        result.append({
            'id': cookie_id,
            'value': mask_cookie_value(cookie_value),
            'has_cookie_value': bool(cookie_value),
            'enabled': cookie_enabled,
            'auto_confirm': auto_confirm,
            'auto_comment': auto_comment,
            'remark': remark,
            'username': username,
            'has_password': has_password,
            'pause_duration': cookie_details.get('pause_duration', 10) if cookie_details else 10
        })
    return result


@app.post("/cookies")
def add_cookie(item: CookieIn, current_user: Dict[str, Any] = Depends(get_current_user)):
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")
    try:
        # 添加cookie时绑定到当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager

        log_with_user('info', f"尝试添加Cookie: {item.id}, 当前用户ID: {user_id}, 用户名: {current_user.get('username', 'unknown')}", current_user)

        # 检查cookie是否已存在且属于其他用户
        existing_cookies = db_manager.get_all_cookies()
        if item.id in existing_cookies:
            # 检查是否属于当前用户
            user_cookies = db_manager.get_all_cookies(user_id)
            if item.id not in user_cookies:
                log_with_user('warning', f"Cookie ID冲突: {item.id} 已被其他用户使用", current_user)
                raise HTTPException(status_code=400, detail="该Cookie ID已被其他用户使用")

        # 保存到数据库时指定用户ID
        db_manager.save_cookie(item.id, item.value, user_id)

        # 添加到CookieManager，同时指定用户ID
        cookie_manager.manager.add_cookie(item.id, item.value, user_id=user_id)
        log_with_user('info', f"Cookie添加成功: {item.id}", current_user)
        return {"msg": "success"}
    except HTTPException:
        raise
    except Exception as e:
        log_with_user('error', f"添加Cookie失败: {item.id} - {mask_sensitive_text(e)}", current_user)
        raise HTTPException(status_code=400, detail=safe_client_error("添加Cookie失败，请检查输入后重试"))


@app.put('/cookies/{cid}')
def update_cookie(cid: str, item: CookieIn, current_user: Dict[str, Any] = Depends(get_current_user)):
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail='CookieManager 未就绪')
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        # 获取旧的 cookie 值，用于判断是否需要重启任务
        old_cookie_details = db_manager.get_cookie_details(cid)
        old_cookie_value = old_cookie_details.get('value') if old_cookie_details else None

        # 使用 update_cookie_account_info 更新（只更新cookie值，不覆盖其他字段）
        success = db_manager.update_cookie_account_info(cid, cookie_value=item.value)
        
        if not success:
            raise HTTPException(status_code=400, detail="更新Cookie失败")
        
        # 只有当 cookie 值真的发生变化时才重启任务
        if item.value != old_cookie_value:
            logger.info(f"Cookie值已变化，重启任务: {cid}")
            cookie_manager.manager.update_cookie(cid, item.value, save_to_db=False)
        else:
            logger.info(f"Cookie值未变化，无需重启任务: {cid}")
        
        return {'msg': 'updated'}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新Cookie失败: {cid} - {mask_sensitive_text(e)}")
        raise HTTPException(status_code=400, detail=safe_client_error("更新Cookie失败，请稍后重试"))


class CookieAccountInfo(BaseModel):
    """账号信息更新模型"""
    value: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    show_browser: Optional[bool] = None


class AccountLoginInfoUpdate(BaseModel):
    """兼容 super-butler 的账号登录信息更新模型。"""
    username: Optional[str] = None
    login_password: Optional[str] = None
    show_browser: Optional[bool] = None


@app.put("/cookies/{cid}/login-info")
def update_cookie_login_info(cid: str, update_data: AccountLoginInfoUpdate, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新账号登录信息（兼容接口：用户名、密码、是否显示浏览器）"""
    try:
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        success = db_manager.update_cookie_account_info(
            cid,
            username=update_data.username,
            password=update_data.login_password,
            show_browser=update_data.show_browser
        )

        if not success:
            raise HTTPException(status_code=500, detail="更新登录信息失败")

        return {"success": True, "message": "登录信息已更新"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新登录信息失败: {cid} - {mask_sensitive_text(e)}")
        raise HTTPException(status_code=400, detail=safe_client_error("更新登录信息失败，请稍后重试"))


@app.post("/cookie/{cid}/account-info")
def update_cookie_account_info(cid: str, info: CookieAccountInfo, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新账号信息（Cookie、用户名、密码、显示浏览器设置）"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail='CookieManager 未就绪')
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        # 获取旧的 cookie 值，用于判断是否需要重启任务
        old_cookie_details = db_manager.get_cookie_details(cid)
        old_cookie_value = old_cookie_details.get('value') if old_cookie_details else None
        
        # 更新数据库
        success = db_manager.update_cookie_account_info(
            cid, 
            cookie_value=info.value,
            username=info.username,
            password=info.password,
            show_browser=info.show_browser
        )
        
        if not success:
            raise HTTPException(status_code=400, detail="更新账号信息失败")
        
        # 只有当 cookie 值真的发生变化时才重启任务
        if info.value is not None and info.value != old_cookie_value:
            logger.info(f"Cookie值已变化，重启任务: {cid}")
            cookie_manager.manager.update_cookie(cid, info.value, save_to_db=False)
        else:
            logger.info(f"Cookie值未变化，无需重启任务: {cid}")
        
        return {'msg': 'updated', 'success': True}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新账号信息失败: {mask_sensitive_text(e)}")
        raise HTTPException(status_code=400, detail=safe_client_error("更新账号信息失败，请稍后重试"))


@app.get("/cookie/{cid}/details")
def get_cookie_account_details(cid: str, include_secrets: bool = False, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取账号详细信息（包括用户名、密码、显示浏览器设置）"""
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        # 获取详细信息
        details = db_manager.get_cookie_details(cid)
        
        if not details:
            raise HTTPException(status_code=404, detail="账号不存在")

        if not include_secrets:
            details = {
                **details,
                'value': mask_cookie_value(details.get('value')),
                'password': mask_secret_value(details.get('password')),
                'proxy_pass': mask_secret_value(details.get('proxy_pass')),
                'has_cookie_value': bool(details.get('value')),
                'has_password': bool(details.get('password')),
                'has_proxy_pass': bool(details.get('proxy_pass')),
            }
        
        return details
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取账号详情失败: {mask_sensitive_text(e)}")
        raise HTTPException(status_code=400, detail=safe_client_error("获取账号详情失败，请稍后重试"))


# ========================= 代理配置相关接口 =========================

class ProxyConfig(BaseModel):
    """代理配置模型"""
    proxy_type: Optional[str] = 'none'  # none/http/https/socks5
    proxy_host: Optional[str] = ''
    proxy_port: Optional[int] = 0
    proxy_user: Optional[str] = ''
    proxy_pass: Optional[str] = ''


@app.get("/cookie/{cid}/proxy")
def get_cookie_proxy_config(cid: str, include_secret: bool = False, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取账号的代理配置"""
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        # 获取代理配置
        proxy_config = db_manager.get_cookie_proxy_config(cid)

        if not include_secret:
            proxy_config = {
                **proxy_config,
                'proxy_pass': mask_secret_value(proxy_config.get('proxy_pass')),
                'has_proxy_pass': bool(proxy_config.get('proxy_pass')),
            }
        
        return {
            'success': True,
            'data': proxy_config
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取代理配置失败: {mask_sensitive_text(e)}")
        raise HTTPException(status_code=400, detail=safe_client_error("获取代理配置失败，请稍后重试"))


@app.post("/cookie/{cid}/proxy")
def update_cookie_proxy_config(cid: str, config: ProxyConfig, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新账号的代理配置"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail='CookieManager 未就绪')
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        # 验证代理类型
        valid_proxy_types = ['none', 'http', 'https', 'socks5']
        if config.proxy_type not in valid_proxy_types:
            raise HTTPException(status_code=400, detail=f"无效的代理类型，支持的类型: {', '.join(valid_proxy_types)}")

        # 如果设置了代理类型（非none），验证必要字段
        if config.proxy_type != 'none':
            if not config.proxy_host:
                raise HTTPException(status_code=400, detail="代理地址不能为空")
            if not config.proxy_port or config.proxy_port <= 0:
                raise HTTPException(status_code=400, detail="代理端口无效")

        # 更新数据库
        success = db_manager.update_cookie_proxy_config(
            cid,
            proxy_type=config.proxy_type,
            proxy_host=config.proxy_host,
            proxy_port=config.proxy_port,
            proxy_user=config.proxy_user,
            proxy_pass=config.proxy_pass
        )
        
        if not success:
            raise HTTPException(status_code=400, detail="更新代理配置失败")
        
        # 重启账号任务以应用新的代理配置
        logger.info(f"代理配置已更新，重启账号任务: {cid}")
        cookie_value = user_cookies.get(cid)
        if cookie_value:
            cookie_manager.manager.update_cookie(cid, cookie_value, save_to_db=False)
        
        return {
            'success': True,
            'msg': '代理配置已更新，账号任务已重启'
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新代理配置失败: {mask_sensitive_text(e)}")
        raise HTTPException(status_code=400, detail=safe_client_error("更新代理配置失败，请稍后重试"))


# ========================= 账号密码登录相关接口 =========================

def _update_session_risk_log(session_id: str, status: str, processing_result: str = None, error_message: str = None):
    """更新登录会话关联的风控日志状态"""
    try:
        session = password_login_sessions.get(session_id)
        if not session:
            return
        log_id = session.get('risk_control_log_id')
        if not log_id:
            return
        db_manager.update_risk_control_log(
            log_id=log_id,
            processing_status=status,
            processing_result=processing_result,
            error_message=error_message
        )
    except Exception as e:
        logger.error(f"更新风控日志状态失败: {e}")

async def _execute_password_login(
    session_id: str,
    account_id: str,
    account: str,
    password: str,
    show_browser: bool,
    slider_mode: str,
    user_id: int,
    current_user: Dict[str, Any]
):
    """后台执行账号密码登录任务"""
    try:
        log_with_user('info', f"开始执行账号密码登录任务: {session_id}, 账号: {account_id}", current_user)
        
        # 导入 XianyuSliderStealth
        from utils.xianyu_slider_stealth import XianyuSliderStealth
        import base64
        import io
        
        # 创建 XianyuSliderStealth 实例
        slider_instance = XianyuSliderStealth(
            user_id=account_id,
            enable_learning=True,
            headless=not show_browser
        )
        
        # 更新会话信息
        password_login_sessions[session_id]['slider_instance'] = slider_instance
        
        # 定义通知回调函数，用于检测到人脸认证时返回验证链接或截图（同步函数）
        def notification_callback(message: str, screenshot_path: str = None, verification_url: str = None, screenshot_path_new: str = None):
            """人脸认证通知回调（同步）
            
            Args:
                message: 通知消息
                screenshot_path: 旧版截图路径（兼容参数）
                verification_url: 验证链接
                screenshot_path_new: 新版截图路径（新参数，优先使用）
            """
            try:
                # 优先使用新的截图路径参数
                actual_screenshot_path = screenshot_path_new if screenshot_path_new else screenshot_path
                
                # 优先使用截图路径，如果没有截图则使用验证链接
                if actual_screenshot_path and os.path.exists(actual_screenshot_path):
                    # 更新会话状态，保存截图路径
                    password_login_sessions[session_id]['status'] = 'verification_required'
                    password_login_sessions[session_id]['screenshot_path'] = actual_screenshot_path
                    password_login_sessions[session_id]['verification_url'] = None
                    password_login_sessions[session_id]['qr_code_url'] = None
                    log_with_user('info', f"人脸认证截图已保存: {session_id}, 路径: {actual_screenshot_path}", current_user)
                    
                    # 发送通知到用户配置的渠道
                    def send_face_verification_notification():
                        """在后台线程中发送人脸验证通知"""
                        try:
                            from XianyuAutoAsync import XianyuLive
                            log_with_user('info', f"开始尝试发送人脸验证通知: {account_id}", current_user)
                            
                            # 尝试获取XianyuLive实例（如果账号已经存在）
                            live_instance = XianyuLive.get_instance(account_id)
                            
                            if live_instance:
                                log_with_user('info', f"找到账号实例，准备发送通知: {account_id}", current_user)
                                # 创建新的事件循环来运行异步通知
                                new_loop = asyncio.new_event_loop()
                                asyncio.set_event_loop(new_loop)
                                try:
                                    new_loop.run_until_complete(
                                        live_instance.send_token_refresh_notification(
                                            error_message=message,
                                            notification_type="face_verification",
                                            verification_url=None,
                                            attachment_path=actual_screenshot_path
                                        )
                                    )
                                    log_with_user('info', f"✅ 已发送人脸验证通知: {account_id}", current_user)
                                except Exception as notify_err:
                                    log_with_user('error', f"发送人脸验证通知失败: {str(notify_err)}", current_user)
                                    import traceback
                                    log_with_user('error', f"通知错误详情: {traceback.format_exc()}", current_user)
                                finally:
                                    new_loop.close()
                            else:
                                # 如果账号实例不存在，记录警告并尝试从数据库获取通知配置
                                log_with_user('warning', f"账号实例不存在: {account_id}，尝试从数据库获取通知配置", current_user)
                                try:
                                    # 尝试从数据库获取通知配置
                                    notifications = db_manager.get_account_notifications(account_id)
                                    if notifications:
                                        log_with_user('info', f"找到 {len(notifications)} 个通知配置，但需要账号实例才能发送", current_user)
                                        log_with_user('warning', f"账号实例不存在，无法发送通知: {account_id}。请确保账号已登录并运行中。", current_user)
                                    else:
                                        log_with_user('warning', f"账号 {account_id} 未配置通知渠道", current_user)
                                except Exception as db_err:
                                    log_with_user('error', f"获取通知配置失败: {str(db_err)}", current_user)
                        except Exception as notify_err:
                            log_with_user('error', f"发送人脸验证通知时出错: {str(notify_err)}", current_user)
                            import traceback
                            log_with_user('error', f"通知错误详情: {traceback.format_exc()}", current_user)
                    
                    # 在后台线程中发送通知，避免阻塞登录流程
                    import threading
                    notification_thread = threading.Thread(target=send_face_verification_notification)
                    notification_thread.daemon = True
                    notification_thread.start()
                    log_with_user('info', f"已启动人脸验证通知发送线程: {account_id}", current_user)
                elif verification_url:
                    # 如果没有截图，使用验证链接（兼容旧版本）
                    password_login_sessions[session_id]['status'] = 'verification_required'
                    password_login_sessions[session_id]['verification_url'] = verification_url
                    password_login_sessions[session_id]['screenshot_path'] = None
                    password_login_sessions[session_id]['qr_code_url'] = None
                    log_with_user('info', f"人脸认证验证链接已保存: {session_id}, URL: {verification_url}", current_user)
                    
                    # 发送通知到用户配置的渠道
                    def send_face_verification_notification():
                        """在后台线程中发送人脸验证通知"""
                        try:
                            from XianyuAutoAsync import XianyuLive
                            log_with_user('info', f"开始尝试发送人脸验证通知: {account_id}", current_user)
                            
                            # 尝试获取XianyuLive实例（如果账号已经存在）
                            live_instance = XianyuLive.get_instance(account_id)
                            
                            if live_instance:
                                log_with_user('info', f"找到账号实例，准备发送通知: {account_id}", current_user)
                                # 创建新的事件循环来运行异步通知
                                new_loop = asyncio.new_event_loop()
                                asyncio.set_event_loop(new_loop)
                                try:
                                    new_loop.run_until_complete(
                                        live_instance.send_token_refresh_notification(
                                            error_message=message,
                                            notification_type="face_verification",
                                            verification_url=verification_url
                                        )
                                    )
                                    log_with_user('info', f"✅ 已发送人脸验证通知: {account_id}", current_user)
                                except Exception as notify_err:
                                    log_with_user('error', f"发送人脸验证通知失败: {str(notify_err)}", current_user)
                                    import traceback
                                    log_with_user('error', f"通知错误详情: {traceback.format_exc()}", current_user)
                                finally:
                                    new_loop.close()
                            else:
                                # 如果账号实例不存在，记录警告并尝试从数据库获取通知配置
                                log_with_user('warning', f"账号实例不存在: {account_id}，尝试从数据库获取通知配置", current_user)
                                try:
                                    # 尝试从数据库获取通知配置
                                    notifications = db_manager.get_account_notifications(account_id)
                                    if notifications:
                                        log_with_user('info', f"找到 {len(notifications)} 个通知配置，但需要账号实例才能发送", current_user)
                                        log_with_user('warning', f"账号实例不存在，无法发送通知: {account_id}。请确保账号已登录并运行中。", current_user)
                                    else:
                                        log_with_user('warning', f"账号 {account_id} 未配置通知渠道", current_user)
                                except Exception as db_err:
                                    log_with_user('error', f"获取通知配置失败: {str(db_err)}", current_user)
                        except Exception as notify_err:
                            log_with_user('error', f"发送人脸验证通知时出错: {str(notify_err)}", current_user)
                            import traceback
                            log_with_user('error', f"通知错误详情: {traceback.format_exc()}", current_user)
                    
                    # 在后台线程中发送通知，避免阻塞登录流程
                    import threading
                    notification_thread = threading.Thread(target=send_face_verification_notification)
                    notification_thread.daemon = True
                    notification_thread.start()
                    log_with_user('info', f"已启动人脸验证通知发送线程: {account_id}", current_user)
            except Exception as e:
                log_with_user('error', f"处理人脸认证通知失败: {str(e)}", current_user)
        
        # 调用登录方法（同步方法，需要在后台线程中执行）
        import threading

        def run_login():
            from db_manager import db_manager  # 在函数开头导入，避免作用域问题
            try:
                cookies_dict = slider_instance.login_with_password_playwright(
                    account=account,
                    password=password,
                    show_browser=show_browser,
                    slider_mode=slider_mode,
                    notification_callback=notification_callback
                )
                
                if cookies_dict is None:
                    password_login_sessions[session_id]['status'] = 'failed'
                    password_login_sessions[session_id]['error'] = '登录失败，请检查账号密码是否正确'
                    log_with_user('error', f"账号密码登录失败: {account_id}", current_user)
                    # 更新风控日志状态
                    _update_session_risk_log(session_id, 'failed', error_message='登录失败，账号密码可能错误')
                    return
                
                # 将cookie字典转换为字符串格式
                cookies_str = '; '.join([f"{k}={v}" for k, v in cookies_dict.items()])
                
                log_with_user('info', f"账号密码登录成功，获取到 {len(cookies_dict)} 个Cookie字段: {account_id}", current_user)
                
                # 检查是否已存在相同账号ID的Cookie
                existing_cookies = db_manager.get_all_cookies(user_id)
                is_new_account = account_id not in existing_cookies
                
                # 保存账号密码和Cookie到数据库
                # 使用 update_cookie_account_info 来保存，它会自动处理新账号和现有账号的情况
                # 注意：刷新模式下不更新 show_browser，避免临时调试选项被永久保存
                is_refresh_mode = password_login_sessions.get(session_id, {}).get('refresh_mode', False)
                update_success = db_manager.update_cookie_account_info(
                    account_id,
                    cookie_value=cookies_str,
                    username=account,
                    password=password,
                    show_browser=show_browser if not is_refresh_mode else None,  # 刷新模式不更新此字段
                    user_id=user_id  # 新账号时需要提供user_id
                )
                
                if update_success:
                    if is_new_account:
                        log_with_user('info', f"新账号Cookie和账号密码已保存: {account_id}", current_user)
                    else:
                        log_with_user('info', f"现有账号Cookie和账号密码已更新: {account_id}", current_user)
                else:
                    log_with_user('error', f"保存账号信息失败: {account_id}", current_user)
                
                # 添加到或更新cookie_manager（注意：不要在这里调用add_cookie或update_cookie，因为它们会覆盖账号密码）
                # 账号密码已经在上面通过update_cookie_account_info保存了
                # 这里只需要更新内存中的cookie值，不保存到数据库（避免覆盖账号密码）
                if cookie_manager.manager:
                    # 更新内存中的cookie值
                    cookie_manager.manager.cookies[account_id] = cookies_str
                    log_with_user('info', f"已更新cookie_manager中的Cookie（内存）: {account_id}", current_user)
                    
                    # 如果是新账号，需要启动任务
                    if is_new_account:
                        # 使用异步方式启动任务，但不保存到数据库（避免覆盖账号密码）
                        try:
                            import asyncio
                            loop = cookie_manager.manager.loop
                            if loop:
                                # 确保关键词列表存在
                                if account_id not in cookie_manager.manager.keywords:
                                    cookie_manager.manager.keywords[account_id] = []
                                
                                # 在后台启动任务（使用线程安全的方式，因为run_login是在后台线程中运行的）
                                try:
                                    # 尝试使用run_coroutine_threadsafe，这是线程安全的方式
                                    fut = asyncio.run_coroutine_threadsafe(
                                        cookie_manager.manager._run_xianyu(account_id, cookies_str, user_id),
                                        loop
                                    )
                                    # 不等待结果，让它在后台运行
                                    log_with_user('info', f"已启动新账号任务: {account_id}", current_user)
                                except RuntimeError as e:
                                    # 如果事件循环未运行，记录警告但不影响登录成功
                                    log_with_user('warning', f"事件循环未运行，无法启动新账号任务: {account_id}, 错误: {str(e)}", current_user)
                                    log_with_user('info', f"账号已保存，将在系统重启后自动启动任务: {account_id}", current_user)
                        except Exception as task_err:
                            log_with_user('warning', f"启动新账号任务失败: {account_id}, 错误: {str(task_err)}", current_user)
                            import traceback
                            logger.error(traceback.format_exc())
                
                # 登录成功后，调用_refresh_cookies_via_browser刷新Cookie
                try:
                    log_with_user('info', f"开始调用_refresh_cookies_via_browser刷新Cookie: {account_id}", current_user)
                    from XianyuAutoAsync import XianyuLive
                    
                    # 创建临时的XianyuLive实例来刷新Cookie
                    temp_xianyu = XianyuLive(
                        cookies_str=cookies_str,
                        cookie_id=account_id,
                        user_id=user_id
                    )
                    
                    # 重置扫码登录Cookie刷新标志，确保账号密码登录后能立即刷新
                    try:
                        temp_xianyu.reset_qr_cookie_refresh_flag()
                        log_with_user('info', f"已重置扫码登录Cookie刷新标志: {account_id}", current_user)
                    except Exception as reset_err:
                        log_with_user('debug', f"重置扫码登录Cookie刷新标志失败（不影响刷新）: {str(reset_err)}", current_user)
                    
                    # 在后台异步执行刷新（不阻塞主流程）
                    async def refresh_cookies_task():
                        try:
                            refresh_success = await temp_xianyu._refresh_cookies_via_browser(triggered_by_refresh_token=False)
                            if refresh_success:
                                log_with_user('info', f"Cookie刷新成功: {account_id}", current_user)
                                # 刷新成功后，从数据库获取更新后的Cookie
                                updated_cookie_info = db_manager.get_cookie_details(account_id)
                                if updated_cookie_info:
                                    refreshed_cookies = updated_cookie_info.get('value', '')
                                    if refreshed_cookies:
                                        # 更新cookie_manager中的Cookie
                                        if cookie_manager.manager:
                                            cookie_manager.manager.update_cookie(account_id, refreshed_cookies, save_to_db=False)
                                        log_with_user('info', f"已更新刷新后的Cookie到cookie_manager: {account_id}", current_user)
                            else:
                                log_with_user('warning', f"Cookie刷新失败或跳过: {account_id}", current_user)
                        except Exception as refresh_e:
                            log_with_user('error', f"刷新Cookie时出错: {account_id}, 错误: {str(refresh_e)}", current_user)
                            import traceback
                            logger.error(traceback.format_exc())
                    
                    # 在后台线程中运行异步任务
                    # 由于run_login是在线程中运行的，需要创建新的事件循环
                    def run_async_refresh():
                        try:
                            import asyncio
                            # 创建新的事件循环
                            new_loop = asyncio.new_event_loop()
                            asyncio.set_event_loop(new_loop)
                            try:
                                new_loop.run_until_complete(refresh_cookies_task())
                            finally:
                                new_loop.close()
                        except Exception as e:
                            log_with_user('error', f"运行异步刷新任务失败: {account_id}, 错误: {str(e)}", current_user)
                    
                    # 在后台线程中执行刷新任务
                    refresh_thread = threading.Thread(target=run_async_refresh, daemon=True)
                    refresh_thread.start()
                    
                except Exception as refresh_err:
                    log_with_user('warning', f"调用_refresh_cookies_via_browser失败: {account_id}, 错误: {str(refresh_err)}", current_user)
                    # 刷新失败不影响登录成功
                
                # 更新会话状态
                password_login_sessions[session_id]['status'] = 'success'
                password_login_sessions[session_id]['account_id'] = account_id
                password_login_sessions[session_id]['is_new_account'] = is_new_account
                password_login_sessions[session_id]['cookie_count'] = len(cookies_dict)
                # 更新风控日志状态
                _update_session_risk_log(session_id, 'success', processing_result='Cookie刷新成功')

                # 发送登录成功通知（使用模板系统）
                try:
                    from utils.slider_patch import send_notification
                    from db_manager import db_manager

                    # 根据模式选择不同模板
                    is_refresh_mode = password_login_sessions[session_id].get('refresh_mode')
                    template_type = 'cookie_refresh_success' if is_refresh_mode else 'password_login_success'

                    # 获取模板
                    template_data = db_manager.get_notification_template(template_type)
                    if template_data and template_data.get('template'):
                        template = template_data['template']
                    else:
                        if is_refresh_mode:
                            template = '''✅ 刷新Cookie成功

账号: {account_id}
时间: {time}
Cookie数量: {cookie_count}

账号已可正常使用。'''
                        else:
                            template = '''✅ 密码登录成功

账号: {account_id}
时间: {time}
Cookie数量: {cookie_count}

账号Cookie已更新，正在重启服务...'''

                    # 格式化模板
                    notification_message = template.replace('{account_id}', account_id)
                    notification_message = notification_message.replace('{time}', time.strftime('%Y-%m-%d %H:%M:%S'))
                    notification_message = notification_message.replace('{cookie_count}', str(len(cookies_dict)))

                    login_type = "刷新Cookie" if is_refresh_mode else "密码登录"
                    notification_title = f"🎉 {login_type}成功"

                    send_notification(account_id, notification_title, notification_message, "success")
                    log_with_user('info', f"已发送{login_type}成功通知: {account_id}", current_user)
                except Exception as notify_err:
                    log_with_user('warning', f"发送登录成功通知失败: {account_id}, 错误: {str(notify_err)}", current_user)
                
            except Exception as e:
                error_msg = str(e)
                password_login_sessions[session_id]['status'] = 'failed'
                password_login_sessions[session_id]['error'] = error_msg
                log_with_user('error', f"账号密码登录失败: {account_id}, 错误: {error_msg}", current_user)
                logger.info(f"会话 {session_id} 状态已更新为 failed，错误消息: {error_msg}")  # 添加日志确认状态更新
                # 更新风控日志状态
                _update_session_risk_log(session_id, 'failed', error_message=error_msg[:200])
                import traceback
                logger.error(traceback.format_exc())
            finally:
                # 清理实例（释放并发槽位）
                try:
                    from utils.xianyu_slider_stealth import concurrency_manager
                    concurrency_manager.unregister_instance(account_id)
                    log_with_user('debug', f"已释放并发槽位: {account_id}", current_user)
                except Exception as cleanup_e:
                    log_with_user('warning', f"清理实例时出错: {str(cleanup_e)}", current_user)
        
        # 在后台线程中执行登录
        login_thread = threading.Thread(target=run_login, daemon=True)
        login_thread.start()
        
    except Exception as e:
        password_login_sessions[session_id]['status'] = 'failed'
        password_login_sessions[session_id]['error'] = str(e)
        log_with_user('error', f"执行账号密码登录任务异常: {str(e)}", current_user)
        _update_session_risk_log(session_id, 'failed', error_message=str(e)[:200])
        import traceback
        logger.error(traceback.format_exc())


@app.post("/password-login")
async def password_login(
    request: Dict[str, Any],
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """账号密码登录接口（异步，支持人脸认证）"""
    try:
        account_id = request.get('account_id')
        account = request.get('account')
        password = request.get('password')
        # 检查前端是否明确指定了 show_browser 参数
        show_browser_specified = 'show_browser' in request
        show_browser = request.get('show_browser', False)
        slider_mode = str(request.get('slider_mode', 'auto') or 'auto').strip().lower()
        if slider_mode not in {'auto', 'manual'}:
            slider_mode = 'auto'
        refresh_mode = request.get('refresh_mode', False)  # 刷新模式：从数据库读取账密
        risk_log_id = None

        user_id = current_user['user_id']

        # 刷新模式：从数据库读取已保存的账号密码
        if refresh_mode and account_id:
            cookie_info = db_manager.get_cookie_details(account_id)
            if not cookie_info:
                return {'success': False, 'message': f'未找到账号: {account_id}'}

            # 验证账号归属
            if cookie_info.get('user_id') != user_id:
                return {'success': False, 'message': '无权操作此账号'}

            account = cookie_info.get('username')
            password = cookie_info.get('password')

            if not account or not password:
                return {'success': False, 'message': '该账号未配置用户名和密码，无法刷新Cookie'}

            # 获取 show_browser 设置（只有当前端没有明确指定时，才使用数据库配置）
            if not show_browser_specified:
                show_browser = cookie_info.get('show_browser', False)

            log_with_user('info', f"刷新Cookie模式: {account_id}, 用户名: {account}, show_browser: {show_browser}, slider_mode: {slider_mode}", current_user)

            # 记录手动刷新Cookie到风控日志
            try:
                risk_log_id = db_manager.add_risk_control_log(
                    cookie_id=account_id,
                    event_type='cookie_refresh',
                    event_description=f"手动触发Cookie刷新（账密登录方式）",
                    processing_status='processing'
                )
            except Exception as log_e:
                risk_log_id = None
                logger.error(f"记录风控日志失败: {log_e}")

        if not account_id or not account or not password:
            return {'success': False, 'message': '账号ID、登录账号和密码不能为空'}

        if slider_mode == 'manual' and not show_browser:
            show_browser = True
            log_with_user('info', f"手动滑块模式已自动开启可视浏览器: {account_id}", current_user)

        log_with_user('info', f"开始账号密码登录: {account_id}, 账号: {account}, slider_mode: {slider_mode}", current_user)
        
        # 生成会话ID
        import secrets
        session_id = secrets.token_urlsafe(16)
        
        user_id = current_user['user_id']
        
        # 创建登录会话
        password_login_sessions[session_id] = {
            'account_id': account_id,
            'account': account,
            'show_browser': show_browser,
            'slider_mode': slider_mode,
            'refresh_mode': refresh_mode,  # 保存刷新模式标志
            'risk_control_log_id': risk_log_id if refresh_mode else None,  # 风控日志ID
            'status': 'processing',
            'verification_url': None,
            'screenshot_path': None,
            'qr_code_url': None,
            'slider_instance': None,
            'task': None,
            'timestamp': time.time(),
            'user_id': user_id
        }
        
        # 启动后台登录任务
        task = asyncio.create_task(_execute_password_login(
            session_id, account_id, account, password, show_browser, slider_mode, user_id, current_user
        ))
        password_login_sessions[session_id]['task'] = task
        
        return {
            'success': True,
            'session_id': session_id,
            'status': 'processing',
            'message': '登录任务已启动，请等待...'
        }
        
    except Exception as e:
        log_with_user('error', f"账号密码登录异常: {str(e)}", current_user)
        import traceback
        logger.error(traceback.format_exc())
        return {'success': False, 'message': f'登录失败: {str(e)}'}


@app.get("/password-login/check/{session_id}")
async def check_password_login_status(
    session_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """检查账号密码登录状态"""
    try:
        # 清理过期会话（超过1小时）
        current_time = time.time()
        expired_sessions = [
            sid for sid, session in password_login_sessions.items()
            if current_time - session['timestamp'] > 3600
        ]
        for sid in expired_sessions:
            if sid in password_login_sessions:
                del password_login_sessions[sid]
        
        if session_id not in password_login_sessions:
            return {'status': 'not_found', 'message': '会话不存在或已过期'}
        
        session = password_login_sessions[session_id]
        
        # 检查用户权限
        if session['user_id'] != current_user['user_id']:
            return {'status': 'forbidden', 'message': '无权限访问该会话'}
        
        status = session['status']
        
        if status == 'verification_required':
            # 需要人脸认证
            screenshot_path = session.get('screenshot_path')
            verification_url = session.get('verification_url')
            return {
                'status': 'verification_required',
                'verification_url': verification_url,
                'screenshot_path': screenshot_path,
                'qr_code_url': session.get('qr_code_url'),  # 保留兼容性
                'message': '需要人脸验证，请查看验证截图' if screenshot_path else '需要人脸验证，请点击验证链接'
            }
        elif status == 'success':
            # 登录成功
            # 删除截图（如果存在）
            screenshot_path = session.get('screenshot_path')
            if screenshot_path:
                try:
                    from utils.image_utils import image_manager
                    if image_manager.delete_image(screenshot_path):
                        log_with_user('info', f"验证成功后已删除截图: {screenshot_path}", current_user)
                    else:
                        log_with_user('warning', f"删除截图失败: {screenshot_path}", current_user)
                except Exception as e:
                    log_with_user('error', f"删除截图时出错: {str(e)}", current_user)
            
            result = {
                'status': 'success',
                'message': f'账号 {session["account_id"]} 登录成功',
                'account_id': session['account_id'],
                'is_new_account': session.get('is_new_account', False),
                'cookie_count': session.get('cookie_count', 0)
            }
            # 清理会话
            del password_login_sessions[session_id]
            return result
        elif status == 'failed':
            # 登录失败
            # 删除截图（如果存在）
            screenshot_path = session.get('screenshot_path')
            if screenshot_path:
                try:
                    from utils.image_utils import image_manager
                    if image_manager.delete_image(screenshot_path):
                        log_with_user('info', f"验证失败后已删除截图: {screenshot_path}", current_user)
                    else:
                        log_with_user('warning', f"删除截图失败: {screenshot_path}", current_user)
                except Exception as e:
                    log_with_user('error', f"删除截图时出错: {str(e)}", current_user)
            
            error_msg = session.get('error', '登录失败')
            log_with_user('info', f"返回登录失败状态: {session_id}, 错误消息: {error_msg}", current_user)  # 添加日志
            result = {
                'status': 'failed',
                'message': error_msg,
                'error': error_msg  # 也包含error字段，确保前端能获取到
            }
            # 清理会话
            del password_login_sessions[session_id]
            return result
        else:
            # 处理中
            return {
                'status': 'processing',
                'message': '登录处理中，请稍候...'
            }
        
    except Exception as e:
        log_with_user('error', f"检查账号密码登录状态异常: {str(e)}", current_user)
        return {'status': 'error', 'message': str(e)}


# ========================= 人脸验证截图相关接口 =========================

@app.get("/face-verification/screenshot/{account_id}")
async def get_account_face_verification_screenshot(
    account_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """获取指定账号的人脸验证截图"""
    try:
        import glob
        from datetime import datetime
        
        # 检查账号是否属于当前用户
        user_id = current_user['user_id']
        username = current_user['username']
        
        # 如果是管理员，允许访问所有账号
        is_admin = username == 'admin'
        
        if not is_admin:
            cookie_info = db_manager.get_cookie_details(account_id)
            if not cookie_info:
                log_with_user('warning', f"账号 {account_id} 不存在", current_user)
                return {
                    'success': False,
                    'message': '账号不存在'
                }
            
            cookie_user_id = cookie_info.get('user_id')
            if cookie_user_id != user_id:
                log_with_user('warning', f"用户 {user_id} 尝试访问账号 {account_id}（归属用户: {cookie_user_id}）", current_user)
                return {
                    'success': False,
                    'message': '无权访问该账号'
                }
        
        # 获取该账号的验证截图
        screenshots_dir = os.path.join(static_dir, 'uploads', 'images')
        pattern = os.path.join(screenshots_dir, f'face_verify_{account_id}_*.jpg')
        screenshot_files = glob.glob(pattern)
        
        log_with_user('debug', f"查找截图: {pattern}, 找到 {len(screenshot_files)} 个文件", current_user)
        
        if not screenshot_files:
            log_with_user('warning', f"账号 {account_id} 没有找到验证截图", current_user)
            return {
                'success': False,
                'message': '未找到验证截图'
            }
        
        # 获取最新的截图
        latest_file = max(screenshot_files, key=os.path.getmtime)
        filename = os.path.basename(latest_file)
        stat = os.stat(latest_file)
        
        screenshot_info = {
            'filename': filename,
            'account_id': account_id,
            'path': f'/static/uploads/images/{filename}',
            'size': stat.st_size,
            'created_time': stat.st_ctime,
            'created_time_str': datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S')
        }
        
        log_with_user('info', f"获取账号 {account_id} 的验证截图", current_user)
        
        return {
            'success': True,
            'screenshot': screenshot_info
        }
        
    except Exception as e:
        log_with_user('error', f"获取验证截图失败: {str(e)}", current_user)
        return {
            'success': False,
            'message': str(e)
        }


@app.delete("/face-verification/screenshot/{account_id}")
async def delete_account_face_verification_screenshot(
    account_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """删除指定账号的人脸验证截图"""
    try:
        import glob
        
        # 检查账号是否属于当前用户
        user_id = current_user['user_id']
        cookie_info = db_manager.get_cookie_details(account_id)
        if not cookie_info or cookie_info.get('user_id') != user_id:
            return {
                'success': False,
                'message': '无权访问该账号'
            }
        
        # 删除该账号的所有验证截图
        screenshots_dir = os.path.join(static_dir, 'uploads', 'images')
        pattern = os.path.join(screenshots_dir, f'face_verify_{account_id}_*.jpg')
        screenshot_files = glob.glob(pattern)
        
        deleted_count = 0
        for file_path in screenshot_files:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
                    deleted_count += 1
                    log_with_user('info', f"删除账号 {account_id} 的验证截图: {os.path.basename(file_path)}", current_user)
            except Exception as e:
                log_with_user('error', f"删除截图失败 {file_path}: {str(e)}", current_user)
        
        return {
            'success': True,
            'message': f'已删除 {deleted_count} 个验证截图',
            'deleted_count': deleted_count
        }
        
    except Exception as e:
        log_with_user('error', f"删除验证截图失败: {str(e)}", current_user)
        return {
            'success': False,
            'message': str(e)
        }


# ========================= 扫码登录相关接口 =========================

@app.post("/qr-login/generate")
async def generate_qr_code(current_user: Dict[str, Any] = Depends(get_current_user)):
    """生成扫码登录二维码"""
    try:
        log_with_user('info', "请求生成扫码登录二维码", current_user)

        result = await qr_login_manager.generate_qr_code()

        if result['success']:
            log_with_user('info', f"扫码登录二维码生成成功: {result['session_id']}", current_user)
        else:
            log_with_user('warning', f"扫码登录二维码生成失败: {result.get('message', '未知错误')}", current_user)

        return result

    except Exception as e:
        log_with_user('error', f"生成扫码登录二维码异常: {str(e)}", current_user)
        return {'success': False, 'message': f'生成二维码失败: {str(e)}'}


@app.get("/qr-login/check/{session_id}")
async def check_qr_code_status(session_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """检查扫码登录状态"""
    try:
        # 清理过期记录
        cleanup_qr_check_records()

        # 检查是否已经处理过
        if session_id in qr_check_processed:
            record = qr_check_processed[session_id]
            if record['processed']:
                log_with_user('debug', f"扫码登录session {session_id} 已处理过，直接返回", current_user)
                # 返回简单的成功状态，避免重复处理
                return {'status': 'already_processed', 'message': '该会话已处理完成'}

        # 获取该session的锁
        session_lock = qr_check_locks[session_id]

        # 使用非阻塞方式尝试获取锁
        if session_lock.locked():
            log_with_user('debug', f"扫码登录session {session_id} 正在被其他请求处理，跳过", current_user)
            return {'status': 'processing', 'message': '正在处理中，请稍候...'}

        async with session_lock:
            # 再次检查是否已处理（双重检查）
            if session_id in qr_check_processed and qr_check_processed[session_id]['processed']:
                log_with_user('debug', f"扫码登录session {session_id} 在获取锁后发现已处理，直接返回", current_user)
                return {'status': 'already_processed', 'message': '该会话已处理完成'}

            # 清理过期会话
            qr_login_manager.cleanup_expired_sessions()

            # 获取会话状态
            status_info = qr_login_manager.get_session_status(session_id)
            log_with_user('info', f"获取会话状态1111111: {status_info}", current_user)
            if status_info['status'] == 'success':
                log_with_user('info', f"获取会话状态22222222: {status_info}", current_user)
                # 登录成功，处理Cookie（现在包含获取真实cookie的逻辑）
                cookies_info = qr_login_manager.get_session_cookies(session_id)
                log_with_user('info', f"获取会话Cookie: {cookies_info}", current_user)
                if cookies_info:
                    account_info = await process_qr_login_cookies(
                        cookies_info['cookies'],
                        cookies_info['unb'],
                        current_user
                    )
                    status_info['account_info'] = account_info

                    log_with_user('info', f"扫码登录处理完成: {session_id}, 账号: {account_info.get('account_id', 'unknown')}", current_user)

                    # 标记该session已处理
                    qr_check_processed[session_id] = {
                        'processed': True,
                        'timestamp': time.time()
                    }

            return status_info

    except Exception as e:
        log_with_user('error', f"检查扫码登录状态异常: {str(e)}", current_user)
        return {'status': 'error', 'message': str(e)}


async def process_qr_login_cookies(cookies: str, unb: str, current_user: Dict[str, Any]) -> Dict[str, Any]:
    """处理扫码登录获取的Cookie - 先获取真实cookie再保存到数据库"""
    try:
        user_id = current_user['user_id']

        # 检查是否已存在相同unb的账号
        existing_cookies = db_manager.get_all_cookies(user_id)
        existing_account_id = None
        previous_cookie_value = None

        for account_id, cookie_value in existing_cookies.items():
            try:
                # 解析现有Cookie中的unb
                existing_cookie_dict = trans_cookies(cookie_value)
                if existing_cookie_dict.get('unb') == unb:
                    existing_account_id = account_id
                    previous_cookie_value = cookie_value
                    break
            except:
                continue

        # 确定账号ID
        if existing_account_id:
            account_id = existing_account_id
            is_new_account = False
            log_with_user('info', f"扫码登录找到现有账号: {account_id}, UNB: {unb}", current_user)
        else:
            # 创建新账号，使用unb作为账号ID
            account_id = unb

            # 确保账号ID唯一
            counter = 1
            original_account_id = account_id
            while account_id in existing_cookies:
                account_id = f"{original_account_id}_{counter}"
                counter += 1

            is_new_account = True
            log_with_user('info', f"扫码登录准备创建新账号: {account_id}, UNB: {unb}", current_user)

        # 第一步：使用扫码cookie获取真实cookie
        log_with_user('info', f"开始使用扫码cookie获取真实cookie: {account_id}", current_user)

        # 记录扫码登录到风控日志
        risk_log_id = None
        try:
            risk_log_id = db_manager.add_risk_control_log(
                cookie_id=account_id,
                event_type='cookie_refresh',
                event_description=f"扫码登录获取真实Cookie（{'新账号' if is_new_account else '已有账号'}）",
                processing_status='processing'
            )
        except Exception as log_e:
            logger.error(f"记录风控日志失败: {log_e}")

        try:
            # 创建一个临时的XianyuLive实例来执行cookie刷新
            from XianyuAutoAsync import XianyuLive

            # 使用扫码登录的cookie创建临时实例
            temp_instance = XianyuLive(
                cookies_str=cookies,
                cookie_id=account_id,
                user_id=user_id
            )

            # 执行cookie刷新获取真实cookie
            refresh_success = await temp_instance.refresh_cookies_from_qr_login(
                qr_cookies_str=cookies,
                cookie_id=account_id,
                user_id=user_id
            )

            if refresh_success:
                log_with_user('info', f"扫码登录真实cookie获取成功: {account_id}", current_user)

                # 从数据库获取刚刚保存的真实cookie
                updated_cookie_info = db_manager.get_cookie_by_id(account_id)
                if updated_cookie_info:
                    real_cookies = updated_cookie_info['cookies_str']
                    log_with_user('info', f"已获取真实cookie，长度: {len(real_cookies)}", current_user)

                    token_prewarmed = False
                    task_restarted = False
                    warning_message = None
                    final_cookies = temp_instance.cookies_str or real_cookies

                    try:
                        log_with_user('info', f"开始预热扫码登录Token: {account_id}", current_user)
                        prewarmed_token = await temp_instance.refresh_token()
                        final_cookies = temp_instance.cookies_str or real_cookies

                        if prewarmed_token:
                            XianyuLive.cache_qr_prewarmed_token(account_id, prewarmed_token)
                            token_prewarmed = True
                            log_with_user('info', f"扫码登录Token预热成功: {account_id}", current_user)
                        else:
                            warning_message = "真实Cookie已获取，但首次Token初始化失败，未切换到新的账号任务"
                            log_with_user('warning', f"{warning_message}: {account_id}", current_user)
                    except Exception as token_e:
                        final_cookies = temp_instance.cookies_str or real_cookies
                        warning_message = f"真实Cookie已获取，但首次Token初始化异常，未切换到新的账号任务: {str(token_e)}"
                        log_with_user('warning', f"{warning_message}: {account_id}", current_user)

                    if token_prewarmed:
                        try:
                            if cookie_manager.manager:
                                if is_new_account:
                                    cookie_manager.manager.add_cookie(account_id, final_cookies, user_id=user_id)
                                    log_with_user('info', f"已将真实cookie添加到cookie_manager: {account_id}", current_user)
                                else:
                                    # refresh_cookies_from_qr_login 已经保存到数据库了，这里不需要再保存
                                    cookie_manager.manager.update_cookie(account_id, final_cookies, save_to_db=False)
                                    log_with_user('info', f"已更新cookie_manager中的真实cookie: {account_id}", current_user)
                                task_restarted = True
                            else:
                                warning_message = "真实Cookie和Token已获取，但任务管理器未初始化，未启动账号任务"
                                log_with_user('warning', f"{warning_message}: {account_id}", current_user)
                        except Exception as task_switch_e:
                            XianyuLive.clear_qr_prewarmed_token(account_id)
                            warning_message = f"真实Cookie和Token已获取，但切换账号任务失败: {str(task_switch_e)}"
                            log_with_user('warning', f"{warning_message}: {account_id}", current_user)

                    if not task_restarted:
                        if token_prewarmed:
                            XianyuLive.clear_qr_prewarmed_token(account_id)
                        if not warning_message:
                            warning_message = "真实Cookie和Token已获取，但任务管理器未初始化，未启动账号任务"
                            log_with_user('warning', f"{warning_message}: {account_id}", current_user)
                        if is_new_account:
                            db_manager.delete_cookie(account_id)
                            log_with_user('warning', f"扫码登录未完成切换，已删除临时创建的新账号记录: {account_id}", current_user)
                        elif previous_cookie_value:
                            db_manager.update_cookie_account_info(account_id, cookie_value=previous_cookie_value)
                            log_with_user('warning', f"扫码登录未完成切换，已回滚现有账号Cookie: {account_id}", current_user)
                        else:
                            log_with_user('warning', f"扫码登录未完成切换，但未找到可回滚的旧Cookie: {account_id}", current_user)

                    # 更新风控日志状态
                    if risk_log_id:
                        try:
                            if token_prewarmed and task_restarted:
                                db_manager.update_risk_control_log(
                                    log_id=risk_log_id,
                                    processing_status='success',
                                    processing_result='扫码登录真实Cookie获取成功，Token预热完成并已启动账号任务'
                                )
                            else:
                                db_manager.update_risk_control_log(
                                    log_id=risk_log_id,
                                    processing_status='failed',
                                    error_message=(warning_message or 'Token预热失败，未启动账号任务')[:200],
                                    processing_result='扫码登录真实Cookie获取成功，但未切换到新任务'
                                )
                        except Exception:
                            pass

                    return {
                        'account_id': account_id,
                        'is_new_account': is_new_account,
                        'real_cookie_refreshed': True,
                        'cookie_length': len(final_cookies),
                        'token_prewarmed': token_prewarmed,
                        'task_restarted': task_restarted,
                        'warning_message': warning_message
                    }
                else:
                    log_with_user('error', f"无法从数据库获取真实cookie: {account_id}", current_user)
                    if risk_log_id:
                        try:
                            db_manager.update_risk_control_log(log_id=risk_log_id, processing_status='failed', error_message='无法从数据库获取真实cookie')
                        except Exception:
                            pass
                    # 降级处理：使用原始扫码cookie
                    return await _fallback_save_qr_cookie(account_id, cookies, user_id, is_new_account, current_user, "无法从数据库获取真实cookie")
            else:
                log_with_user('warning', f"扫码登录真实cookie获取失败: {account_id}", current_user)
                if risk_log_id:
                    try:
                        db_manager.update_risk_control_log(log_id=risk_log_id, processing_status='failed', error_message='真实cookie获取失败')
                    except Exception:
                        pass
                # 降级处理：使用原始扫码cookie
                return await _fallback_save_qr_cookie(account_id, cookies, user_id, is_new_account, current_user, "真实cookie获取失败")

        except Exception as refresh_e:
            log_with_user('error', f"扫码登录真实cookie获取异常: {str(refresh_e)}", current_user)
            if risk_log_id:
                try:
                    db_manager.update_risk_control_log(log_id=risk_log_id, processing_status='failed', error_message=str(refresh_e)[:200])
                except Exception:
                    pass
            # 降级处理：使用原始扫码cookie
            return await _fallback_save_qr_cookie(account_id, cookies, user_id, is_new_account, current_user, f"获取真实cookie异常: {str(refresh_e)}")

    except Exception as e:
        log_with_user('error', f"处理扫码登录Cookie失败: {str(e)}", current_user)
        raise e


async def _fallback_save_qr_cookie(account_id: str, cookies: str, user_id: int, is_new_account: bool, current_user: Dict[str, Any], error_reason: str) -> Dict[str, Any]:
    """降级处理：当无法获取真实cookie时，保存原始扫码cookie"""
    try:
        log_with_user('warning', f"降级处理 - 保存原始扫码cookie: {account_id}, 原因: {error_reason}", current_user)

        # 保存原始扫码cookie到数据库
        if is_new_account:
            db_manager.save_cookie(account_id, cookies, user_id)
            log_with_user('info', f"降级处理 - 新账号原始cookie已保存: {account_id}", current_user)
        else:
            # 现有账号使用 update_cookie_account_info 避免覆盖其他字段
            db_manager.update_cookie_account_info(account_id, cookie_value=cookies)
            log_with_user('info', f"降级处理 - 现有账号原始cookie已更新: {account_id}", current_user)

        # 添加到或更新cookie_manager
        if cookie_manager.manager:
            if is_new_account:
                cookie_manager.manager.add_cookie(account_id, cookies)
                log_with_user('info', f"降级处理 - 已将原始cookie添加到cookie_manager: {account_id}", current_user)
            else:
                # update_cookie_account_info 已经保存到数据库了，这里不需要再保存
                cookie_manager.manager.update_cookie(account_id, cookies, save_to_db=False)
                log_with_user('info', f"降级处理 - 已更新cookie_manager中的原始cookie: {account_id}", current_user)

        return {
            'account_id': account_id,
            'is_new_account': is_new_account,
            'real_cookie_refreshed': False,
            'fallback_reason': error_reason,
            'cookie_length': len(cookies)
        }

    except Exception as fallback_e:
        log_with_user('error', f"降级处理失败: {str(fallback_e)}", current_user)
        raise fallback_e


@app.post("/qr-login/refresh-cookies")
async def refresh_cookies_from_qr_login(
    request: Dict[str, Any],
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """使用扫码登录获取的cookie访问指定界面获取真实cookie并存入数据库"""
    try:
        qr_cookies = request.get('qr_cookies')
        cookie_id = request.get('cookie_id')

        if not qr_cookies:
            return {'success': False, 'message': '缺少扫码登录cookie'}

        if not cookie_id:
            return {'success': False, 'message': '缺少cookie_id'}

        log_with_user('info', f"开始使用扫码cookie刷新真实cookie: {cookie_id}", current_user)

        # 记录扫码刷新Cookie到风控日志
        risk_log_id = None
        try:
            risk_log_id = db_manager.add_risk_control_log(
                cookie_id=cookie_id,
                event_type='cookie_refresh',
                event_description=f"手动触发Cookie刷新（扫码登录方式）",
                processing_status='processing'
            )
        except Exception as log_e:
            logger.error(f"记录风控日志失败: {log_e}")

        # 创建一个临时的XianyuLive实例来执行cookie刷新
        from XianyuAutoAsync import XianyuLive

        # 使用扫码登录的cookie创建临时实例
        temp_instance = XianyuLive(
            cookies_str=qr_cookies,
            cookie_id=cookie_id,
            user_id=current_user['user_id']
        )

        # 执行cookie刷新
        success = await temp_instance.refresh_cookies_from_qr_login(
            qr_cookies_str=qr_cookies,
            cookie_id=cookie_id,
            user_id=current_user['user_id']
        )

        if success:
            log_with_user('info', f"扫码cookie刷新成功: {cookie_id}", current_user)

            # 更新风控日志状态
            if risk_log_id:
                try:
                    db_manager.update_risk_control_log(log_id=risk_log_id, processing_status='success', processing_result='扫码Cookie刷新成功')
                except Exception:
                    pass

            # 如果cookie_manager存在，更新其中的cookie
            if cookie_manager.manager:
                # 从数据库获取更新后的cookie
                updated_cookie_info = db_manager.get_cookie_by_id(cookie_id)
                if updated_cookie_info:
                    # refresh_cookies_from_qr_login 已经保存到数据库了，这里不需要再保存
                    cookie_manager.manager.update_cookie(cookie_id, updated_cookie_info['cookies_str'], save_to_db=False)
                    log_with_user('info', f"已更新cookie_manager中的cookie: {cookie_id}", current_user)

            return {
                'success': True,
                'message': '真实cookie获取并保存成功',
                'cookie_id': cookie_id
            }
        else:
            log_with_user('error', f"扫码cookie刷新失败: {cookie_id}", current_user)
            # 更新风控日志状态
            if risk_log_id:
                try:
                    db_manager.update_risk_control_log(log_id=risk_log_id, processing_status='failed', error_message='获取真实cookie失败')
                except Exception:
                    pass
            return {'success': False, 'message': '获取真实cookie失败'}

    except Exception as e:
        log_with_user('error', f"扫码cookie刷新异常: {str(e)}", current_user)
        # 更新风控日志状态
        if risk_log_id:
            try:
                db_manager.update_risk_control_log(log_id=risk_log_id, processing_status='failed', error_message=str(e)[:200])
            except Exception:
                pass
        return {'success': False, 'message': f'刷新cookie失败: {str(e)}'}


@app.post("/qr-login/reset-cooldown/{cookie_id}")
async def reset_qr_cookie_refresh_cooldown(
    cookie_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """重置指定账号的扫码登录Cookie刷新冷却时间"""
    try:
        log_with_user('info', f"重置扫码登录Cookie刷新冷却时间: {cookie_id}", current_user)

        # 检查cookie是否存在
        cookie_info = db_manager.get_cookie_by_id(cookie_id)
        if not cookie_info:
            return {'success': False, 'message': '账号不存在'}

        # 如果cookie_manager中有对应的实例，直接重置
        if cookie_manager.manager and cookie_id in cookie_manager.manager.instances:
            instance = cookie_manager.manager.instances[cookie_id]
            remaining_time_before = instance.get_qr_cookie_refresh_remaining_time()
            instance.reset_qr_cookie_refresh_flag()

            log_with_user('info', f"已重置账号 {cookie_id} 的扫码登录冷却时间，原剩余时间: {remaining_time_before}秒", current_user)

            return {
                'success': True,
                'message': '扫码登录Cookie刷新冷却时间已重置',
                'cookie_id': cookie_id,
                'previous_remaining_time': remaining_time_before
            }
        else:
            # 如果没有活跃实例，返回成功（因为没有冷却时间需要重置）
            log_with_user('info', f"账号 {cookie_id} 没有活跃实例，无需重置冷却时间", current_user)
            return {
                'success': True,
                'message': '账号没有活跃实例，无需重置冷却时间',
                'cookie_id': cookie_id
            }

    except Exception as e:
        log_with_user('error', f"重置扫码登录冷却时间异常: {str(e)}", current_user)
        return {'success': False, 'message': f'重置冷却时间失败: {str(e)}'}


@app.get("/qr-login/cooldown-status/{cookie_id}")
async def get_qr_cookie_refresh_cooldown_status(
    cookie_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """获取指定账号的扫码登录Cookie刷新冷却状态"""
    try:
        # 检查cookie是否存在
        cookie_info = db_manager.get_cookie_by_id(cookie_id)
        if not cookie_info:
            return {'success': False, 'message': '账号不存在'}

        # 如果cookie_manager中有对应的实例，获取冷却状态
        if cookie_manager.manager and cookie_id in cookie_manager.manager.instances:
            instance = cookie_manager.manager.instances[cookie_id]
            remaining_time = instance.get_qr_cookie_refresh_remaining_time()
            cooldown_duration = instance.qr_cookie_refresh_cooldown
            last_refresh_time = instance.last_qr_cookie_refresh_time

            return {
                'success': True,
                'cookie_id': cookie_id,
                'remaining_time': remaining_time,
                'cooldown_duration': cooldown_duration,
                'last_refresh_time': last_refresh_time,
                'is_in_cooldown': remaining_time > 0,
                'remaining_minutes': remaining_time // 60,
                'remaining_seconds': remaining_time % 60
            }
        else:
            return {
                'success': True,
                'cookie_id': cookie_id,
                'remaining_time': 0,
                'cooldown_duration': 600,  # 默认10分钟
                'last_refresh_time': 0,
                'is_in_cooldown': False,
                'message': '账号没有活跃实例'
            }

    except Exception as e:
        log_with_user('error', f"获取扫码登录冷却状态异常: {str(e)}", current_user)
        return {'success': False, 'message': f'获取冷却状态失败: {str(e)}'}


@app.put('/cookies/{cid}/status')
def update_cookie_status(cid: str, status_data: CookieStatusIn, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新账号的启用/禁用状态"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail='CookieManager 未就绪')
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        cookie_manager.manager.update_cookie_status(cid, status_data.enabled)
        return {'msg': 'status updated', 'enabled': status_data.enabled}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ------------------------- 默认回复管理接口 -------------------------

@app.get('/default-replies/{cid}')
def get_default_reply(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取指定账号的默认回复设置"""
    from db_manager import db_manager
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限访问该Cookie")

        result = db_manager.get_default_reply(cid)
        if result is None:
            # 如果没有设置，返回默认值
            return {'enabled': False, 'reply_content': '', 'reply_once': False}
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put('/default-replies/{cid}')
def update_default_reply(cid: str, reply_data: DefaultReplyIn, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新指定账号的默认回复设置"""
    from db_manager import db_manager
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        db_manager.save_default_reply(cid, reply_data.enabled, reply_data.reply_content, reply_data.reply_once)
        return {'msg': 'default reply updated', 'enabled': reply_data.enabled, 'reply_once': reply_data.reply_once}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get('/default-replies')
def get_all_default_replies(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取当前用户所有账号的默认回复设置"""
    from db_manager import db_manager
    try:
        # 只返回当前用户的默认回复设置
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)

        all_replies = db_manager.get_all_default_replies()
        # 过滤只属于当前用户的回复设置
        user_replies = {cid: reply for cid, reply in all_replies.items() if cid in user_cookies}
        return user_replies
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete('/default-replies/{cid}')
def delete_default_reply(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """删除指定账号的默认回复设置"""
    from db_manager import db_manager
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        success = db_manager.delete_default_reply(cid)
        if success:
            return {'msg': 'default reply deleted'}
        else:
            raise HTTPException(status_code=400, detail='删除失败')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post('/default-replies/{cid}/clear-records')
def clear_default_reply_records(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """清空指定账号的默认回复记录"""
    from db_manager import db_manager
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        db_manager.clear_default_reply_records(cid)
        return {'msg': 'default reply records cleared'}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ------------------------- 通知渠道管理接口 -------------------------

@app.get('/notification-channels')
def get_notification_channels(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取所有通知渠道"""
    from db_manager import db_manager
    try:
        user_id = current_user['user_id']
        return db_manager.get_notification_channels(user_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post('/notification-channels')
def create_notification_channel(channel_data: NotificationChannelIn, current_user: Dict[str, Any] = Depends(get_current_user)):
    """创建通知渠道"""
    from db_manager import db_manager
    try:
        user_id = current_user['user_id']
        channel_id = db_manager.create_notification_channel(
            channel_data.name,
            channel_data.type,
            channel_data.config,
            user_id
        )
        return {'msg': 'notification channel created', 'id': channel_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get('/notification-channels/{channel_id}')
def get_notification_channel(channel_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取指定通知渠道"""
    from db_manager import db_manager
    try:
        user_id = current_user['user_id']
        channel = db_manager.get_notification_channel(channel_id, user_id=user_id)
        if not channel:
            raise HTTPException(status_code=404, detail='通知渠道不存在')
        return channel
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put('/notification-channels/{channel_id}')
def update_notification_channel(channel_id: int, channel_data: NotificationChannelUpdate, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新通知渠道"""
    from db_manager import db_manager
    try:
        user_id = current_user['user_id']
        success = db_manager.update_notification_channel(
            channel_id,
            channel_data.name,
            channel_data.config,
            channel_data.enabled,
            user_id=user_id
        )
        if success:
            return {'msg': 'notification channel updated'}
        else:
            raise HTTPException(status_code=404, detail='通知渠道不存在')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.delete('/notification-channels/{channel_id}')
def delete_notification_channel(channel_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    """删除通知渠道"""
    from db_manager import db_manager
    try:
        user_id = current_user['user_id']
        success = db_manager.delete_notification_channel(channel_id, user_id=user_id)
        if success:
            return {'msg': 'notification channel deleted'}
        else:
            raise HTTPException(status_code=404, detail='通知渠道不存在')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ------------------------- 消息通知配置接口 -------------------------

@app.get('/message-notifications')
def get_all_message_notifications(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取当前用户所有账号的消息通知配置"""
    from db_manager import db_manager
    try:
        # 只返回当前用户的消息通知配置
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)

        all_notifications = db_manager.get_all_message_notifications()
        # 过滤只属于当前用户的通知配置
        user_notifications = {cid: notifications for cid, notifications in all_notifications.items() if cid in user_cookies}
        return user_notifications
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get('/message-notifications/{cid}')
def get_account_notifications(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取指定账号的消息通知配置"""
    from db_manager import db_manager
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限访问该Cookie")

        return db_manager.get_account_notifications(cid)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post('/message-notifications/{cid}')
def set_message_notification(cid: str, notification_data: MessageNotificationIn, current_user: Dict[str, Any] = Depends(get_current_user)):
    """设置账号的消息通知"""
    from db_manager import db_manager
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        # 检查通知渠道是否存在
        channel = db_manager.get_notification_channel(notification_data.channel_id, user_id=user_id)
        if not channel:
            raise HTTPException(status_code=404, detail='通知渠道不存在')

        success = db_manager.set_message_notification(cid, notification_data.channel_id, notification_data.enabled)
        if success:
            return {'msg': 'message notification set'}
        else:
            raise HTTPException(status_code=400, detail='设置失败')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete('/message-notifications/account/{cid}')
def delete_account_notifications(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """删除账号的所有消息通知配置"""
    from db_manager import db_manager
    try:
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)
        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        success = db_manager.delete_account_notifications(cid, user_id=user_id)
        if success:
            return {'msg': 'account notifications deleted'}
        else:
            raise HTTPException(status_code=404, detail='账号通知配置不存在')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete('/message-notifications/{notification_id}')
def delete_message_notification(notification_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    """删除消息通知配置"""
    from db_manager import db_manager
    try:
        user_id = current_user['user_id']
        success = db_manager.delete_message_notification(notification_id, user_id=user_id)
        if success:
            return {'msg': 'message notification deleted'}
        else:
            raise HTTPException(status_code=404, detail='通知配置不存在')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ------------------------- 通知模板接口 -------------------------

@app.get('/notification-event-settings')
def get_all_notification_event_settings(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取当前用户所有账号的通知事件开关配置。"""
    try:
        user_id = int(current_user['user_id'])
        user_cookies = db_manager.get_all_cookies(user_id) or {}
        settings_map: Dict[str, Dict[str, bool]] = {}
        for cookie_id in user_cookies.keys():
            key = build_notification_event_settings_key(cookie_id)
            setting = db_manager.get_user_setting(user_id, key)
            settings_map[str(cookie_id)] = normalize_notification_event_settings(
                setting.get('value') if setting else None
            )

        return {
            "success": True,
            "defaults": NOTIFICATION_EVENT_DEFAULTS,
            "labels": NOTIFICATION_EVENT_LABELS,
            "data": settings_map,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取通知事件配置失败: {str(e)}")


@app.get('/notification-event-settings/{cid}')
def get_notification_event_settings(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取指定账号的通知事件开关配置。"""
    try:
        user_id = int(current_user['user_id'])
        user_cookies = db_manager.get_all_cookies(user_id) or {}
        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权访问该 Cookie")

        key = build_notification_event_settings_key(cid)
        setting = db_manager.get_user_setting(user_id, key)
        normalized = normalize_notification_event_settings(setting.get('value') if setting else None)
        return {
            "success": True,
            "cookie_id": cid,
            "defaults": NOTIFICATION_EVENT_DEFAULTS,
            "labels": NOTIFICATION_EVENT_LABELS,
            "settings": normalized,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取通知事件配置失败: {str(e)}")


@app.put('/notification-event-settings/{cid}')
def update_notification_event_settings(cid: str, payload: Dict[str, Any], current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新指定账号的通知事件开关配置。"""
    try:
        user_id = int(current_user['user_id'])
        user_cookies = db_manager.get_all_cookies(user_id) or {}
        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权操作该 Cookie")

        raw_settings = payload.get('settings') if isinstance(payload, dict) and isinstance(payload.get('settings'), dict) else payload
        normalized = normalize_notification_event_settings(raw_settings)

        key = build_notification_event_settings_key(cid)
        saved = db_manager.set_user_setting(
            user_id=user_id,
            key=key,
            value=json.dumps(normalized, ensure_ascii=False),
            description='账号通知事件开关配置（JSON对象）',
        )
        if not saved:
            raise HTTPException(status_code=500, detail='保存通知事件配置失败')

        try:
            from XianyuAutoAsync import XianyuLive
            XianyuLive.invalidate_notification_event_settings_cache(cookie_id=cid, user_id=user_id)
        except Exception:
            pass

        return {
            "success": True,
            "cookie_id": cid,
            "settings": normalized,
            "message": "通知事件配置已保存",
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新通知事件配置失败: {str(e)}")


@app.get('/notification-templates')
def get_notification_templates(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取所有通知模板"""
    from db_manager import db_manager
    try:
        templates = db_manager.get_all_notification_templates()
        return {'templates': templates}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class TestNotificationIn(BaseModel):
    template_type: str
    template: str


@app.post('/notification-templates/test')
async def test_notification_template(data: TestNotificationIn, current_user: Dict[str, Any] = Depends(get_current_user)):
    """发送测试通知"""
    import time as time_module
    import aiohttp
    from db_manager import db_manager

    try:
        if data.template_type not in ['message', 'token_refresh', 'delivery', 'slider_success', 'face_verify', 'password_login_success', 'cookie_refresh_success']:
            raise HTTPException(status_code=400, detail='无效的模板类型')

        # 获取所有已启用的通知渠道
        channels = db_manager.get_notification_channels(current_user['user_id'])
        logger.info(f"获取到的通知渠道: {channels}")
        enabled_channels = [c for c in channels if c.get('enabled', False)]
        logger.info(f"已启用的通知渠道: {enabled_channels}")

        if not enabled_channels:
            raise HTTPException(status_code=400, detail='没有已启用的通知渠道，请先在「通知渠道」页面配置')

        # 准备测试数据
        test_data = {
            'message': {
                'account_id': '测试账号',
                'buyer_name': '测试买家',
                'buyer_id': '123456789',
                'item_id': '987654321',
                'chat_id': 'test_chat_001',
                'message': '这是一条测试消息',
                'time': time_module.strftime('%Y-%m-%d %H:%M:%S')
            },
            'token_refresh': {
                'account_id': '测试账号',
                'time': time_module.strftime('%Y-%m-%d %H:%M:%S'),
                'error_message': '这是一条测试异常信息',
                'verification_url': 'https://example.com/verify'
            },
            'delivery': {
                'account_id': '测试账号',
                'buyer_name': '测试买家',
                'buyer_id': '234567890',
                'item_id': '876543210',
                'chat_id': 'test_chat_002',
                'result': '测试发货成功',
                'time': time_module.strftime('%Y-%m-%d %H:%M:%S')
            },
            'slider_success': {
                'account_id': '测试账号',
                'time': time_module.strftime('%Y-%m-%d %H:%M:%S')
            },
            'face_verify': {
                'account_id': '测试账号',
                'time': time_module.strftime('%Y-%m-%d %H:%M:%S'),
                'verification_url': 'https://passport.goofish.com/mini_login.htm?example=test',
                'verification_type': '人脸验证'
            },
            'password_login_success': {
                'account_id': '测试账号',
                'time': time_module.strftime('%Y-%m-%d %H:%M:%S'),
                'cookie_count': '30'
            },
            'cookie_refresh_success': {
                'account_id': '测试账号',
                'time': time_module.strftime('%Y-%m-%d %H:%M:%S'),
                'cookie_count': '30'
            }
        }

        # 格式化模板
        template = data.template
        for key, value in test_data.get(data.template_type, {}).items():
            template = template.replace(f'{{{key}}}', str(value))

        # 发送测试通知到所有已启用的渠道
        success_channels = []
        failed_channels = []

        for channel in enabled_channels:
            channel_type = channel.get('type', '')
            channel_name = channel.get('name', channel_type)
            config_str = channel.get('config', '{}')
            logger.info(f"处理通知渠道: name={channel_name}, type={channel_type}, config={config_str}")

            try:
                import json
                config_data = json.loads(config_str) if isinstance(config_str, str) else config_str
                logger.info(f"解析后的配置: {config_data}")

                # 根据渠道类型发送通知
                if channel_type == 'feishu' or channel_type == 'lark':
                    webhook_url = config_data.get('webhook_url', '')
                    secret = config_data.get('secret', '')
                    logger.info(f"飞书渠道配置: webhook_url={webhook_url}, has_secret={bool(secret)}")
                    if webhook_url:
                        import hmac
                        import hashlib
                        import base64

                        # 生成签名（按照实际发送逻辑）
                        timestamp = str(int(time_module.time()))
                        sign = ""

                        if secret:
                            string_to_sign = f'{timestamp}\n{secret}'
                            hmac_code = hmac.new(
                                string_to_sign.encode('utf-8'),
                                ''.encode('utf-8'),
                                digestmod=hashlib.sha256
                            ).digest()
                            sign = base64.b64encode(hmac_code).decode('utf-8')
                            logger.info(f"飞书签名: timestamp={timestamp}")

                        # 构建请求数据
                        payload = {
                            "msg_type": "text",
                            "content": {
                                "text": f"【测试通知】\n\n{template}"
                            },
                            "timestamp": timestamp
                        }

                        if sign:
                            payload["sign"] = sign

                        logger.info(f"发送飞书通知: {payload}")
                        timeout = aiohttp.ClientTimeout(total=10)
                        async with aiohttp.ClientSession(timeout=timeout) as session:
                            async with session.post(webhook_url, json=payload) as resp:
                                resp_text = await resp.text()
                                logger.info(f"飞书响应: status={resp.status}, body={resp_text}")
                                if resp.status == 200:
                                    try:
                                        resp_json = json.loads(resp_text)
                                        if resp_json.get('code', 0) == 0:
                                            success_channels.append(channel_name)
                                        else:
                                            failed_channels.append(f"{channel_name} ({resp_json.get('msg', resp_text[:50])})")
                                    except:
                                        success_channels.append(channel_name)
                                else:
                                    failed_channels.append(f"{channel_name} (HTTP {resp.status}: {resp_text[:50]})")
                    else:
                        failed_channels.append(f"{channel_name} (未配置webhook_url)")

                elif channel_type == 'dingtalk' or channel_type == 'ding_talk':
                    webhook_url = config_data.get('webhook_url', '')
                    if webhook_url:
                        payload = {
                            "msgtype": "text",
                            "text": {
                                "content": f"【测试通知】\n\n{template}"
                            }
                        }
                        timeout = aiohttp.ClientTimeout(total=10)
                        async with aiohttp.ClientSession(timeout=timeout) as session:
                            async with session.post(webhook_url, json=payload) as resp:
                                resp_text = await resp.text()
                                logger.info(f"钉钉响应: status={resp.status}, body={resp_text}")
                                if resp.status == 200:
                                    success_channels.append(channel_name)
                                else:
                                    failed_channels.append(f"{channel_name} (HTTP {resp.status})")

                elif channel_type == 'bark':
                    server_url = config_data.get('server_url', 'https://api.day.app')
                    device_key = config_data.get('device_key', '')
                    if device_key:
                        import urllib.parse
                        encoded_template = urllib.parse.quote(template)
                        url = f"{server_url}/{device_key}/测试通知/{encoded_template}"
                        timeout = aiohttp.ClientTimeout(total=10)
                        async with aiohttp.ClientSession(timeout=timeout) as session:
                            async with session.get(url) as resp:
                                if resp.status == 200:
                                    success_channels.append(channel_name)
                                else:
                                    failed_channels.append(f"{channel_name} (HTTP {resp.status})")

                elif channel_type == 'telegram':
                    bot_token = config_data.get('bot_token', '')
                    chat_id = config_data.get('chat_id', '')
                    if bot_token and chat_id:
                        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
                        payload = {
                            "chat_id": chat_id,
                            "text": f"【测试通知】\n\n{template}"
                        }
                        timeout = aiohttp.ClientTimeout(total=10)
                        async with aiohttp.ClientSession(timeout=timeout) as session:
                            async with session.post(url, json=payload) as resp:
                                if resp.status == 200:
                                    success_channels.append(channel_name)
                                else:
                                    failed_channels.append(f"{channel_name} (HTTP {resp.status})")

                elif channel_type == 'webhook':
                    webhook_url = config_data.get('webhook_url', '')
                    if webhook_url:
                        payload = {
                            "title": "测试通知",
                            "content": template,
                            "type": data.template_type
                        }
                        timeout = aiohttp.ClientTimeout(total=10)
                        async with aiohttp.ClientSession(timeout=timeout) as session:
                            async with session.post(webhook_url, json=payload) as resp:
                                if resp.status == 200:
                                    success_channels.append(channel_name)
                                else:
                                    failed_channels.append(f"{channel_name} (HTTP {resp.status})")

                elif channel_type == 'email':
                    failed_channels.append(f"{channel_name} (邮件测试暂不支持)")

                else:
                    failed_channels.append(f"{channel_name} (不支持的渠道类型)")

            except Exception as e:
                logger.error(f"渠道 {channel_name} 发送失败: {e}")
                import traceback
                logger.error(traceback.format_exc())
                failed_channels.append(f"{channel_name} ({str(e)})")

        # 返回结果
        if success_channels:
            return {
                'success': True,
                'message': f'测试通知发送成功: {", ".join(success_channels)}',
                'success_channels': success_channels,
                'failed_channels': failed_channels
            }
        else:
            raise HTTPException(
                status_code=400,
                detail=f'所有渠道发送失败: {", ".join(failed_channels)}'
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get('/notification-templates/{template_type}')
def get_notification_template(template_type: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取指定类型的通知模板"""
    from db_manager import db_manager
    try:
        if template_type not in ['message', 'token_refresh', 'delivery', 'slider_success', 'face_verify', 'password_login_success', 'cookie_refresh_success']:
            raise HTTPException(status_code=400, detail='无效的模板类型')

        template = db_manager.get_notification_template(template_type)
        if template:
            return template
        else:
            # 返回默认模板
            default_template = db_manager.get_default_notification_template(template_type)
            return {
                'type': template_type,
                'template': default_template,
                'is_default': True
            }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class NotificationTemplateIn(BaseModel):
    template: str


@app.put('/notification-templates/{template_type}')
def update_notification_template(template_type: str, data: NotificationTemplateIn, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新通知模板"""
    from db_manager import db_manager
    try:
        if template_type not in ['message', 'token_refresh', 'delivery', 'slider_success', 'face_verify', 'password_login_success', 'cookie_refresh_success']:
            raise HTTPException(status_code=400, detail='无效的模板类型')

        # 如果模板不存在，先插入默认值
        existing = db_manager.get_notification_template(template_type)
        if not existing:
            cursor = db_manager.conn.cursor()
            default_template = db_manager.get_default_notification_template(template_type)
            cursor.execute(
                'INSERT INTO notification_templates (type, template) VALUES (?, ?)',
                (template_type, default_template)
            )
            db_manager.conn.commit()

        success = db_manager.update_notification_template(template_type, data.template)
        if success:
            return {'msg': 'notification template updated'}
        else:
            raise HTTPException(status_code=400, detail='更新失败')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post('/notification-templates/{template_type}/reset')
def reset_notification_template(template_type: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """重置通知模板为默认值"""
    from db_manager import db_manager
    try:
        if template_type not in ['message', 'token_refresh', 'delivery', 'slider_success', 'face_verify', 'password_login_success', 'cookie_refresh_success']:
            raise HTTPException(status_code=400, detail='无效的模板类型')

        success = db_manager.reset_notification_template(template_type)
        if success:
            # 返回重置后的模板
            template = db_manager.get_notification_template(template_type)
            return {'msg': 'notification template reset', 'template': template}
        else:
            raise HTTPException(status_code=400, detail='重置失败')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get('/notification-templates/{template_type}/default')
def get_default_notification_template(template_type: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取默认通知模板"""
    from db_manager import db_manager
    try:
        if template_type not in ['message', 'token_refresh', 'delivery', 'slider_success', 'face_verify']:
            raise HTTPException(status_code=400, detail='无效的模板类型')

        default_template = db_manager.get_default_notification_template(template_type)
        if default_template:
            return {'type': template_type, 'template': default_template}
        else:
            raise HTTPException(status_code=404, detail='模板不存在')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ------------------------- 系统设置接口 -------------------------

@app.get('/system-settings')
def get_system_settings(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取系统设置（排除敏感信息）"""
    from db_manager import db_manager
    try:
        settings = db_manager.get_all_system_settings()
        # 移除敏感信息
        if 'admin_password_hash' in settings:
            del settings['admin_password_hash']
        return settings
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))





@app.put('/system-settings/{key}')
def update_system_setting(key: str, setting_data: SystemSettingIn, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新系统设置"""
    from db_manager import db_manager
    try:
        # 禁止直接修改密码哈希
        if key == 'admin_password_hash':
            raise HTTPException(status_code=400, detail='请使用密码修改接口')

        success = db_manager.set_system_setting(key, setting_data.value, setting_data.description)
        if success:
            return {'msg': 'system setting updated'}
        else:
            raise HTTPException(status_code=400, detail='更新失败')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ------------------------- 注册设置接口 -------------------------

@app.get('/registration-status')
def get_registration_status():
    """获取注册开关状态（公开接口，无需认证）"""
    from db_manager import db_manager
    try:
        enabled_str = db_manager.get_system_setting('registration_enabled')
        logger.info(f"从数据库获取的注册设置值: '{enabled_str}'")  # 调试信息

        # 如果设置不存在，默认为开启
        if enabled_str is None:
            enabled_bool = True
            message = '注册功能已开启'
        else:
            enabled_bool = enabled_str == 'true'
            message = '注册功能已开启' if enabled_bool else '注册功能已关闭'

        logger.info(f"解析后的注册状态: enabled={enabled_bool}, message='{message}'")  # 调试信息

        return {
            'enabled': enabled_bool,
            'message': message
        }
    except Exception as e:
        logger.error(f"获取注册状态失败: {e}")
        return {'enabled': True, 'message': '注册功能已开启'}  # 出错时默认开启


@app.get('/login-info-status')
def get_login_info_status():
    """获取默认登录信息显示状态（公开接口，无需认证）"""
    from db_manager import db_manager
    try:
        enabled_str = db_manager.get_system_setting('show_default_login_info')
        logger.debug(f"从数据库获取的登录信息显示设置值: '{enabled_str}'")

        # 如果设置不存在，默认为开启
        if enabled_str is None:
            enabled_bool = True
        else:
            enabled_bool = enabled_str == 'true'

        return {"enabled": enabled_bool}
    except Exception as e:
        logger.error(f"获取登录信息显示状态失败: {e}")
        # 出错时默认为开启
        return {"enabled": True}


class RegistrationSettingUpdate(BaseModel):
    enabled: bool


class LoginInfoSettingUpdate(BaseModel):
    enabled: bool


@app.put('/registration-settings')
def update_registration_settings(setting_data: RegistrationSettingUpdate, admin_user: Dict[str, Any] = Depends(require_admin)):
    """更新注册开关设置（仅管理员）"""
    from db_manager import db_manager
    try:
        enabled = setting_data.enabled
        success = db_manager.set_system_setting(
            'registration_enabled',
            'true' if enabled else 'false',
            '是否开启用户注册'
        )
        if success:
            log_with_user('info', f"更新注册设置: {'开启' if enabled else '关闭'}", admin_user)
            return {
                'success': True,
                'enabled': enabled,
                'message': f"注册功能已{'开启' if enabled else '关闭'}"
            }
        else:
            raise HTTPException(status_code=500, detail='更新注册设置失败')
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新注册设置失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.put('/login-info-settings')
def update_login_info_settings(setting_data: LoginInfoSettingUpdate, admin_user: Dict[str, Any] = Depends(require_admin)):
    """更新默认登录信息显示设置（仅管理员）"""
    from db_manager import db_manager
    try:
        enabled = setting_data.enabled
        success = db_manager.set_system_setting(
            'show_default_login_info',
            'true' if enabled else 'false',
            '是否显示默认登录信息'
        )
        if success:
            log_with_user('info', f"更新登录信息显示设置: {'开启' if enabled else '关闭'}", admin_user)
            return {
                'success': True,
                'enabled': enabled,
                'message': f"默认登录信息显示已{'开启' if enabled else '关闭'}"
            }
        else:
            raise HTTPException(status_code=500, detail='更新登录信息显示设置失败')
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新登录信息显示设置失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get('/login-captcha-settings')
def get_login_captcha_settings(admin_user: Dict[str, Any] = Depends(require_admin)):
    """获取登录验证码设置（仅管理员）"""
    from db_manager import db_manager
    try:
        enabled_str = db_manager.get_system_setting('login_captcha_enabled')
        logger.debug(f"从数据库获取的登录验证码设置值: '{enabled_str}'")

        # 如果设置不存在，默认为开启
        if enabled_str is None:
            enabled_bool = True
        else:
            enabled_bool = enabled_str == 'true'

        return {"enabled": enabled_bool}
    except Exception as e:
        logger.error(f"获取登录验证码设置失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.put('/login-captcha-settings')
def update_login_captcha_settings(setting_data: LoginInfoSettingUpdate, admin_user: Dict[str, Any] = Depends(require_admin)):
    """更新登录验证码设置（仅管理员）"""
    from db_manager import db_manager
    try:
        enabled = setting_data.enabled
        success = db_manager.set_system_setting(
            'login_captcha_enabled',
            'true' if enabled else 'false',
            '是否开启登录验证码'
        )
        if success:
            log_with_user('info', f"更新登录验证码设置: {'开启' if enabled else '关闭'}", admin_user)
            return {
                'success': True,
                'enabled': enabled,
                'message': f"登录验证码已{'开启' if enabled else '关闭'}"
            }
        else:
            raise HTTPException(status_code=500, detail='更新登录验证码设置失败')
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新登录验证码设置失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 公开接口：获取登录验证码是否启用（供登录页面使用）
@app.get('/api/login-captcha-enabled')
def get_login_captcha_enabled():
    """获取登录验证码是否启用（公开接口，供登录页面判断）"""
    from db_manager import db_manager
    try:
        enabled_str = db_manager.get_system_setting('login_captcha_enabled')
        enabled_bool = enabled_str == 'true' if enabled_str is not None else True
        return {"enabled": enabled_bool}
    except Exception as e:
        logger.error(f"获取登录验证码设置失败: {e}")
        return {"enabled": True}  # 出错时默认开启验证码




@app.delete("/cookies/{cid}")
def remove_cookie(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        cookie_manager.manager.remove_cookie(cid)
        return {"msg": "removed"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


class AutoConfirmUpdate(BaseModel):
    auto_confirm: bool


class AutoCommentUpdate(BaseModel):
    auto_comment: bool


class CommentTemplateCreate(BaseModel):
    name: str
    content: str
    is_active: Optional[bool] = False


class CommentTemplateUpdate(BaseModel):
    name: Optional[str] = None
    content: Optional[str] = None
    is_active: Optional[bool] = None


class RemarkUpdate(BaseModel):
    remark: str


class PauseDurationUpdate(BaseModel):
    pause_duration: int


@app.put("/cookies/{cid}/auto-confirm")
def update_auto_confirm(cid: str, update_data: AutoConfirmUpdate, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新账号的自动确认发货设置"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        # 更新数据库中的auto_confirm设置
        success = db_manager.update_auto_confirm(cid, update_data.auto_confirm)
        if not success:
            raise HTTPException(status_code=500, detail="更新自动确认发货设置失败")

        # 通知CookieManager更新设置（如果账号正在运行）
        if hasattr(cookie_manager.manager, 'update_auto_confirm_setting'):
            cookie_manager.manager.update_auto_confirm_setting(cid, update_data.auto_confirm)

        return {
            "msg": "success",
            "auto_confirm": update_data.auto_confirm,
            "message": f"自动确认发货已{'开启' if update_data.auto_confirm else '关闭'}"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cookies/{cid}/auto-confirm")
def get_auto_confirm(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取账号的自动确认发货设置"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        # 获取auto_confirm设置
        auto_confirm = db_manager.get_auto_confirm(cid)
        return {
            "auto_confirm": auto_confirm,
            "message": f"自动确认发货当前{'开启' if auto_confirm else '关闭'}"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 自动好评相关API ====================

@app.put("/cookies/{cid}/auto-comment")
def update_auto_comment(cid: str, update_data: AutoCommentUpdate, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新账号的自动好评设置"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        # 更新数据库中的auto_comment设置
        success = db_manager.update_auto_comment(cid, update_data.auto_comment)
        if not success:
            raise HTTPException(status_code=500, detail="更新自动好评设置失败")

        return {
            "msg": "success",
            "auto_comment": update_data.auto_comment,
            "message": f"自动好评已{'开启' if update_data.auto_comment else '关闭'}"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cookies/{cid}/auto-comment")
def get_auto_comment(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取账号的自动好评设置"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        # 获取auto_comment设置
        auto_comment = db_manager.get_auto_comment(cid)
        return {
            "auto_comment": auto_comment,
            "message": f"自动好评当前{'开启' if auto_comment else '关闭'}"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cookies/{cid}/comment-templates")
def get_comment_templates(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取账号的好评模板列表"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        templates = db_manager.get_comment_templates(cid)
        return {
            "templates": templates,
            "message": "获取好评模板列表成功"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/cookies/{cid}/comment-templates")
def add_comment_template(cid: str, template_data: CommentTemplateCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    """添加好评模板"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        template_id = db_manager.add_comment_template(
            cid, 
            template_data.name, 
            template_data.content, 
            template_data.is_active
        )
        if template_id is None:
            raise HTTPException(status_code=500, detail="添加好评模板失败")

        return {
            "msg": "success",
            "template_id": template_id,
            "message": "添加好评模板成功"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/cookies/{cid}/comment-templates/{template_id}")
def update_comment_template(cid: str, template_id: int, template_data: CommentTemplateUpdate, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新好评模板"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        success = db_manager.update_comment_template(
            template_id,
            name=template_data.name,
            content=template_data.content,
            is_active=template_data.is_active
        )
        if not success:
            raise HTTPException(status_code=500, detail="更新好评模板失败")

        return {
            "msg": "success",
            "message": "更新好评模板成功"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/cookies/{cid}/comment-templates/{template_id}")
def delete_comment_template(cid: str, template_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    """删除好评模板"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        success = db_manager.delete_comment_template(template_id)
        if not success:
            raise HTTPException(status_code=500, detail="删除好评模板失败")

        return {
            "msg": "success",
            "message": "删除好评模板成功"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/cookies/{cid}/comment-templates/{template_id}/activate")
def activate_comment_template(cid: str, template_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    """激活指定的好评模板"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        success = db_manager.set_active_comment_template(cid, template_id)
        if not success:
            raise HTTPException(status_code=500, detail="激活好评模板失败")

        return {
            "msg": "success",
            "message": "激活好评模板成功"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/cookies/{cid}/remark")
def update_cookie_remark(cid: str, update_data: RemarkUpdate, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新账号备注"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        # 更新备注
        success = db_manager.update_cookie_remark(cid, update_data.remark)
        if success:
            log_with_user('info', f"更新账号备注: {cid} -> {update_data.remark}", current_user)
            return {
                "message": "备注更新成功",
                "remark": update_data.remark
            }
        else:
            raise HTTPException(status_code=500, detail="备注更新失败")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cookies/{cid}/remark")
def get_cookie_remark(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取账号备注"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        # 获取Cookie详细信息（包含备注）
        cookie_details = db_manager.get_cookie_details(cid)
        if cookie_details:
            return {
                "remark": cookie_details.get('remark', ''),
                "message": "获取备注成功"
            }
        else:
            raise HTTPException(status_code=404, detail="账号不存在")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/cookies/{cid}/pause-duration")
def update_cookie_pause_duration(cid: str, update_data: PauseDurationUpdate, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新账号自动回复暂停时间"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        # 验证暂停时间范围（0-60分钟，0表示不暂停）
        if not (0 <= update_data.pause_duration <= 60):
            raise HTTPException(status_code=400, detail="暂停时间必须在0-60分钟之间（0表示不暂停）")

        # 更新暂停时间
        success = db_manager.update_cookie_pause_duration(cid, update_data.pause_duration)
        if success:
            log_with_user('info', f"更新账号自动回复暂停时间: {cid} -> {update_data.pause_duration}分钟", current_user)
            return {
                "message": "暂停时间更新成功",
                "pause_duration": update_data.pause_duration
            }
        else:
            raise HTTPException(status_code=500, detail="暂停时间更新失败")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cookies/{cid}/pause-duration")
def get_cookie_pause_duration(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取账号自动回复暂停时间"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cid not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        # 获取暂停时间
        pause_duration = db_manager.get_cookie_pause_duration(cid)
        return {
            "pause_duration": pause_duration,
            "message": "获取暂停时间成功"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))




class KeywordIn(BaseModel):
    keywords: Dict[str, str]  # key -> reply

class KeywordWithItemIdIn(BaseModel):
    keywords: List[Dict[str, Any]]  # [{"keyword": str, "reply": str, "item_id": str}]


@app.get("/keywords/{cid}")
def get_keywords(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")

    # 检查cookie是否属于当前用户
    user_id = current_user['user_id']
    from db_manager import db_manager
    user_cookies = db_manager.get_all_cookies(user_id)

    if cid not in user_cookies:
        raise HTTPException(status_code=403, detail="无权限访问该Cookie")

    # 直接从数据库获取所有关键词（避免重复计算）
    item_keywords = db_manager.get_keywords_with_item_id(cid)

    # 转换为统一格式
    all_keywords = []
    for keyword, reply, item_id in item_keywords:
        all_keywords.append({
            "keyword": keyword,
            "reply": reply,
            "item_id": item_id,
            "type": "item" if item_id else "normal"
        })

    return all_keywords


@app.get("/keywords-with-item-id/{cid}")
def get_keywords_with_item_id(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取包含商品ID的关键词列表"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")

    # 检查cookie是否属于当前用户
    user_id = current_user['user_id']
    from db_manager import db_manager
    user_cookies = db_manager.get_all_cookies(user_id)

    if cid not in user_cookies:
        raise HTTPException(status_code=403, detail="无权限访问该Cookie")

    # 获取包含类型信息的关键词
    keywords = db_manager.get_keywords_with_type(cid)

    # 转换为前端需要的格式
    result = []
    for keyword_data in keywords:
        result.append({
            "keyword": keyword_data['keyword'],
            "reply": keyword_data['reply'],
            "item_id": keyword_data['item_id'] or "",
            "type": keyword_data['type'],
            "image_url": keyword_data['image_url'],
            "item_title": keyword_data.get('item_title', '')  # 添加商品名称
        })

    return result


@app.post("/keywords/{cid}")
def update_keywords(cid: str, body: KeywordIn, current_user: Dict[str, Any] = Depends(get_current_user)):
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")

    # 检查cookie是否属于当前用户
    user_id = current_user['user_id']
    from db_manager import db_manager
    user_cookies = db_manager.get_all_cookies(user_id)

    if cid not in user_cookies:
        log_with_user('warning', f"尝试操作其他用户的Cookie关键字: {cid}", current_user)
        raise HTTPException(status_code=403, detail="无权限操作该Cookie")

    kw_list = [(k, v) for k, v in body.keywords.items()]
    log_with_user('info', f"更新Cookie关键字: {cid}, 数量: {len(kw_list)}", current_user)

    cookie_manager.manager.update_keywords(cid, kw_list)
    log_with_user('info', f"Cookie关键字更新成功: {cid}", current_user)
    return {"msg": "updated", "count": len(kw_list)}


@app.post("/keywords-with-item-id/{cid}")
def update_keywords_with_item_id(cid: str, body: KeywordWithItemIdIn, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新包含商品ID的关键词列表"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")

    # 检查cookie是否属于当前用户
    user_id = current_user['user_id']
    from db_manager import db_manager
    user_cookies = db_manager.get_all_cookies(user_id)

    if cid not in user_cookies:
        log_with_user('warning', f"尝试操作其他用户的Cookie关键字: {cid}", current_user)
        raise HTTPException(status_code=403, detail="无权限操作该Cookie")

    # 验证数据格式
    keywords_to_save = []
    keyword_set = set()  # 用于检查当前提交的关键词中是否有重复

    for kw_data in body.keywords:
        keyword = kw_data.get('keyword', '').strip()
        reply = kw_data.get('reply', '').strip()
        item_id = kw_data.get('item_id', '').strip() or None

        if not keyword:
            raise HTTPException(status_code=400, detail="关键词不能为空")

        # 检查当前提交的关键词中是否有重复
        keyword_key = f"{keyword}|{item_id or ''}"
        if keyword_key in keyword_set:
            item_id_text = f"（商品ID: {item_id}）" if item_id else "（通用关键词）"
            raise HTTPException(status_code=400, detail=f"关键词 '{keyword}' {item_id_text} 在当前提交中重复")
        keyword_set.add(keyword_key)

        keywords_to_save.append((keyword, reply, item_id))

    # 保存关键词（只保存文本关键词，保留图片关键词）
    try:
        success = db_manager.save_text_keywords_only(cid, keywords_to_save)
        if not success:
            raise HTTPException(status_code=500, detail="保存关键词失败")
    except Exception as e:
        error_msg = str(e)

        # 检查是否是图片关键词冲突
        if "已存在（图片关键词）" in error_msg:
            # 直接使用数据库管理器提供的友好错误信息
            raise HTTPException(status_code=400, detail=error_msg)
        elif "UNIQUE constraint failed" in error_msg or "唯一约束冲突" in error_msg:
            # 尝试从错误信息中提取具体的冲突关键词
            conflict_keyword = None
            conflict_type = None

            # 检查是否是数据库管理器抛出的详细错误
            if "关键词唯一约束冲突" in error_msg:
                # 解析详细错误信息：关键词唯一约束冲突: Cookie=xxx, 关键词='xxx', 通用关键词/商品ID: xxx
                import re
                keyword_match = re.search(r"关键词='([^']+)'", error_msg)
                if keyword_match:
                    conflict_keyword = keyword_match.group(1)

                if "通用关键词" in error_msg:
                    conflict_type = "通用关键词"
                elif "商品ID:" in error_msg:
                    item_match = re.search(r"商品ID: ([^\s,]+)", error_msg)
                    if item_match:
                        conflict_type = f"商品关键词（商品ID: {item_match.group(1)}）"

            # 构造用户友好的错误信息
            if conflict_keyword and conflict_type:
                detail_msg = f'关键词 "{conflict_keyword}" （{conflict_type}） 已存在，请使用其他关键词或商品ID'
            elif "keywords.cookie_id, keywords.keyword" in error_msg:
                detail_msg = "关键词重复！该关键词已存在（可能是图片关键词或文本关键词），请使用其他关键词"
            else:
                detail_msg = "关键词重复！请使用不同的关键词或商品ID组合"

            raise HTTPException(status_code=400, detail=detail_msg)
        else:
            log_with_user('error', f"保存关键词时发生未知错误: {error_msg}", current_user)
            raise HTTPException(status_code=500, detail="保存关键词失败")

    log_with_user('info', f"更新Cookie关键字(含商品ID): {cid}, 数量: {len(keywords_to_save)}", current_user)
    return {"msg": "updated", "count": len(keywords_to_save)}


@app.get("/items/{cid}")
def get_items_list(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取指定账号的商品列表"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")

    # 检查cookie是否属于当前用户
    user_id = current_user['user_id']
    from db_manager import db_manager
    user_cookies = db_manager.get_all_cookies(user_id)

    if cid not in user_cookies:
        raise HTTPException(status_code=403, detail="无权限访问该Cookie")

    try:
        # 获取该账号的所有商品
        with db_manager.lock:
            cursor = db_manager.conn.cursor()
            cursor.execute('''
            SELECT item_id, item_title, item_price, created_at
            FROM item_info
            WHERE cookie_id = ?
            ORDER BY created_at DESC
            ''', (cid,))

            items = []
            for row in cursor.fetchall():
                items.append({
                    'item_id': row[0],
                    'item_title': row[1] or '未知商品',
                    'item_price': row[2] or '价格未知',
                    'created_at': row[3]
                })

            return {"items": items, "count": len(items)}

    except Exception as e:
        logger.error(f"获取商品列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取商品列表失败")


@app.get("/keywords-export/{cid}")
def export_keywords(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """导出指定账号的关键词为Excel文件"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")

    # 检查cookie是否属于当前用户
    user_id = current_user['user_id']
    from db_manager import db_manager
    user_cookies = db_manager.get_all_cookies(user_id)

    if cid not in user_cookies:
        raise HTTPException(status_code=403, detail="无权限访问该Cookie")

    try:
        # 获取关键词数据（包含类型信息）
        keywords = db_manager.get_keywords_with_type(cid)

        # 创建DataFrame，只导出文本类型的关键词
        data = []
        for keyword_data in keywords:
            # 只导出文本类型的关键词
            if keyword_data.get('type', 'text') == 'text':
                data.append({
                    '关键词': keyword_data['keyword'],
                    '商品ID': keyword_data['item_id'] or '',
                    '关键词内容': keyword_data['reply']
                })

        # 如果没有数据，创建空的DataFrame但保留列名（作为模板）
        if not data:
            df = pd.DataFrame(columns=['关键词', '商品ID', '关键词内容'])
        else:
            df = pd.DataFrame(data)

        # 创建Excel文件
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='关键词数据', index=False)

            # 如果是空模板，添加一些示例说明
            if data == []:
                worksheet = writer.sheets['关键词数据']
                # 添加示例数据作为注释（从第2行开始）
                worksheet['A2'] = '你好'
                worksheet['B2'] = ''
                worksheet['C2'] = '您好！欢迎咨询，有什么可以帮助您的吗？'

                worksheet['A3'] = '价格'
                worksheet['B3'] = '123456'
                worksheet['C3'] = '这个商品的价格是99元，现在有优惠活动哦！'

                worksheet['A4'] = '发货'
                worksheet['B4'] = ''
                worksheet['C4'] = '我们会在24小时内发货，请耐心等待。'

                # 设置示例行的样式（浅灰色背景）
                from openpyxl.styles import PatternFill
                gray_fill = PatternFill(start_color='F0F0F0', end_color='F0F0F0', fill_type='solid')
                for row in range(2, 5):
                    for col in range(1, 4):
                        worksheet.cell(row=row, column=col).fill = gray_fill

        output.seek(0)

        # 生成文件名（使用URL编码处理中文）
        from urllib.parse import quote
        if not data:
            filename = f"keywords_template_{cid}_{int(time.time())}.xlsx"
        else:
            filename = f"keywords_{cid}_{int(time.time())}.xlsx"
        encoded_filename = quote(filename.encode('utf-8'))

        # 返回文件
        return StreamingResponse(
            io.BytesIO(output.read()),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"
            }
        )

    except Exception as e:
        logger.error(f"导出关键词失败: {e}")
        raise HTTPException(status_code=500, detail=f"导出关键词失败: {str(e)}")


@app.post("/keywords-import/{cid}")
async def import_keywords(cid: str, file: UploadFile = File(...), current_user: Dict[str, Any] = Depends(get_current_user)):
    """导入Excel文件中的关键词到指定账号"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")

    # 检查cookie是否属于当前用户
    user_id = current_user['user_id']
    from db_manager import db_manager
    user_cookies = db_manager.get_all_cookies(user_id)

    if cid not in user_cookies:
        raise HTTPException(status_code=403, detail="无权限访问该Cookie")

    # 检查文件类型
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="请上传Excel文件(.xlsx或.xls)")

    try:
        # 读取Excel文件
        contents = await file.read()
        df = pd.read_excel(io.BytesIO(contents))

        # 检查必要的列
        required_columns = ['关键词', '商品ID', '关键词内容']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise HTTPException(status_code=400, detail=f"Excel文件缺少必要的列: {', '.join(missing_columns)}")

        # 获取现有的文本类型关键词（用于比较更新/新增）
        existing_keywords = db_manager.get_keywords_with_type(cid)
        existing_dict = {}
        for keyword_data in existing_keywords:
            # 只考虑文本类型的关键词
            if keyword_data.get('type', 'text') == 'text':
                keyword = keyword_data['keyword']
                reply = keyword_data['reply']
                item_id = keyword_data['item_id']
                key = f"{keyword}|{item_id or ''}"
                existing_dict[key] = (keyword, reply, item_id)

        # 处理导入数据
        import_data = []
        update_count = 0
        add_count = 0

        for index, row in df.iterrows():
            keyword = str(row['关键词']).strip()
            item_id = str(row['商品ID']).strip() if pd.notna(row['商品ID']) and str(row['商品ID']).strip() else None
            reply = str(row['关键词内容']).strip()

            if not keyword:
                continue  # 跳过没有关键词的行

            # 检查是否重复
            key = f"{keyword}|{item_id or ''}"
            if key in existing_dict:
                # 更新现有关键词
                update_count += 1
            else:
                # 新增关键词
                add_count += 1

            import_data.append((keyword, reply, item_id))

        if not import_data:
            raise HTTPException(status_code=400, detail="Excel文件中没有有效的关键词数据")

        # 保存到数据库（只影响文本关键词，保留图片关键词）
        success = db_manager.save_text_keywords_only(cid, import_data)
        if not success:
            raise HTTPException(status_code=500, detail="保存关键词到数据库失败")

        log_with_user('info', f"导入关键词成功: {cid}, 新增: {add_count}, 更新: {update_count}", current_user)

        return {
            "msg": "导入成功",
            "total": len(import_data),
            "added": add_count,
            "updated": update_count
        }

    except pd.errors.EmptyDataError:
        raise HTTPException(status_code=400, detail="Excel文件为空")
    except pd.errors.ParserError:
        raise HTTPException(status_code=400, detail="Excel文件格式错误")
    except Exception as e:
        logger.error(f"导入关键词失败: {e}")
        raise HTTPException(status_code=500, detail=f"导入关键词失败: {str(e)}")


@app.post("/keywords/{cid}/image")
async def add_image_keyword(
    cid: str,
    keyword: str = Form(...),
    item_id: str = Form(default=""),
    image: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """添加图片关键词"""
    logger.info(f"接收到图片关键词添加请求: cid={cid}, keyword={keyword}, item_id={item_id}")

    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")

    # 检查参数
    if not keyword or not keyword.strip():
        raise HTTPException(status_code=400, detail="关键词不能为空")

    if not image or not image.filename:
        raise HTTPException(status_code=400, detail="请选择图片文件")

    # 检查cookie是否属于当前用户
    cookie_details = db_manager.get_cookie_details(cid)
    if not cookie_details or cookie_details['user_id'] != current_user['user_id']:
        raise HTTPException(status_code=404, detail="账号不存在或无权限")

    try:
        logger.info(f"接收到图片关键词添加请求: cid={cid}, keyword={keyword}, item_id={item_id}, filename={image.filename}")

        # 验证图片文件
        if not image.content_type or not image.content_type.startswith('image/'):
            logger.warning(f"无效的图片文件类型: {image.content_type}")
            raise HTTPException(status_code=400, detail="请上传图片文件")

        # 读取图片数据
        image_data = await image.read()
        logger.info(f"读取图片数据成功，大小: {len(image_data)} bytes")

        # 保存图片
        image_url = image_manager.save_image(image_data, image.filename)
        if not image_url:
            logger.error("图片保存失败")
            raise HTTPException(status_code=400, detail="图片保存失败")

        logger.info(f"图片保存成功: {image_url}")

        # 先检查关键词是否已存在
        normalized_item_id = item_id if item_id and item_id.strip() else None
        if db_manager.check_keyword_duplicate(cid, keyword, normalized_item_id):
            # 删除已保存的图片
            image_manager.delete_image(image_url)
            if normalized_item_id:
                raise HTTPException(status_code=400, detail=f"关键词 '{keyword}' 在商品 '{normalized_item_id}' 中已存在")
            else:
                raise HTTPException(status_code=400, detail=f"通用关键词 '{keyword}' 已存在")

        # 保存图片关键词到数据库
        success = db_manager.save_image_keyword(cid, keyword, image_url, item_id or None)
        if not success:
            # 如果数据库保存失败，删除已保存的图片
            logger.error("数据库保存失败，删除已保存的图片")
            image_manager.delete_image(image_url)
            raise HTTPException(status_code=400, detail="图片关键词保存失败，请稍后重试")

        log_with_user('info', f"添加图片关键词成功: {cid}, 关键词: {keyword}", current_user)

        return {
            "msg": "图片关键词添加成功",
            "keyword": keyword,
            "image_url": image_url,
            "item_id": item_id or None
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"添加图片关键词失败: {e}")
        raise HTTPException(status_code=500, detail=f"添加图片关键词失败: {str(e)}")


@app.post("/keywords/{cid}/image-batch")
async def add_image_keyword_batch(
    cid: str,
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """批量添加图片关键词（使用已上传的图片URL）"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")

    # 检查cookie是否属于当前用户
    cookie_details = db_manager.get_cookie_details(cid)
    if not cookie_details or cookie_details['user_id'] != current_user['user_id']:
        raise HTTPException(status_code=404, detail="账号不存在或无权限")

    try:
        body = await request.json()
        image_url = body.get('image_url', '').strip()
        keywords = body.get('keywords', [])
        item_ids = body.get('item_ids', [])

        if not image_url:
            raise HTTPException(status_code=400, detail="图片URL不能为空")

        if not keywords or len(keywords) == 0:
            raise HTTPException(status_code=400, detail="关键词列表不能为空")

        # 如果没有商品ID，则使用空字符串（通用关键词）
        if not item_ids or len(item_ids) == 0:
            item_ids = ['']

        logger.info(f"批量添加图片关键词: cid={cid}, keywords={keywords}, item_ids={item_ids}, image_url={image_url}")

        # 检查重复并批量添加
        success_count = 0
        fail_count = 0
        duplicates = []

        for keyword in keywords:
            keyword = keyword.strip()
            if not keyword:
                continue

            for item_id in item_ids:
                normalized_item_id = item_id if item_id and item_id.strip() else None

                # 检查是否重复
                if db_manager.check_keyword_duplicate(cid, keyword, normalized_item_id):
                    item_id_text = f"（商品ID: {normalized_item_id}）" if normalized_item_id else "（通用关键词）"
                    duplicates.append(f'"{keyword}" {item_id_text}')
                    fail_count += 1
                    continue

                # 保存图片关键词
                success = db_manager.save_image_keyword(cid, keyword, image_url, normalized_item_id)
                if success:
                    success_count += 1
                else:
                    fail_count += 1

        if duplicates:
            log_with_user('warning', f"批量添加图片关键词有重复: {cid}, duplicates={duplicates}", current_user)

        log_with_user('info', f"批量添加图片关键词完成: {cid}, success={success_count}, fail={fail_count}", current_user)

        return {
            "msg": "批量添加完成",
            "success_count": success_count,
            "fail_count": fail_count,
            "duplicates": duplicates,
            "image_url": image_url
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"批量添加图片关键词失败: {e}")
        raise HTTPException(status_code=500, detail=f"批量添加图片关键词失败: {str(e)}")


@app.post("/upload-image")
async def upload_image(
    image: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """上传图片（用于卡券等功能）"""
    try:
        logger.info(f"接收到图片上传请求: filename={image.filename}")

        # 验证图片文件
        if not image.content_type or not image.content_type.startswith('image/'):
            logger.warning(f"无效的图片文件类型: {image.content_type}")
            raise HTTPException(status_code=400, detail="请上传图片文件")

        # 读取图片数据
        image_data = await image.read()
        logger.info(f"读取图片数据成功，大小: {len(image_data)} bytes")

        # 保存图片
        image_url = image_manager.save_image(image_data, image.filename)
        if not image_url:
            logger.error("图片保存失败")
            raise HTTPException(status_code=400, detail="图片保存失败")

        logger.info(f"图片上传成功: {image_url}")

        return {
            "message": "图片上传成功",
            "image_url": image_url
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"图片上传失败: {e}")
        raise HTTPException(status_code=500, detail=f"图片上传失败: {str(e)}")


@app.get("/keywords-with-type/{cid}")
def get_keywords_with_type(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取包含类型信息的关键词列表"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")

    # 检查cookie是否属于当前用户
    cookie_details = db_manager.get_cookie_details(cid)
    if not cookie_details or cookie_details['user_id'] != current_user['user_id']:
        raise HTTPException(status_code=404, detail="账号不存在或无权限")

    try:
        keywords = db_manager.get_keywords_with_type(cid)
        return keywords
    except Exception as e:
        logger.error(f"获取关键词列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取关键词列表失败: {str(e)}")


@app.delete("/keywords/{cid}/{index}")
def delete_keyword_by_index(cid: str, index: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    """根据索引删除关键词"""
    if cookie_manager.manager is None:
        raise HTTPException(status_code=500, detail="CookieManager 未就绪")

    # 检查cookie是否属于当前用户
    cookie_details = db_manager.get_cookie_details(cid)
    if not cookie_details or cookie_details['user_id'] != current_user['user_id']:
        raise HTTPException(status_code=404, detail="账号不存在或无权限")

    try:
        # 先获取要删除的关键词信息（用于删除图片文件）
        keywords = db_manager.get_keywords_with_type(cid)
        if 0 <= index < len(keywords):
            keyword_data = keywords[index]

            # 删除关键词
            success = db_manager.delete_keyword_by_index(cid, index)
            if not success:
                raise HTTPException(status_code=400, detail="删除关键词失败")

            # 如果是图片关键词，删除对应的图片文件
            if keyword_data.get('type') == 'image' and keyword_data.get('image_url'):
                image_manager.delete_image(keyword_data['image_url'])

            log_with_user('info', f"删除关键词成功: {cid}, 索引: {index}, 关键词: {keyword_data.get('keyword')}", current_user)

            return {"msg": "删除成功"}
        else:
            raise HTTPException(status_code=400, detail="关键词索引无效")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除关键词失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除关键词失败: {str(e)}")


@app.get("/debug/keywords-table-info")
def debug_keywords_table_info(current_user: Dict[str, Any] = Depends(get_current_user)):
    """调试：检查keywords表结构"""
    try:
        import sqlite3
        conn = sqlite3.connect(db_manager.db_path)
        cursor = conn.cursor()

        # 获取表结构信息
        cursor.execute("PRAGMA table_info(keywords)")
        columns = cursor.fetchall()

        # 获取数据库版本
        cursor.execute("SELECT value FROM system_settings WHERE key = 'db_version'")
        version_result = cursor.fetchone()
        db_version = version_result[0] if version_result else "未知"

        conn.close()

        return {
            "db_version": db_version,
            "table_columns": [{"name": col[1], "type": col[2], "default": col[4]} for col in columns]
        }
    except Exception as e:
        logger.error(f"检查表结构失败: {e}")
        raise HTTPException(status_code=500, detail=f"检查表结构失败: {str(e)}")


# 卡券管理API
@app.get("/cards")
def get_cards(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取当前用户的卡券列表"""
    try:
        from db_manager import db_manager
        user_id = current_user['user_id']
        cards = db_manager.get_all_cards(user_id)
        return cards
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/cards")
def create_card(card_data: dict, current_user: Dict[str, Any] = Depends(get_current_user)):
    """创建新卡券"""
    try:
        from db_manager import db_manager
        user_id = current_user['user_id']
        card_name = card_data.get('name', '未命名卡券')

        log_with_user('info', f"创建卡券: {card_name}", current_user)

        # 调试日志：记录接收到的多规格数据
        is_multi_spec = card_data.get('is_multi_spec', False)
        logger.info(f"[DEBUG] 创建卡券 - is_multi_spec: {is_multi_spec}")
        logger.info(f"[DEBUG] 创建卡券 - spec_name: {card_data.get('spec_name')}")
        logger.info(f"[DEBUG] 创建卡券 - spec_value: {card_data.get('spec_value')}")
        logger.info(f"[DEBUG] 创建卡券 - spec_name_2: {card_data.get('spec_name_2')}")
        logger.info(f"[DEBUG] 创建卡券 - spec_value_2: {card_data.get('spec_value_2')}")

        # 验证多规格字段
        if is_multi_spec:
            if not card_data.get('spec_name') or not card_data.get('spec_value'):
                raise HTTPException(status_code=400, detail="多规格卡券必须提供规格名称和规格值")

        card_id = db_manager.create_card(
            name=card_data.get('name'),
            card_type=card_data.get('type'),
            api_config=card_data.get('api_config'),
            text_content=card_data.get('text_content'),
            data_content=card_data.get('data_content'),
            image_url=card_data.get('image_url'),
            description=card_data.get('description'),
            enabled=card_data.get('enabled', True),
            delay_seconds=card_data.get('delay_seconds', 0),
            is_multi_spec=is_multi_spec,
            spec_name=card_data.get('spec_name') if is_multi_spec else None,
            spec_value=card_data.get('spec_value') if is_multi_spec else None,
            spec_name_2=card_data.get('spec_name_2') if is_multi_spec else None,
            spec_value_2=card_data.get('spec_value_2') if is_multi_spec else None,
            user_id=user_id
        )

        # 检查是否需要生成对应发货规则
        generate_delivery_rule = card_data.get('generate_delivery_rule', False)
        if generate_delivery_rule:
            try:
                # 生成发货规则
                rule_id = db_manager.create_delivery_rule(
                    keyword=card_data.get('name'),  # 商品关键字设置为卡券名称
                    card_id=card_id,  # 匹配卡券设置为当前新添加的卡券ID
                    delivery_count=1,  # 默认发货数量为1
                    enabled=True,  # 默认启用
                    description=f"自动生成的发货规则 - 对应卡券: {card_data.get('name')}",
                    user_id=user_id
                )
                log_with_user('info', f"自动生成发货规则成功: 卡券ID={card_id}, 规则ID={rule_id}", current_user)
            except Exception as e:
                log_with_user('error', f"生成发货规则失败: {str(e)}", current_user)
                # 不影响卡券创建，仅记录错误

        log_with_user('info', f"卡券创建成功: {card_name} (ID: {card_id})", current_user)
        return {"id": card_id, "message": "卡券创建成功"}
    except Exception as e:
        log_with_user('error', f"创建卡券失败: {card_data.get('name', '未知')} - {str(e)}", current_user)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cards/{card_id}")
def get_card(card_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取单个卡券详情"""
    try:
        from db_manager import db_manager
        user_id = current_user['user_id']
        card = db_manager.get_card_by_id(card_id, user_id)
        if card:
            return card
        else:
            raise HTTPException(status_code=404, detail="卡券不存在")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/cards/{card_id}")
def update_card(card_id: int, card_data: dict, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新卡券"""
    try:
        from db_manager import db_manager
        user_id = current_user['user_id']

        # 调试日志：记录接收到的多规格数据
        is_multi_spec = card_data.get('is_multi_spec')
        logger.info(f"[DEBUG] 更新卡券 {card_id} - is_multi_spec: {is_multi_spec}")
        logger.info(f"[DEBUG] 更新卡券 {card_id} - spec_name: {card_data.get('spec_name')}")
        logger.info(f"[DEBUG] 更新卡券 {card_id} - spec_value: {card_data.get('spec_value')}")
        logger.info(f"[DEBUG] 更新卡券 {card_id} - spec_name_2: {card_data.get('spec_name_2')}")
        logger.info(f"[DEBUG] 更新卡券 {card_id} - spec_value_2: {card_data.get('spec_value_2')}")

        # 验证多规格字段
        if is_multi_spec:
            if not card_data.get('spec_name') or not card_data.get('spec_value'):
                raise HTTPException(status_code=400, detail="多规格卡券必须提供规格名称和规格值")

        success = db_manager.update_card(
            card_id=card_id,
            name=card_data.get('name'),
            card_type=card_data.get('type'),
            api_config=card_data.get('api_config'),
            text_content=card_data.get('text_content'),
            data_content=card_data.get('data_content'),
            image_url=card_data.get('image_url'),
            description=card_data.get('description'),
            enabled=card_data.get('enabled', True),
            delay_seconds=card_data.get('delay_seconds'),
            is_multi_spec=is_multi_spec,
            spec_name=card_data.get('spec_name'),
            spec_value=card_data.get('spec_value'),
            spec_name_2=card_data.get('spec_name_2'),
            spec_value_2=card_data.get('spec_value_2'),
            user_id=user_id
        )
        if success:
            return {"message": "卡券更新成功"}
        else:
            raise HTTPException(status_code=404, detail="卡券不存在")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/cards/{card_id}/image")
async def update_card_with_image(
    card_id: int,
    image: UploadFile = File(...),
    name: str = Form(...),
    type: str = Form(...),
    description: str = Form(default=""),
    delay_seconds: int = Form(default=0),
    enabled: bool = Form(default=True),
    is_multi_spec: bool = Form(default=False),
    spec_name: str = Form(default=""),
    spec_value: str = Form(default=""),
    spec_name_2: str = Form(default=""),
    spec_value_2: str = Form(default=""),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """更新带图片的卡券"""
    try:
        logger.info(f"接收到带图片的卡券更新请求: card_id={card_id}, name={name}, type={type}")
        user_id = current_user['user_id']

        # 验证图片文件
        if not image.content_type or not image.content_type.startswith('image/'):
            logger.warning(f"无效的图片文件类型: {image.content_type}")
            raise HTTPException(status_code=400, detail="请上传图片文件")

        # 验证多规格字段
        if is_multi_spec:
            if not spec_name or not spec_value:
                raise HTTPException(status_code=400, detail="多规格卡券必须提供规格名称和规格值")

        # 读取图片数据
        image_data = await image.read()
        logger.info(f"读取图片数据成功，大小: {len(image_data)} bytes")

        # 保存图片
        image_url = image_manager.save_image(image_data, image.filename)
        if not image_url:
            logger.error("图片保存失败")
            raise HTTPException(status_code=400, detail="图片保存失败")

        logger.info(f"图片保存成功: {image_url}")

        # 更新卡券
        from db_manager import db_manager
        success = db_manager.update_card(
            card_id=card_id,
            name=name,
            card_type=type,
            image_url=image_url,
            description=description,
            enabled=enabled,
            delay_seconds=delay_seconds,
            is_multi_spec=is_multi_spec,
            spec_name=spec_name if is_multi_spec else None,
            spec_value=spec_value if is_multi_spec else None,
            spec_name_2=spec_name_2 if is_multi_spec else None,
            spec_value_2=spec_value_2 if is_multi_spec else None,
            user_id=user_id
        )

        if success:
            logger.info(f"卡券更新成功: {name} (ID: {card_id})")
            return {"message": "卡券更新成功", "image_url": image_url}
        else:
            # 如果数据库更新失败，删除已保存的图片
            image_manager.delete_image(image_url)
            raise HTTPException(status_code=404, detail="卡券不存在")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新带图片的卡券失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 自动发货规则API
@app.get("/delivery-rules")
def get_delivery_rules(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取发货规则列表"""
    try:
        from db_manager import db_manager
        user_id = current_user['user_id']
        rules = db_manager.get_all_delivery_rules(user_id)
        return rules
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/delivery-rules/stats")
def get_delivery_stats(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取发货统计信息"""
    try:
        from db_manager import db_manager
        user_id = current_user['user_id']
        today_count = db_manager.get_today_delivery_count(user_id)
        return {"today_delivery_count": today_count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/delivery-logs/recent")
def get_recent_delivery_logs(limit: int = 20, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取最近发货日志（真实发货事件，含失败原因）"""
    try:
        from db_manager import db_manager

        def extract_spec_mode_context(reason: str):
            reason_text = (reason or '').strip()
            context = {
                'order_spec_mode': None,
                'rule_spec_mode': None,
                'item_config_mode': None
            }

            pattern = re.compile(r'\[(?:[^\]]*?)(order_spec_mode=[^\],]+|rule_spec_mode=[^\],]+|item_config_mode=[^\],]+)(?:[^\]]*?)\]$')
            if not reason_text or '[' not in reason_text or ']' not in reason_text:
                return reason_text, context

            bracket_start = reason_text.rfind('[')
            bracket_end = reason_text.rfind(']')
            if bracket_start == -1 or bracket_end == -1 or bracket_end < bracket_start:
                return reason_text, context

            suffix = reason_text[bracket_start:bracket_end + 1]
            if not pattern.search(suffix):
                return reason_text, context

            body = suffix[1:-1]
            for part in body.split(','):
                key, _, value = part.strip().partition('=')
                if key in context and value:
                    context[key] = value.strip()

            cleaned_reason = reason_text[:bracket_start].rstrip()
            return cleaned_reason or reason_text, context

        def is_redundant_skip_log(log: Dict[str, Any], successful_orders: set):
            if str(log.get('status') or '').lower() != 'skipped':
                return False

            reason_text = str(log.get('reason') or '').strip()
            order_id = str(log.get('order_id') or '').strip()
            if not order_id or order_id not in successful_orders:
                return False

            redundant_reasons = {
                '获取锁后发现订单已处理，跳过发货',
                '订单延迟锁持有中，跳过发货',
                '订单在冷却期内，跳过发货',
            }
            return reason_text in redundant_reasons

        user_id = current_user['user_id']
        safe_limit = max(1, min(int(limit), 200))
        raw_logs = db_manager.get_recent_delivery_logs(user_id=user_id, limit=min(safe_limit * 3, 600))
        successful_orders = {
            str(log.get('order_id') or '').strip()
            for log in raw_logs
            if str(log.get('status') or '').lower() == 'success' and str(log.get('order_id') or '').strip()
        }

        logs = []
        for log in raw_logs:
            cleaned_reason, context = extract_spec_mode_context(log.get('reason'))
            log['reason'] = cleaned_reason
            log.update(context)
            if is_redundant_skip_log(log, successful_orders):
                continue
            logs.append(log)
            if len(logs) >= safe_limit:
                break
        return {"logs": logs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/delivery-rules")
def create_delivery_rule(rule_data: dict, current_user: Dict[str, Any] = Depends(get_current_user)):
    """创建新发货规则"""
    try:
        from db_manager import db_manager
        user_id = current_user['user_id']
        card_id = rule_data.get('card_id')

        if card_id is not None:
            card = db_manager.get_card_by_id(card_id, user_id)
            if not card:
                raise HTTPException(status_code=404, detail="卡券不存在")

        rule_id = db_manager.create_delivery_rule(
            keyword=rule_data.get('keyword'),
            card_id=card_id,
            delivery_count=rule_data.get('delivery_count', 1),
            enabled=rule_data.get('enabled', True),
            description=rule_data.get('description'),
            user_id=user_id
        )
        return {"id": rule_id, "message": "发货规则创建成功"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/delivery-rules/{rule_id}")
def get_delivery_rule(rule_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取单个发货规则详情"""
    try:
        from db_manager import db_manager
        user_id = current_user['user_id']
        rule = db_manager.get_delivery_rule_by_id(rule_id, user_id)
        if rule:
            return rule
        else:
            raise HTTPException(status_code=404, detail="发货规则不存在")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/delivery-rules/{rule_id}")
def update_delivery_rule(rule_id: int, rule_data: dict, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新发货规则"""
    try:
        from db_manager import db_manager
        user_id = current_user['user_id']
        card_id = rule_data.get('card_id')

        if card_id is not None:
            card = db_manager.get_card_by_id(card_id, user_id)
            if not card:
                raise HTTPException(status_code=404, detail="卡券不存在")

        success = db_manager.update_delivery_rule(
            rule_id=rule_id,
            keyword=rule_data.get('keyword'),
            card_id=card_id,
            delivery_count=rule_data.get('delivery_count', 1),
            enabled=rule_data.get('enabled', True),
            description=rule_data.get('description'),
            user_id=user_id
        )
        if success:
            return {"message": "发货规则更新成功"}
        else:
            raise HTTPException(status_code=404, detail="发货规则不存在")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/cards/{card_id}")
def delete_card(card_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    """删除卡券"""
    try:
        from db_manager import db_manager
        user_id = current_user['user_id']
        success = db_manager.delete_card(card_id, user_id)
        if success:
            return {"message": "卡券删除成功"}
        else:
            raise HTTPException(status_code=404, detail="卡券不存在")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/delivery-rules/{rule_id}")
def delete_delivery_rule(rule_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    """删除发货规则"""
    try:
        from db_manager import db_manager
        user_id = current_user['user_id']
        success = db_manager.delete_delivery_rule(rule_id, user_id)
        if success:
            return {"message": "发货规则删除成功"}
        else:
            raise HTTPException(status_code=404, detail="发货规则不存在")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 备份和恢复 API ====================

@app.get("/backup/export")
def export_backup(current_user: Dict[str, Any] = Depends(get_current_user)):
    """导出用户备份"""
    try:
        from db_manager import db_manager
        user_id = current_user['user_id']
        username = current_user['username']

        # 导出当前用户的数据
        backup_data = db_manager.export_backup(user_id)

        # 生成文件名
        import datetime
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"xianyu_backup_{username}_{timestamp}.json"

        # 返回JSON响应，设置下载头
        response = JSONResponse(content=backup_data)
        response.headers["Content-Disposition"] = f"attachment; filename={filename}"
        response.headers["Content-Type"] = "application/json"

        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"导出备份失败: {str(e)}")


@app.post("/backup/import")
def import_backup(file: UploadFile = File(...), current_user: Dict[str, Any] = Depends(get_current_user)):
    """导入用户备份"""
    try:
        # 验证文件类型
        if not file.filename.endswith('.json'):
            raise HTTPException(status_code=400, detail="只支持JSON格式的备份文件")

        # 读取文件内容
        content = file.file.read()
        backup_data = json.loads(content.decode('utf-8'))

        # 导入备份到当前用户
        from db_manager import db_manager
        user_id = current_user['user_id']
        success = db_manager.import_backup(backup_data, user_id)

        if success:
            # 备份导入成功后，刷新 CookieManager 的内存缓存
            import cookie_manager
            if cookie_manager.manager:
                try:
                    cookie_manager.manager.reload_from_db()
                    logger.info("备份导入后已刷新 CookieManager 缓存")
                except Exception as e:
                    logger.error(f"刷新 CookieManager 缓存失败: {e}")

            return {"message": "备份导入成功"}
        else:
            raise HTTPException(status_code=400, detail="备份导入失败")

    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="备份文件格式无效")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"导入备份失败: {str(e)}")


@app.post("/system/reload-cache")
def reload_cache(current_user: Dict[str, Any] = Depends(get_current_user)):
    """重新加载系统缓存（用于手动刷新数据）"""
    try:
        import cookie_manager
        if cookie_manager.manager:
            success = cookie_manager.manager.reload_from_db()
            if success:
                return {"message": "系统缓存已刷新", "success": True}
            else:
                raise HTTPException(status_code=500, detail="缓存刷新失败")
        else:
            raise HTTPException(status_code=500, detail="CookieManager 未初始化")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"刷新缓存失败: {str(e)}")


# ==================== 商品管理 API ====================

@app.get("/items")
def get_all_items(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取当前用户的所有商品信息"""
    try:
        # 只返回当前用户的商品信息
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        all_items = []
        for cookie_id in user_cookies.keys():
            items = db_manager.get_items_by_cookie(cookie_id)
            all_items.extend(items)

        return {"items": all_items}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取商品信息失败: {str(e)}")


# ==================== 商品搜索 API ====================

class ItemSearchRequest(BaseModel):
    keyword: str
    page: int = 1
    page_size: int = 20

class ItemSearchMultipleRequest(BaseModel):
    keyword: str
    total_pages: int = 1

class GoofishLinkParseRequest(BaseModel):
    cookie_id: str
    url: str
    page_number: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=50)


class GoofishItemView(BaseModel):
    item_id: str = ""
    category_id: str = ""
    title: str = ""
    description: str = ""
    copywriting: str = ""
    price: str = ""
    images: List[str] = Field(default_factory=list)
    main_image: str = ""
    item_url: str = ""


class GoofishShopItemsView(BaseModel):
    user_id: str
    page_number: int
    page_size: int
    current_count: int
    has_more: bool
    items: List[Dict[str, Any]]


class GoofishLinkParseResponse(BaseModel):
    success: bool
    link_type: Literal["item", "shop"]
    parsed: Dict[str, str]
    data: Dict[str, Any]


class GoofishReplicateStartRequest(BaseModel):
    cookie_id: str
    source_item_id: Optional[str] = ""
    source_url: Optional[str] = ""
    title: Optional[str] = ""
    description: Optional[str] = ""
    price: Optional[str] = ""
    dry_run: bool = True


class GoofishReplicateStartResponse(BaseModel):
    success: bool
    session_id: str


class GoofishReplicateCheckResponse(BaseModel):
    success: bool
    status: Literal["pending", "running", "ready_manual_publish", "failed"]
    message: str = ""
    target_url: str = ""


class GoofishReplicateLogsResponse(BaseModel):
    success: bool
    logs: List[Dict[str, Any]]


def _extract_first_query_value(query: Dict[str, List[str]], keys: List[str]) -> str:
    for key in keys:
        values = query.get(key)
        if values:
            value = str(values[0]).strip()
            if value:
                return value
    return ""


def _sanitize_numeric_id(raw_value: str) -> str:
    value = str(raw_value or "").strip()
    if not value:
        return ""
    if value.isdigit():
        return value
    match = re.search(r"\d{6,}", value)
    if match:
        return match.group(0)
    return value


def _normalize_goofish_asset_url(url_value: str) -> str:
    url_value = (url_value or "").strip()
    if not url_value:
        return ""
    if url_value.startswith("//"):
        return f"https:{url_value}"
    if url_value.startswith("/"):
        return f"https://www.goofish.com{url_value}"
    return url_value


def _parse_goofish_link(url_text: str) -> Dict[str, str]:
    candidate = (url_text or "").strip()
    if not candidate:
        raise HTTPException(status_code=400, detail="链接不能为空")

    parsed_url = urlparse(candidate)
    if not parsed_url.netloc and parsed_url.path.lower().startswith(("goofish.com/", "www.goofish.com/")):
        candidate = f"https://{candidate}"
        parsed_url = urlparse(candidate)
    host = (parsed_url.netloc or "").lower()
    path = (parsed_url.path or "").rstrip("/").lower()
    query = parse_qs(parsed_url.query or "")

    if host != "goofish.com" and not host.endswith(".goofish.com"):
        raise HTTPException(status_code=400, detail="仅支持 goofish.com 域名链接")

    if path == "/item":
        item_id_raw = _extract_first_query_value(query, ["id", "itemId", "item_id"])
        item_id = _sanitize_numeric_id(item_id_raw)
        if not item_id:
            raise HTTPException(status_code=400, detail="商品链接缺少 id/itemId/item_id 参数")
        if item_id != item_id_raw:
            logger.info(f"商品链接ID已自动纠正: {item_id_raw} -> {item_id}")
        return {
            "link_type": "item",
            "item_id": item_id,
            "user_id": "",
            "normalized_url": f"https://www.goofish.com/item?id={item_id}"
        }

    if path == "/personal":
        user_id_raw = _extract_first_query_value(query, ["userId", "user_id"])
        user_id = _sanitize_numeric_id(user_id_raw)
        if not user_id:
            raise HTTPException(status_code=400, detail="店铺链接缺少 userId/user_id 参数")
        if user_id != user_id_raw:
            logger.info(f"店铺链接userId已自动纠正: {user_id_raw} -> {user_id}")
        return {
            "link_type": "shop",
            "item_id": "",
            "user_id": user_id,
            "normalized_url": f"https://www.goofish.com/personal?userId={user_id}"
        }

    raise HTTPException(status_code=400, detail="仅支持 /item 与 /personal 链接")


def _derive_has_more(shop_result: Dict[str, Any], page_size: int, current_count: int) -> bool:
    raw_data = shop_result.get("raw_data", {}) if isinstance(shop_result, dict) else {}
    if isinstance(raw_data, dict):
        for key in ("hasMore", "hasNext", "more"):
            if key in raw_data:
                return bool(raw_data.get(key))

        total_pages = raw_data.get("totalPage") or raw_data.get("totalPages")
        current_page = raw_data.get("pageNumber") or shop_result.get("page_number", 1)
        try:
            if total_pages is not None:
                return int(current_page) < int(total_pages)
        except (ValueError, TypeError):
            pass

    return current_count >= page_size


def _build_goofish_copywriting(title: str, description: str) -> str:
    title_text = str(title or "").strip()
    desc_text = str(description or "").strip()
    if title_text and desc_text:
        return f"{title_text}\n{desc_text}"
    return title_text or desc_text


def _resolve_replicate_source_item(source_item_id: str, source_url: str) -> Dict[str, str]:
    item_id_raw = str(source_item_id or "").strip()
    item_id = _sanitize_numeric_id(item_id_raw)
    url_text = str(source_url or "").strip()

    if item_id:
        if item_id != item_id_raw:
            logger.info(f"复刻来源 source_item_id 已自动纠正: {item_id_raw} -> {item_id}")
        normalized_url = url_text if url_text else f"https://www.goofish.com/item?id={item_id}"
        return {
            "item_id": item_id,
            "normalized_url": normalized_url
        }

    if not url_text:
        raise HTTPException(status_code=400, detail="source_item_id 与 source_url 不能同时为空")

    parsed = _parse_goofish_link(url_text)
    if parsed.get("link_type") != "item":
        raise HTTPException(status_code=400, detail="source_url 必须是商品链接；店铺场景请从店铺商品卡片点击复刻")

    return {
        "item_id": parsed.get("item_id", ""),
        "normalized_url": parsed.get("normalized_url", url_text),
    }


def _build_replicate_item_payload(
    item_view: Dict[str, Any],
    normalized_source_url: str,
    title_override: str = "",
    description_override: str = "",
    price_override: str = "",
    dry_run: bool = True,
) -> Dict[str, Any]:
    source_title = str(item_view.get("title") or "").strip()
    source_description = str(item_view.get("description") or "").strip()
    source_price = str(item_view.get("price") or "").strip()
    title = str(title_override or source_title or "").strip()
    description = str(description_override or source_description or "").strip()
    price = str(price_override or source_price or "").strip()
    category_id = str(item_view.get("category_id") or "").strip()
    item_id = str(item_view.get("item_id") or "").strip()

    images = item_view.get("images") or []
    if not isinstance(images, list):
        images = []
    normalized_images: List[str] = []
    main_image = _normalize_goofish_asset_url(str(item_view.get("main_image") or ""))
    if main_image and main_image not in normalized_images:
        normalized_images.append(main_image)
    for img in images:
        normalized = _normalize_goofish_asset_url(str(img or ""))
        if normalized and normalized not in normalized_images:
            normalized_images.append(normalized)

    item_url = str(item_view.get("item_url") or "").strip()
    if not item_url:
        item_url = normalized_source_url or (f"https://www.goofish.com/item?id={item_id}" if item_id else "")
    item_url = _normalize_goofish_asset_url(item_url)
    if item_url and not item_url.startswith(("http://", "https://")):
        item_url = f"https://www.goofish.com/item?id={item_id}" if item_id else ""

    source_url = _normalize_goofish_asset_url(str(normalized_source_url or "").strip())
    if source_url and not source_url.startswith(("http://", "https://")):
        source_url = ""
    if not source_url:
        source_url = item_url or (f"https://www.goofish.com/item?id={item_id}" if item_id else "")

    return {
        "item_id": item_id,
        "category_id": category_id,
        "title": title,
        "description": description,
        "copywriting": _build_goofish_copywriting(title, description),
        "price": price,
        "source_price": source_price,
        "images": normalized_images,
        "main_image": normalized_images[0] if normalized_images else "",
        "item_url": item_url,
        "source_url": source_url,
        "dry_run": bool(dry_run),
        "draft": {
            "title": title,
            "description": description,
            "price": price,
            "preferred_image_urls": normalized_images,
        },
        "item": {
            "title": source_title,
            "description": source_description,
            "price": source_price,
            "image_urls": normalized_images,
            "link": item_url,
            "keyword": source_title,
            "item_id": item_id,
            "category_id": category_id,
        },
    }


async def _update_goofish_replicate_session(
    session_id: str,
    *,
    status: Optional[str] = None,
    message: Optional[str] = None,
    target_url: Optional[str] = None,
    publisher: Any = None,
    close_task: Any = None,
) -> None:
    async with goofish_replicate_lock:
        session = goofish_replicate_sessions.get(session_id)
        if not session:
            return
        if status is not None:
            session["status"] = status
        if message is not None:
            session["message"] = message
        if target_url is not None:
            session["target_url"] = target_url
        if publisher is not None:
            session["publisher"] = publisher
        if close_task is not None:
            session["close_task"] = close_task
        session["updated_at"] = time.time()


def _build_goofish_replicate_check_payload(session: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "success": True,
        "status": session.get("status", "failed"),
        "message": session.get("message", ""),
        "target_url": session.get("target_url", ""),
    }


async def _auto_close_goofish_replicate_runtime(session_id: str, delay_seconds: int = 1200) -> None:
    await asyncio.sleep(max(60, int(delay_seconds or 1200)))
    publisher = None
    async with goofish_replicate_lock:
        session = goofish_replicate_sessions.get(session_id)
        if not session:
            return
        publisher = session.get("publisher")
        session["publisher"] = None
        session["close_task"] = None
    if publisher:
        try:
            await publisher.close()
        except Exception as close_err:
            logger.warning(f"自动关闭复刻浏览器失败: {close_err}")


async def _run_goofish_replicate_session(
    session_id: str,
    user_id: int,
    cookie_id: str,
    cookies_str: str,
    item_payload: Dict[str, Any],
    log_id: Optional[int],
) -> None:
    publisher = None
    try:
        await _update_goofish_replicate_session(session_id, status="running", message="准备中：启动复刻会话")
        if log_id:
            db_manager.update_goofish_replicate_log_status(log_id, "running", "准备中：启动复刻会话")

        from utils.goofish_replicate_publisher import GoofishReplicatePublisher

        publisher = GoofishReplicatePublisher(cookies_str, cookie_id=cookie_id, headless=False)

        async def _progress_callback(msg: str):
            await _update_goofish_replicate_session(session_id, status="running", message=msg)
            if log_id:
                db_manager.update_goofish_replicate_log_status(log_id, "running", str(msg or ""))

        result = await publisher.replicate(item_payload, progress_callback=_progress_callback)
        target_url = str(result.get("target_url") or "")
        ready_message = str(result.get("message") or "已完成自动填充，请人工确认发布")
        close_task = asyncio.create_task(_auto_close_goofish_replicate_runtime(session_id, delay_seconds=1200))

        await _update_goofish_replicate_session(
            session_id,
            status="ready_manual_publish",
            message=ready_message,
            target_url=target_url,
            publisher=publisher,
            close_task=close_task,
        )
        if log_id:
            db_manager.update_goofish_replicate_log_status(log_id, "ready_manual_publish", ready_message, target_url=target_url)
        publisher = None
    except Exception as e:
        error_message = str(e)
        # 统一类目失败提示，便于前端明确展示
        if "类目" in error_message:
            error_message = "类目自动带出失败，请人工处理"
        failed_target_url = ""
        keep_runtime_for_manual = False
        try:
            if publisher and getattr(publisher, "page", None):
                failed_target_url = str(getattr(publisher.page, "url", "") or "")
                if not failed_target_url:
                    failed_target_url = str(getattr(publisher, "PUBLISH_URL", "") or "")
                keep_runtime_for_manual = True
        except Exception:
            keep_runtime_for_manual = False

        if keep_runtime_for_manual:
            failed_message = f"{error_message}。已保留当前页面，请手动补充后自行发布"
            close_task = asyncio.create_task(_auto_close_goofish_replicate_runtime(session_id, delay_seconds=7200))
            await _update_goofish_replicate_session(
                session_id,
                status="failed",
                message=failed_message,
                target_url=failed_target_url,
                publisher=publisher,
                close_task=close_task,
            )
            if log_id:
                db_manager.update_goofish_replicate_log_status(log_id, "failed", failed_message, target_url=failed_target_url)
            publisher = None
        else:
            await _update_goofish_replicate_session(session_id, status="failed", message=error_message)
            if log_id:
                db_manager.update_goofish_replicate_log_status(log_id, "failed", error_message)
    finally:
        if publisher:
            try:
                await publisher.close()
            except Exception:
                pass
        async with goofish_replicate_lock:
            if goofish_replicate_active_users.get(user_id) == session_id:
                del goofish_replicate_active_users[user_id]


@app.post("/goofish/link/parse")
async def parse_goofish_link(
    request: GoofishLinkParseRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """解析闲鱼商品链接或店铺链接（只读）。"""
    user_id = current_user["user_id"]
    user_cookies = db_manager.get_all_cookies(user_id) or {}
    if request.cookie_id not in user_cookies:
        raise HTTPException(status_code=403, detail="无权访问该 cookie_id")

    cookies_str = (user_cookies.get(request.cookie_id) or "").strip()
    if not cookies_str:
        raise HTTPException(status_code=400, detail="指定账号 Cookie 为空")

    parsed = _parse_goofish_link(request.url)
    parsed_meta = {
        "item_id": parsed.get("item_id", ""),
        "user_id": parsed.get("user_id", ""),
        "normalized_url": parsed.get("normalized_url", "")
    }

    from XianyuAutoAsync import XianyuLive
    xianyu_instance = XianyuLive(cookies_str, request.cookie_id)
    try:
        if parsed["link_type"] == "item":
            item_id = parsed["item_id"]
            detail_response = await xianyu_instance.get_item_info(item_id)
            if isinstance(detail_response, dict) and detail_response.get("error"):
                raise HTTPException(status_code=502, detail=f"商品解析失败: {detail_response['error']}")

            item_view = xianyu_instance.build_item_view_from_detail_response(
                detail_response=detail_response or {},
                item_id=item_id,
                fallback_url=parsed["normalized_url"]
            )
            description = item_view.get("description", "").strip()
            copywriting = item_view.get("title", "").strip()
            if description:
                copywriting = f"{copywriting}\n{description}" if copywriting else description
            item_view["copywriting"] = copywriting

            return {
                "success": True,
                "link_type": "item",
                "parsed": parsed_meta,
                "data": item_view
            }

        shop_result = await xianyu_instance.get_item_list_info(
            page_number=request.page_number,
            page_size=request.page_size,
            target_user_id=parsed["user_id"],
            save_to_db=False,
            verbose_log=False
        )
        if shop_result.get("error"):
            raise HTTPException(status_code=502, detail=f"店铺目录解析失败: {shop_result['error']}")

        raw_items = shop_result.get("items", []) or []
        mapped_items: List[Dict[str, Any]] = []
        for item in raw_items:
            item_id = str(item.get("id", "") or "")
            pic_info = item.get("pic_info", {}) or {}
            image_url = _normalize_goofish_asset_url(pic_info.get("picUrl", ""))
            detail_url = _normalize_goofish_asset_url(str(item.get("detail_url", "") or ""))
            if not detail_url or not detail_url.startswith(("http://", "https://")):
                detail_url = f"https://www.goofish.com/item?id={item_id}" if item_id else ""

            mapped_items.append({
                "id": item_id,
                "item_id": item_id,
                "category_id": str(item.get("category_id", "") or ""),
                "title": str(item.get("title", "") or ""),
                "price": str(item.get("price", "") or ""),
                "price_text": str(item.get("price_text", "") or ""),
                "main_image": image_url,
                "item_url": detail_url
            })

        current_count = int(shop_result.get("current_count", len(mapped_items)) or 0)
        has_more = _derive_has_more(shop_result, request.page_size, current_count)

        return {
            "success": True,
            "link_type": "shop",
            "parsed": parsed_meta,
            "data": {
                "user_id": parsed["user_id"],
                "page_number": request.page_number,
                "page_size": request.page_size,
                "current_count": current_count,
                "has_more": has_more,
                "items": mapped_items
            }
        }
    finally:
        try:
            await xianyu_instance.close_session()
        except Exception:
            pass


@app.post("/goofish/replicate/start", response_model=GoofishReplicateStartResponse)
async def start_goofish_replicate(
    request: GoofishReplicateStartRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """启动闲鱼复刻发布会话（半自动，不自动点击发布）。"""
    user_id = int(current_user["user_id"])
    user_cookies = db_manager.get_all_cookies(user_id) or {}
    if request.cookie_id not in user_cookies:
        raise HTTPException(status_code=403, detail="无权访问该 cookie_id")

    cookies_str = str(user_cookies.get(request.cookie_id) or "").strip()
    if not cookies_str:
        raise HTTPException(status_code=400, detail="指定账号 Cookie 为空")

    async with goofish_replicate_lock:
        active_session_id = goofish_replicate_active_users.get(user_id)
        if active_session_id:
            active_session = goofish_replicate_sessions.get(active_session_id, {})
            if active_session.get("status") in {"pending", "running"}:
                raise HTTPException(status_code=409, detail="已有复刻任务在执行，请稍后重试")
            goofish_replicate_active_users.pop(user_id, None)

    source_meta = _resolve_replicate_source_item(request.source_item_id, request.source_url)
    source_item_id = str(source_meta.get("item_id") or "").strip()
    source_url = str(source_meta.get("normalized_url") or "").strip()
    if not source_item_id:
        raise HTTPException(status_code=400, detail="无法解析来源商品ID")

    from XianyuAutoAsync import XianyuLive
    xianyu_instance = XianyuLive(cookies_str, request.cookie_id)
    try:
        detail_response = await xianyu_instance.get_item_info(source_item_id)
        if isinstance(detail_response, dict) and detail_response.get("error"):
            raise HTTPException(status_code=502, detail=f"来源商品详情获取失败: {detail_response['error']}")

        item_view = xianyu_instance.build_item_view_from_detail_response(
            detail_response=detail_response or {},
            item_id=source_item_id,
            fallback_url=source_url,
        )
    finally:
        try:
            await xianyu_instance.close_session()
        except Exception:
            pass

    item_payload = _build_replicate_item_payload(
        item_view=item_view,
        normalized_source_url=source_url,
        title_override=str(request.title or "").strip(),
        description_override=str(request.description or "").strip(),
        price_override=str(request.price or "").strip(),
        dry_run=bool(request.dry_run),
    )

    source_url_for_log = str(item_payload.get("source_url") or source_url or "").strip()
    log_id = db_manager.create_goofish_replicate_log(
        user_id=user_id,
        cookie_id=request.cookie_id,
        source_url=source_url_for_log,
        source_item_id=source_item_id,
        status="pending",
        message="准备中：等待执行",
    )

    session_id = secrets.token_urlsafe(18)
    session_record = {
        "session_id": session_id,
        "user_id": user_id,
        "cookie_id": request.cookie_id,
        "source_url": source_url_for_log,
        "source_item_id": source_item_id,
        "status": "pending",
        "message": "准备中：等待执行",
        "target_url": "",
        "log_id": log_id,
        "created_at": time.time(),
        "updated_at": time.time(),
        "publisher": None,
        "close_task": None,
    }

    async with goofish_replicate_lock:
        goofish_replicate_sessions[session_id] = session_record
        goofish_replicate_active_users[user_id] = session_id

    task = asyncio.create_task(
        _run_goofish_replicate_session(
            session_id=session_id,
            user_id=user_id,
            cookie_id=request.cookie_id,
            cookies_str=cookies_str,
            item_payload=item_payload,
            log_id=log_id,
        )
    )
    async with goofish_replicate_lock:
        if session_id in goofish_replicate_sessions:
            goofish_replicate_sessions[session_id]["task"] = task

    return {
        "success": True,
        "session_id": session_id
    }


@app.get("/goofish/replicate/check/{session_id}", response_model=GoofishReplicateCheckResponse)
async def check_goofish_replicate(
    session_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """查询复刻会话执行状态。"""
    user_id = int(current_user["user_id"])
    async with goofish_replicate_lock:
        session = goofish_replicate_sessions.get(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在或已过期")
        if int(session.get("user_id", 0)) != user_id:
            raise HTTPException(status_code=403, detail="无权访问该复刻会话")
        return _build_goofish_replicate_check_payload(session)


@app.get("/goofish/replicate/logs", response_model=GoofishReplicateLogsResponse)
async def get_goofish_replicate_logs(
    limit: int = 20,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """获取当前用户最近复刻执行记录。"""
    user_id = int(current_user["user_id"])
    safe_limit = max(1, min(20, int(limit or 20)))
    logs = db_manager.get_goofish_replicate_logs(user_id=user_id, limit=safe_limit)
    return {
        "success": True,
        "logs": logs
    }


@app.post("/items/search")
async def search_items(
    search_request: ItemSearchRequest,
    current_user: Optional[Dict[str, Any]] = Depends(get_current_user_optional)
):
    """搜索闲鱼商品"""
    user_info = f"【{current_user.get('username', 'unknown')}#{current_user.get('user_id', 'unknown')}】" if current_user else "【未登录】"

    try:
        logger.info(f"{user_info} 开始单页搜索: 关键词='{search_request.keyword}', 页码={search_request.page}, 每页={search_request.page_size}")

        from utils.item_search import search_xianyu_items

        # 执行搜索
        result = await search_xianyu_items(
            keyword=search_request.keyword,
            page=search_request.page,
            page_size=search_request.page_size
        )

        # 检查是否有错误
        has_error = result.get("error")
        items_count = len(result.get("items", []))

        logger.info(f"{user_info} 单页搜索完成: 获取到 {items_count} 条数据" +
                   (f", 错误: {has_error}" if has_error else ""))

        response_data = {
            "success": True,
            "data": result.get("items", []),
            "total": result.get("total", 0),
            "page": search_request.page,
            "page_size": search_request.page_size,
            "keyword": search_request.keyword,
            "is_real_data": result.get("is_real_data", False),
            "source": result.get("source", "unknown")
        }

        # 如果有错误信息，也包含在响应中
        if has_error:
            response_data["error"] = has_error

        return response_data

    except Exception as e:
        error_msg = str(e)
        logger.error(f"{user_info} 商品搜索失败: {error_msg}")
        raise HTTPException(status_code=500, detail=f"商品搜索失败: {error_msg}")


@app.get("/cookies/check")
async def check_valid_cookies(
    current_user: Optional[Dict[str, Any]] = Depends(get_current_user_optional)
):
    """检查是否有有效的cookies账户（必须是启用状态）"""
    try:
        if cookie_manager.manager is None:
            return {
                "success": True,
                "hasValidCookies": False,
                "validCount": 0,
                "enabledCount": 0,
                "totalCount": 0
            }

        from db_manager import db_manager

        # 获取所有cookies
        all_cookies = db_manager.get_all_cookies()

        # 检查启用状态和有效性
        valid_cookies = []
        enabled_cookies = []

        for cookie_id, cookie_value in all_cookies.items():
            # 检查是否启用
            is_enabled = cookie_manager.manager.get_cookie_status(cookie_id)
            if is_enabled:
                enabled_cookies.append(cookie_id)
                # 检查是否有效（长度大于50）
                if len(cookie_value) > 50:
                    valid_cookies.append(cookie_id)

        return {
            "success": True,
            "hasValidCookies": len(valid_cookies) > 0,
            "validCount": len(valid_cookies),
            "enabledCount": len(enabled_cookies),
            "totalCount": len(all_cookies)
        }

    except Exception as e:
        logger.error(f"检查cookies失败: {str(e)}")
        return {
            "success": False,
            "hasValidCookies": False,
            "error": str(e)
        }

@app.post("/items/search_multiple")
async def search_multiple_pages(
    search_request: ItemSearchMultipleRequest,
    current_user: Optional[Dict[str, Any]] = Depends(get_current_user_optional)
):
    """搜索多页闲鱼商品"""
    user_info = f"【{current_user.get('username', 'unknown')}#{current_user.get('user_id', 'unknown')}】" if current_user else "【未登录】"

    try:
        logger.info(f"{user_info} 开始多页搜索: 关键词='{search_request.keyword}', 页数={search_request.total_pages}")

        from utils.item_search import search_multiple_pages_xianyu

        # 执行多页搜索
        result = await search_multiple_pages_xianyu(
            keyword=search_request.keyword,
            total_pages=search_request.total_pages
        )

        # 检查是否有错误
        has_error = result.get("error")
        items_count = len(result.get("items", []))

        logger.info(f"{user_info} 多页搜索完成: 获取到 {items_count} 条数据" +
                   (f", 错误: {has_error}" if has_error else ""))

        response_data = {
            "success": True,
            "data": result.get("items", []),
            "total": result.get("total", 0),
            "total_pages": search_request.total_pages,
            "keyword": search_request.keyword,
            "is_real_data": result.get("is_real_data", False),
            "is_fallback": result.get("is_fallback", False),
            "source": result.get("source", "unknown")
        }

        # 如果有错误信息，也包含在响应中
        if has_error:
            response_data["error"] = has_error

        return response_data

    except Exception as e:
        error_msg = str(e)
        logger.error(f"{user_info} 多页商品搜索失败: {error_msg}")
        raise HTTPException(status_code=500, detail=f"多页商品搜索失败: {error_msg}")



@app.get("/items/cookie/{cookie_id}")
def get_items_by_cookie(cookie_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取指定Cookie的商品信息"""
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限访问该Cookie")

        items = db_manager.get_items_by_cookie(cookie_id)
        return {"items": items}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取商品信息失败: {str(e)}")


@app.get("/items/{cookie_id}/{item_id}")
def get_item_detail(cookie_id: str, item_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取商品详情"""
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限访问该Cookie")

        item = db_manager.get_item_info(cookie_id, item_id)
        if not item:
            raise HTTPException(status_code=404, detail="商品不存在")
        return {"item": item}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取商品详情失败: {str(e)}")


class ItemDetailUpdate(BaseModel):
    item_detail: str


@app.put("/items/{cookie_id}/{item_id}")
def update_item_detail(
    cookie_id: str,
    item_id: str,
    update_data: ItemDetailUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """更新商品详情"""
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        success = db_manager.update_item_detail(cookie_id, item_id, update_data.item_detail)
        if success:
            return {"message": "商品详情更新成功"}
        else:
            raise HTTPException(status_code=400, detail="更新失败")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新商品详情失败: {str(e)}")


@app.delete("/items/{cookie_id}/{item_id}")
def delete_item_info(
    cookie_id: str,
    item_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """删除商品信息"""
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        success = db_manager.delete_item_info(cookie_id, item_id)
        if success:
            return {"message": "商品信息删除成功"}
        else:
            raise HTTPException(status_code=404, detail="商品信息不存在")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除商品信息异常: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


class BatchDeleteRequest(BaseModel):
    items: List[dict]  # [{"cookie_id": "xxx", "item_id": "yyy"}, ...]


class AIReplySettings(BaseModel):
    ai_enabled: bool
    model_name: str = "qwen-plus"
    api_key: str = ""
    base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    api_type: str = ""
    max_discount_percent: int = 10
    max_discount_amount: int = 100
    max_bargain_rounds: int = 3
    kb_enabled: bool = False
    kb_top_k: int = Field(default=3, ge=1, le=10)
    kb_selected_doc_ids: str = ""
    web_search_enabled: bool = False
    web_search_top_k: int = Field(default=3, ge=1, le=8)
    web_search_timeout_sec: int = Field(default=6, ge=3, le=20)
    custom_prompts: str = ""
    agent_mode: bool = False


class AIConfigPreset(BaseModel):
    preset_name: str
    model_name: str
    api_key: str = ""
    base_url: str = ""
    api_type: str = ""


class AIKBDocumentPayload(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    content: str = Field(..., min_length=1, max_length=50000)
    enabled: bool = True


class AIKBSearchPayload(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    top_k: int = Field(default=3, ge=1, le=10)


class AIModelDiscoverPayload(BaseModel):
    base_url: str = Field(..., min_length=1, max_length=1000)
    api_key: str = Field(..., min_length=1, max_length=2048)
    api_type: str = Field(default="", max_length=64)


class AIWebSearchTestPayload(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    top_k: Optional[int] = Field(default=None, ge=1, le=8)
    timeout_sec: Optional[int] = Field(default=None, ge=3, le=20)


@app.delete("/items/batch")
def batch_delete_items(
    request: BatchDeleteRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """批量删除商品信息"""
    try:
        if not request.items:
            raise HTTPException(status_code=400, detail="删除列表不能为空")

        success_count = db_manager.batch_delete_item_info(request.items)
        total_count = len(request.items)

        return {
            "message": f"批量删除完成",
            "success_count": success_count,
            "total_count": total_count,
            "failed_count": total_count - success_count
        }
    except Exception as e:
        logger.error(f"批量删除商品信息异常: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


# ==================== AI回复管理API ====================

@app.get("/ai-reply-settings/{cookie_id}")
def get_ai_reply_settings(cookie_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取指定账号的AI回复设置"""
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限访问该Cookie")

        settings = db_manager.get_ai_reply_settings(cookie_id)
        return settings
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取AI回复设置异常: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


@app.put("/ai-reply-settings/{cookie_id}")
def update_ai_reply_settings(cookie_id: str, settings: AIReplySettings, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新指定账号的AI回复设置"""
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        # 保存设置
        settings_dict = settings.dict()
        success = db_manager.save_ai_reply_settings(cookie_id, settings_dict)

        if success:

            # 如果启用了AI回复，记录日志
            if settings.ai_enabled:
                logger.info(f"账号 {cookie_id} 启用AI回复")
            else:
                logger.info(f"账号 {cookie_id} 禁用AI回复")

            return {"message": "AI回复设置更新成功"}
        else:
            raise HTTPException(status_code=400, detail="更新失败")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新AI回复设置异常: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


@app.get("/ai-reply-settings")
def get_all_ai_reply_settings(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取当前用户所有账号的AI回复设置"""
    try:
        # 只返回当前用户的AI回复设置
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        all_settings = db_manager.get_all_ai_reply_settings()
        # 过滤只属于当前用户的设置
        user_settings = {cid: settings for cid, settings in all_settings.items() if cid in user_cookies}
        return user_settings
    except Exception as e:
        logger.error(f"获取所有AI回复设置异常: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


MODEL_DISCOVERY_PROVIDER_META: Dict[str, Dict[str, Any]] = {
    "openai": {
        "display": "OpenAI",
        "api_type": "openai",
        "base_url": "https://api.openai.com/v1",
        "key_hint": "通常以 sk- 开头",
        "sample_models": ["gpt-4o", "gpt-4o-mini", "o4-mini"],
    },
    "claude": {
        "display": "Claude (Anthropic)",
        "api_type": "anthropic",
        "base_url": "https://api.anthropic.com",
        "key_hint": "通常以 sk-ant- 开头",
        "sample_models": ["claude-3-5-sonnet", "claude-3-5-haiku"],
    },
    "deepseek": {
        "display": "DeepSeek",
        "api_type": "openai",
        "base_url": "https://api.deepseek.com/v1",
        "key_hint": "通常以 sk- 开头",
        "sample_models": ["deepseek-chat", "deepseek-reasoner (R1 满血)"],
    },
    "zhipu": {
        "display": "智谱 ChatGLM",
        "api_type": "openai",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "key_hint": "通常以 key 或 zhipu 相关前缀",
        "sample_models": ["glm-4-plus", "glm-4-air", "glm-4-flash"],
    },
    "doubao": {
        "display": "豆包 (火山方舟)",
        "api_type": "openai",
        "base_url": "https://ark.cn-beijing.volces.com/api/v3",
        "key_hint": "通常使用方舟 API Key",
        "sample_models": ["doubao 系列", "deepseek-r1 系列（方舟托管）"],
    },
    "dashscope": {
        "display": "阿里云 DashScope",
        "api_type": "openai",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "key_hint": "通常使用 DashScope API Key",
        "sample_models": ["qwen 系列", "deepseek-v3.2", "kimi-k2.5"],
    },
    "gemini": {
        "display": "Google Gemini",
        "api_type": "gemini",
        "base_url": "https://generativelanguage.googleapis.com",
        "key_hint": "通常以 AIza 开头",
        "sample_models": ["gemini-2.0-flash", "gemini-2.0-pro"],
    },
    "azure_openai": {
        "display": "Azure OpenAI",
        "api_type": "azure_openai",
        "base_url": "https://{resource}.openai.azure.com",
        "key_hint": "使用 Azure 资源密钥",
        "sample_models": ["由 Azure 部署名决定"],
    },
    "ollama": {
        "display": "Ollama",
        "api_type": "ollama",
        "base_url": "http://127.0.0.1:11434",
        "key_hint": "本地通常不需要 API Key",
        "sample_models": ["qwen2.5", "llama3.1", "deepseek-r1"],
    },
    "openai_compatible": {
        "display": "OpenAI 兼容接口",
        "api_type": "openai",
        "base_url": "https://your-endpoint/v1",
        "key_hint": "通常使用 Bearer Token",
        "sample_models": ["以供应商文档为准"],
    },
}


def _ensure_parsed_base_url(base_url: str):
    parsed = urlparse((base_url or "").strip())
    if not parsed.scheme or not parsed.netloc:
        raise HTTPException(status_code=400, detail="API地址格式不正确，请填写完整URL")
    return parsed


def _detect_model_provider(api_type: str, base_url: str, api_key: str) -> str:
    normalized = (api_type or "").strip().lower()
    if normalized == "dashscope":
        return "dashscope"
    if normalized in {"anthropic", "claude"}:
        return "claude"
    if normalized in {"gemini"}:
        return "gemini"
    if normalized in {"azure_openai"}:
        return "azure_openai"
    if normalized in {"ollama"}:
        return "ollama"

    parsed = _ensure_parsed_base_url(base_url)
    host = (parsed.netloc or "").lower()
    path = (parsed.path or "").lower()
    key = (api_key or "").lower()

    if "anthropic.com" in host or key.startswith("sk-ant-"):
        return "claude"
    if "generativelanguage.googleapis.com" in host:
        return "gemini"
    if "openai.azure.com" in host or "/openai/deployments/" in path:
        return "azure_openai"
    if "ollama" in host or host.endswith(":11434"):
        return "ollama"
    if "deepseek.com" in host:
        return "deepseek"
    if "bigmodel.cn" in host or "zhipu" in host:
        return "zhipu"
    if "volces.com" in host or "volcengineapi.com" in host or "doubao" in host:
        return "doubao"
    if "dashscope.aliyuncs.com" in host:
        return "dashscope"
    if "openai.com" in host:
        return "openai"
    return "openai_compatible"


def _provider_api_type(provider: str) -> str:
    return MODEL_DISCOVERY_PROVIDER_META.get(provider, MODEL_DISCOVERY_PROVIDER_META["openai_compatible"]).get("api_type", "openai")


def _safe_error_snippet(raw_text: str, limit: int = 240) -> str:
    text = (raw_text or "").strip().replace("\n", " ").replace("\r", " ")
    if len(text) <= limit:
        return text
    return f"{text[:limit]}..."


def _normalize_path_for_candidates(path: str) -> str:
    normalized = (path or "").strip()
    if not normalized:
        return ""
    if not normalized.startswith("/"):
        normalized = f"/{normalized}"
    normalized = normalized.rstrip("/")
    lowered = normalized.lower()
    for suffix in ("/chat/completions", "/responses", "/completions", "/messages"):
        if lowered.endswith(suffix):
            normalized = normalized[: -len(suffix)]
            break
    return normalized.rstrip("/")


def _build_absolute_url(parsed_url, path: str, query: str = "") -> str:
    normalized_path = path if path.startswith("/") else f"/{path}"
    return urlunparse((parsed_url.scheme, parsed_url.netloc, normalized_path, "", query, ""))


def _build_openai_compatible_model_urls(base_url: str, provider: str) -> List[str]:
    parsed = _ensure_parsed_base_url(base_url)
    normalized_path = _normalize_path_for_candidates(parsed.path or "")
    lowered = normalized_path.lower()
    candidates: List[str] = []

    def add(path: str):
        url = _build_absolute_url(parsed, path)
        if url not in candidates:
            candidates.append(url)

    if lowered.endswith("/models"):
        add(normalized_path)
    if lowered.endswith("/v1"):
        add(f"{normalized_path}/models")
    if lowered.endswith("/v3"):
        add(f"{normalized_path}/models")
    if lowered.endswith("/v4"):
        add(f"{normalized_path}/models")

    if "/v1/" in lowered:
        idx = lowered.find("/v1/")
        add(f"{normalized_path[:idx + 3]}/models")
    if "/api/v3/" in lowered:
        idx = lowered.find("/api/v3/")
        add(f"{normalized_path[:idx + 7]}/models")
    if "/api/paas/v4/" in lowered:
        idx = lowered.find("/api/paas/v4/")
        add(f"{normalized_path[:idx + 12]}/models")

    if normalized_path:
        add(f"{normalized_path}/models")
    add("/v1/models")
    add("/models")

    if provider == "doubao":
        add("/api/v3/models")
    if provider == "zhipu":
        add("/api/paas/v4/models")
    if provider == "dashscope":
        add("/compatible-mode/v1/models")

    return candidates


def _build_anthropic_models_url(base_url: str) -> str:
    parsed = _ensure_parsed_base_url(base_url)
    path = _normalize_path_for_candidates(parsed.path or "")
    if path.endswith("/v1"):
        target_path = f"{path}/models"
    elif path.endswith("/v1/models"):
        target_path = path
    else:
        target_path = "/v1/models"
    return _build_absolute_url(parsed, target_path)


def _build_gemini_models_url(base_url: str, api_key: str) -> str:
    parsed = _ensure_parsed_base_url(base_url)
    return _build_absolute_url(parsed, "/v1beta/models", query=urlencode({"key": api_key}))


def _build_azure_models_url(base_url: str) -> str:
    parsed = _ensure_parsed_base_url(base_url)
    existing_qs = parse_qs(parsed.query or "")
    api_version = (existing_qs.get("api-version") or ["2024-10-21"])[0]
    return _build_absolute_url(parsed, "/openai/models", query=urlencode({"api-version": api_version}))


def _build_ollama_tags_url(base_url: str) -> str:
    parsed = _ensure_parsed_base_url(base_url)
    path = _normalize_path_for_candidates(parsed.path or "")
    if path.endswith("/v1"):
        path = path[:-3]
    if not path:
        path = ""
    return _build_absolute_url(parsed, f"{path}/api/tags")


def _extract_models_from_payload(provider: str, payload: Dict[str, Any]) -> List[str]:
    model_ids: List[str] = []
    seen = set()

    def push(value: Any):
        name = str(value or "").strip()
        if not name:
            return
        if provider == "gemini" and "/" in name:
            name = name.split("/")[-1]
        if name and name not in seen:
            seen.add(name)
            model_ids.append(name)

    if provider == "gemini":
        for row in payload.get("models", []) or []:
            if isinstance(row, dict):
                push(row.get("name") or row.get("displayName"))
        return model_ids

    data = payload.get("data")
    if isinstance(data, list):
        for row in data:
            if isinstance(row, dict):
                push(row.get("id") or row.get("name"))
    if isinstance(payload.get("models"), list):
        for row in payload.get("models", []):
            if isinstance(row, dict):
                push(row.get("id") or row.get("name"))
            else:
                push(row)
    return model_ids


def _prioritize_models_for_provider(provider: str, model_ids: List[str]) -> List[str]:
    """按厂商偏好排序模型，优先把最可能可直接调用的模型放前面。"""
    if not model_ids:
        return []
    if provider != "doubao":
        return model_ids

    endpoint_models = [m for m in model_ids if str(m).lower().startswith("ep-")]
    non_endpoint_models = [m for m in model_ids if m not in endpoint_models]
    # 豆包优先接入点ID，避免前端自动选到账号无权限的公共模型名
    return endpoint_models + non_endpoint_models


def _enhance_ai_reply_error(cookie_id: str, raw_error: str) -> str:
    """将上游错误增强为可操作提示。"""
    message = str(raw_error or "").strip()
    if not message:
        return message

    try:
        settings = db_manager.get_ai_reply_settings(cookie_id) or {}
        base_url = str(settings.get("base_url") or "").lower()
    except Exception:
        base_url = ""

    is_doubao = ("volces.com" in base_url) or ("ark.cn-" in base_url)
    if is_doubao and "InvalidEndpointOrModel.NotFound" in message:
        return (
            f"{message}。建议：该豆包模型/接入点在当前账号不可用，请在方舟控制台确认模型已开通并改用可访问的模型ID，"
            f"优先使用推理接入点ID（通常以 ep- 开头）。"
        )

    return message


def _build_model_discovery_guide(provider: str) -> str:
    meta = MODEL_DISCOVERY_PROVIDER_META.get(provider, MODEL_DISCOVERY_PROVIDER_META["openai_compatible"])
    sample_models = "、".join(meta.get("sample_models", [])[:3]) or "请以供应商文档为准"
    return (
        f"识别厂商: {meta.get('display', provider)}; "
        f"建议API地址: {meta.get('base_url', '-')} ; "
        f"Key提示: {meta.get('key_hint', '-')}; "
        f"常见模型: {sample_models}"
    )


def _diagnose_request_exception(provider: str, exc: Exception) -> str:
    base_msg = _build_model_discovery_guide(provider)
    if isinstance(exc, requests.exceptions.Timeout):
        return f"拉取失败: 请求超时。{base_msg}"
    if isinstance(exc, requests.exceptions.SSLError):
        return f"拉取失败: SSL证书校验失败。{base_msg}"
    if isinstance(exc, requests.exceptions.ConnectionError):
        return f"拉取失败: 无法连接到API地址（域名/端口/代理可能异常）。{base_msg}"
    return f"拉取失败: 请求模型列表失败（{exc.__class__.__name__}）。{base_msg}"


def _diagnose_http_error(provider: str, status_code: int, response_text: str, tried_urls: List[str]) -> str:
    guide = _build_model_discovery_guide(provider)
    snippet = _safe_error_snippet(response_text)
    first_url = tried_urls[0] if tried_urls else "-"

    if status_code in (401, 403):
        return f"拉取失败: 鉴权失败(HTTP {status_code})，请检查 API Key 是否有效或权限不足。{guide}; 请求地址: {first_url}; 返回: {snippet}"
    if status_code == 404:
        return f"拉取失败: 模型列表端点不存在(HTTP 404)，API地址可能填成了聊天端点。{guide}; 尝试地址: {first_url}; 返回: {snippet}"
    if status_code == 429:
        return f"拉取失败: 请求过于频繁或额度不足(HTTP 429)。{guide}; 返回: {snippet}"
    if status_code >= 500:
        return f"拉取失败: 上游服务异常(HTTP {status_code})。{guide}; 返回: {snippet}"
    return f"拉取失败: HTTP {status_code}。{guide}; 返回: {snippet}"


def _can_fallback_manual_model_input(provider: str, http_errors: List[Dict[str, Any]]) -> bool:
    """部分厂商不稳定提供模型列表接口，允许回退为手动填写模型。"""
    if provider != "doubao":
        return False
    if not http_errors:
        return False
    status_codes = [int(row.get("status_code") or 0) for row in http_errors]
    return all(code in (404, 405) for code in status_codes)


@app.post("/ai-models/discover")
def discover_ai_models(payload: AIModelDiscoverPayload, current_user: Dict[str, Any] = Depends(get_current_user)):
    """根据当前API配置在线获取可用模型列表，并给出厂商级诊断信息。"""
    try:
        base_url = (payload.base_url or "").strip()
        api_key = (payload.api_key or "").strip()
        if not base_url:
            raise HTTPException(status_code=400, detail="缺少API地址")
        if not api_key:
            raise HTTPException(status_code=400, detail="缺少API密钥")

        provider = _detect_model_provider(payload.api_type, base_url, api_key)
        api_type = _provider_api_type(provider)
        provider_meta = MODEL_DISCOVERY_PROVIDER_META.get(provider, MODEL_DISCOVERY_PROVIDER_META["openai_compatible"])

        candidate_requests: List[Dict[str, Any]] = []
        if api_type == "gemini":
            candidate_requests.append({"url": _build_gemini_models_url(base_url, api_key), "headers": {}})
        elif api_type == "anthropic":
            candidate_requests.append({
                "url": _build_anthropic_models_url(base_url),
                "headers": {"x-api-key": api_key, "anthropic-version": "2023-06-01"},
            })
        elif api_type == "azure_openai":
            candidate_requests.append({"url": _build_azure_models_url(base_url), "headers": {"api-key": api_key}})
        elif api_type == "ollama":
            candidate_requests.append({"url": _build_ollama_tags_url(base_url), "headers": {}})
            for url in _build_openai_compatible_model_urls(base_url, provider):
                candidate_requests.append({"url": url, "headers": {"Authorization": f"Bearer {api_key}"}})
        else:
            for url in _build_openai_compatible_model_urls(base_url, provider):
                candidate_requests.append({"url": url, "headers": {"Authorization": f"Bearer {api_key}"}})

        tried_urls: List[str] = []
        request_exceptions: List[Exception] = []
        http_errors: List[Dict[str, Any]] = []

        for request_meta in candidate_requests:
            request_url = request_meta["url"]
            headers = request_meta.get("headers") or {}
            tried_urls.append(request_url)

            try:
                response = requests.get(request_url, headers=headers, timeout=12)
            except requests.RequestException as e:
                request_exceptions.append(e)
                continue

            if response.status_code >= 400:
                http_errors.append({
                    "status_code": response.status_code,
                    "response_text": response.text,
                    "url": request_url,
                })
                # 对明确鉴权和限流问题直接停止继续尝试
                if response.status_code in (401, 403, 429):
                    break
                continue

            try:
                response_payload = response.json()
            except ValueError:
                http_errors.append({
                    "status_code": 502,
                    "response_text": "非JSON响应",
                    "url": request_url,
                })
                continue

            # Ollama 的 tags 接口单独解析
            if provider == "ollama" and isinstance(response_payload.get("models"), list):
                model_ids: List[str] = []
                seen = set()
                for row in response_payload.get("models", []):
                    name = str((row or {}).get("name") or "").strip()
                    if name and name not in seen:
                        seen.add(name)
                        model_ids.append(name)
                if model_ids:
                    prioritized = _prioritize_models_for_provider(provider, model_ids)
                    return {
                        "success": True,
                        "provider": provider,
                        "provider_display": provider_meta.get("display", provider),
                        "api_type": api_type,
                        "total": len(prioritized),
                        "models": prioritized,
                        "preferred_model": prioritized[0],
                        "guide": _build_model_discovery_guide(provider),
                    }

            model_ids = _extract_models_from_payload(provider, response_payload)
            if model_ids:
                prioritized = _prioritize_models_for_provider(provider, model_ids)
                return {
                    "success": True,
                    "provider": provider,
                    "provider_display": provider_meta.get("display", provider),
                    "api_type": api_type,
                    "total": len(prioritized),
                    "models": prioritized,
                    "preferred_model": prioritized[0],
                    "guide": _build_model_discovery_guide(provider),
                }

        if request_exceptions and not http_errors:
            raise HTTPException(status_code=502, detail=_diagnose_request_exception(provider, request_exceptions[-1]))

        if http_errors:
            if _can_fallback_manual_model_input(provider, http_errors):
                return {
                    "success": True,
                    "provider": provider,
                    "provider_display": provider_meta.get("display", provider),
                    "api_type": api_type,
                    "total": 0,
                    "models": [],
                    "manual_input_required": True,
                    "guide": (
                        "已识别为豆包方舟。该厂商在部分环境下不提供模型列表接口（返回404/405属常见现象），"
                        "请直接手动填写你在方舟控制台开通的模型ID。"
                    ),
                }
            latest = http_errors[-1]
            detail = _diagnose_http_error(
                provider,
                int(latest.get("status_code") or 500),
                str(latest.get("response_text") or ""),
                tried_urls,
            )
            raise HTTPException(status_code=400, detail=detail)

        raise HTTPException(
            status_code=404,
            detail=f"拉取失败: 未检测到可用模型。{_build_model_discovery_guide(provider)}; 已尝试: {', '.join(tried_urls[:3])}",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取可用模型失败: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


@app.get("/ai-config-presets")
def list_ai_config_presets(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取当前用户的AI配置预设列表"""
    try:
        user_id = current_user['user_id']
        from db_manager import db_manager
        presets = db_manager.get_ai_config_presets(user_id)
        return presets
    except Exception as e:
        logger.error(f"获取AI配置预设列表异常: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


@app.post("/ai-config-presets")
def save_ai_config_preset(
    preset: AIConfigPreset,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """创建或更新AI配置预设"""
    try:
        user_id = current_user['user_id']
        from db_manager import db_manager

        # 检查预设数量上限
        existing = db_manager.get_ai_config_presets(user_id)
        existing_names = [p['preset_name'] for p in existing]
        if preset.preset_name not in existing_names and len(existing) >= 20:
            raise HTTPException(status_code=400, detail="预设数量已达上限（最多20个）")

        preset_id = db_manager.save_ai_config_preset(
            user_id=user_id,
            preset_name=preset.preset_name,
            model_name=preset.model_name,
            api_key=preset.api_key,
            base_url=preset.base_url,
            api_type=preset.api_type
        )
        return {"message": "预设保存成功", "preset_id": preset_id}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"保存AI配置预设异常: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


@app.delete("/ai-config-presets/{preset_id}")
def delete_ai_config_preset(
    preset_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """删除AI配置预设"""
    try:
        user_id = current_user['user_id']
        from db_manager import db_manager
        deleted = db_manager.delete_ai_config_preset(user_id, preset_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="预设不存在或无权删除")
        return {"message": "预设删除成功"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除AI配置预设异常: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


@app.post("/ai-reply-test/{cookie_id}")
def test_ai_reply(cookie_id: str, test_data: dict, current_user: Dict[str, Any] = Depends(get_current_user)):
    """测试AI回复功能"""
    try:
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)
        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限访问该Cookie")

        # 检查账号是否存在（不依赖CookieManager运行态）
        cookie_info = db_manager.get_cookie_by_id(cookie_id)
        if not cookie_info:
            raise HTTPException(status_code=404, detail='账号不存在')

        # 检查是否启用AI回复
        if not ai_reply_engine.is_ai_enabled(cookie_id):
            raise HTTPException(status_code=400, detail='该账号未启用AI回复')

        # 构造测试数据
        test_message = test_data.get('message', '你好')
        test_item_info = {
            'item_id': test_data.get('item_id', 'test_item'),
            'category': test_data.get('item_category', ''),
            'agent_id': test_data.get('agent_id', ''),
            'title': test_data.get('item_title', '测试商品'),
            'price': test_data.get('item_price', 100),
            'desc': test_data.get('item_desc', '这是一个测试商品')
        }

        # 生成测试回复（跳过去抖等待）
        reply = ai_reply_engine.generate_reply(
            message=test_message,
            item_info=test_item_info,
            chat_id=f"test_{int(time.time())}",
            cookie_id=cookie_id,
            user_id="test_user",
            item_id="test_item",
            skip_wait=True
        )

        if reply:
            return {"message": "测试成功", "reply": reply}
        else:
            last_error = ""
            try:
                last_error = ai_reply_engine.get_last_error(cookie_id) or ""
            except Exception:
                last_error = ""
            if last_error:
                enhanced_error = _enhance_ai_reply_error(cookie_id, last_error)
                raise HTTPException(status_code=400, detail=f"AI回复生成失败: {enhanced_error}")
            raise HTTPException(status_code=400, detail="AI回复生成失败")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"测试AI回复异常: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


@app.post("/ai-web-search-test/{cookie_id}")
def test_ai_web_search(
    cookie_id: str,
    payload: AIWebSearchTestPayload,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """测试联网搜索能力"""
    try:
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)
        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限访问该Cookie")

        settings = db_manager.get_ai_reply_settings(cookie_id)
        if not settings.get('web_search_enabled', False):
            raise HTTPException(status_code=400, detail="当前账号未启用联网搜索增强")

        top_k = payload.top_k if payload.top_k is not None else settings.get('web_search_top_k', 3)
        timeout_sec = payload.timeout_sec if payload.timeout_sec is not None else settings.get('web_search_timeout_sec', 6)
        results = ai_reply_engine.perform_web_search(
            query=payload.query,
            top_k=top_k,
            timeout_sec=timeout_sec,
            raise_on_error=True
        )

        return {
            "success": True,
            "query": payload.query,
            "count": len(results),
            "top_k": top_k,
            "timeout_sec": timeout_sec,
            "data": results
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"测试联网搜索异常: {e}")
        raise HTTPException(status_code=400, detail=f"联网搜索失败: {str(e)}")


@app.get("/ai-kb/{cookie_id}/documents")
def list_ai_kb_documents(cookie_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取当前账号知识库文档列表"""
    try:
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)
        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限访问该Cookie")

        documents = db_manager.list_ai_kb_documents(user_id=user_id, cookie_id=cookie_id, limit=200)
        return {"success": True, "total": len(documents), "data": documents}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取AI知识库文档列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


@app.post("/ai-kb/{cookie_id}/documents")
def create_ai_kb_document(cookie_id: str, payload: AIKBDocumentPayload, current_user: Dict[str, Any] = Depends(get_current_user)):
    """新增当前账号知识库文档"""
    try:
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)
        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        doc_id = db_manager.upsert_ai_kb_document(
            user_id=user_id,
            cookie_id=cookie_id,
            title=payload.title,
            content=payload.content,
            enabled=payload.enabled
        )
        if not doc_id:
            raise HTTPException(status_code=400, detail="保存知识库文档失败")
        return {"success": True, "id": doc_id, "message": "知识库文档创建成功"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"创建AI知识库文档失败: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


@app.put("/ai-kb/{cookie_id}/documents/{doc_id}")
def update_ai_kb_document(cookie_id: str, doc_id: int, payload: AIKBDocumentPayload, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新当前账号知识库文档"""
    try:
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)
        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        updated_doc_id = db_manager.upsert_ai_kb_document(
            user_id=user_id,
            cookie_id=cookie_id,
            title=payload.title,
            content=payload.content,
            enabled=payload.enabled,
            doc_id=doc_id
        )
        if not updated_doc_id:
            raise HTTPException(status_code=404, detail="知识库文档不存在或更新失败")
        return {"success": True, "id": updated_doc_id, "message": "知识库文档更新成功"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新AI知识库文档失败: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


@app.delete("/ai-kb/{cookie_id}/documents/{doc_id}")
def delete_ai_kb_document(cookie_id: str, doc_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    """删除当前账号知识库文档"""
    try:
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)
        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限操作该Cookie")

        deleted = db_manager.delete_ai_kb_document(user_id=user_id, cookie_id=cookie_id, doc_id=doc_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="知识库文档不存在或删除失败")
        return {"success": True, "message": "知识库文档删除成功"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除AI知识库文档失败: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


@app.post("/ai-kb/{cookie_id}/search")
def search_ai_kb(cookie_id: str, payload: AIKBSearchPayload, current_user: Dict[str, Any] = Depends(get_current_user)):
    """知识库检索测试接口（用于联调）"""
    try:
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)
        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限访问该Cookie")

        data = db_manager.search_ai_kb_chunks(
            user_id=user_id,
            cookie_id=cookie_id,
            query=payload.query,
            top_k=payload.top_k
        )
        return {"success": True, "query": payload.query, "total": len(data), "data": data}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"检索AI知识库失败: {e}")
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


# ==================== 日志管理API ====================

@app.get("/logs")
async def get_logs(lines: int = 200, level: str = None, source: str = None, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取实时系统日志"""
    try:
        # 获取文件日志收集器
        collector = get_file_log_collector()

        # 获取日志
        logs = collector.get_logs(lines=lines, level_filter=level, source_filter=source)

        return {"success": True, "logs": logs}

    except Exception as e:
        return {"success": False, "message": f"获取日志失败: {str(e)}", "logs": []}


@app.get("/risk-control-logs")
async def get_risk_control_logs(
    cookie_id: str = None,
    processing_status: str = None,
    limit: int = 100,
    offset: int = 0,
    admin_user: Dict[str, Any] = Depends(require_admin)
):
    """获取风控日志（管理员专用）"""
    try:
        log_with_user('info', f"查询风控日志: cookie_id={cookie_id}, processing_status={processing_status}, limit={limit}, offset={offset}", admin_user)

        # 获取风控日志
        logs = db_manager.get_risk_control_logs(
            cookie_id=cookie_id,
            processing_status=processing_status,
            limit=limit,
            offset=offset
        )
        total_count = db_manager.get_risk_control_logs_count(
            cookie_id=cookie_id,
            processing_status=processing_status
        )

        log_with_user('info', f"风控日志查询成功，共 {len(logs)} 条记录，总计 {total_count} 条", admin_user)

        return {
            "success": True,
            "data": logs,
            "total": total_count,
            "limit": limit,
            "offset": offset
        }

    except Exception as e:
        log_with_user('error', f"获取风控日志失败: {str(e)}", admin_user)
        return {
            "success": False,
            "message": f"获取风控日志失败: {str(e)}",
            "data": [],
            "total": 0
        }


@app.delete("/admin/risk-control-logs/{log_id}")
async def delete_risk_control_log(
    log_id: int,
    admin_user: Dict[str, Any] = Depends(require_admin)
):
    """删除风控日志记录（管理员专用）"""
    try:
        log_with_user('info', f"删除风控日志记录: {log_id}", admin_user)

        success = db_manager.delete_risk_control_log(log_id)

        if success:
            log_with_user('info', f"风控日志删除成功: {log_id}", admin_user)
            return {"success": True, "message": "删除成功"}
        else:
            log_with_user('warning', f"风控日志删除失败: {log_id}", admin_user)
            return {"success": False, "message": "删除失败，记录可能不存在"}

    except Exception as e:
        log_with_user('error', f"删除风控日志失败: {log_id} - {str(e)}", admin_user)
        return {"success": False, "message": f"删除失败: {str(e)}"}


@app.get("/logs/stats")
async def get_log_stats(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取日志统计信息"""
    try:
        collector = get_file_log_collector()
        stats = collector.get_stats()

        return {"success": True, "stats": stats}

    except Exception as e:
        return {"success": False, "message": f"获取日志统计失败: {str(e)}", "stats": {}}


@app.post("/logs/clear")
async def clear_logs(current_user: Dict[str, Any] = Depends(get_current_user)):
    """清空日志"""
    try:
        collector = get_file_log_collector()
        collector.clear_logs()

        return {"success": True, "message": "日志已清空"}

    except Exception as e:
        return {"success": False, "message": f"清空日志失败: {str(e)}"}


# ==================== 商品管理API ====================

@app.post("/items/get-all-from-account")
async def get_all_items_from_account(request: dict, current_user: Dict[str, Any] = Depends(get_current_user)):
    """从指定账号获取所有商品信息"""
    try:
        cookie_id = request.get('cookie_id')
        if not cookie_id:
            return {"success": False, "message": "缺少cookie_id参数"}

        # 获取指定账号的cookie信息
        cookie_info = db_manager.get_cookie_by_id(cookie_id)
        if not cookie_info:
            return {"success": False, "message": "未找到指定的账号信息"}

        cookies_str = cookie_info.get('cookies_str', '')
        if not cookies_str:
            return {"success": False, "message": "账号cookie信息为空"}

        # 创建XianyuLive实例，传入正确的cookie_id
        from XianyuAutoAsync import XianyuLive
        xianyu_instance = XianyuLive(cookies_str, cookie_id)

        # 调用获取所有商品信息的方法（自动分页）
        logger.info(f"开始获取账号 {cookie_id} 的所有商品信息")
        result = await xianyu_instance.get_all_items()

        # 关闭session
        await xianyu_instance.close_session()

        if result.get('error'):
            logger.error(f"获取商品信息失败: {result['error']}")
            return {"success": False, "message": result['error']}
        else:
            total_count = result.get('total_count', 0)
            total_pages = result.get('total_pages', 1)
            logger.info(f"成功获取账号 {cookie_id} 的 {total_count} 个商品（共{total_pages}页）")
            return {
                "success": True,
                "message": f"成功获取 {total_count} 个商品（共{total_pages}页），详细信息已打印到控制台",
                "total_count": total_count,
                "total_pages": total_pages
            }

    except Exception as e:
        logger.error(f"获取账号商品信息异常: {str(e)}")
        return {"success": False, "message": f"获取商品信息异常: {str(e)}"}


@app.post("/items/get-by-page")
async def get_items_by_page(request: dict, current_user: Dict[str, Any] = Depends(get_current_user)):
    """从指定账号按页获取商品信息"""
    try:
        # 验证参数
        cookie_id = request.get('cookie_id')
        page_number = request.get('page_number', 1)
        page_size = request.get('page_size', 20)

        if not cookie_id:
            return {"success": False, "message": "缺少cookie_id参数"}

        # 验证分页参数
        try:
            page_number = int(page_number)
            page_size = int(page_size)
        except (ValueError, TypeError):
            return {"success": False, "message": "页码和每页数量必须是数字"}

        if page_number < 1:
            return {"success": False, "message": "页码必须大于0"}

        if page_size < 1 or page_size > 100:
            return {"success": False, "message": "每页数量必须在1-100之间"}

        # 获取账号信息
        account = db_manager.get_cookie_by_id(cookie_id)
        if not account:
            return {"success": False, "message": "账号不存在"}

        cookies_str = account['cookies_str']
        if not cookies_str:
            return {"success": False, "message": "账号cookies为空"}

        # 创建XianyuLive实例，传入正确的cookie_id
        from XianyuAutoAsync import XianyuLive
        xianyu_instance = XianyuLive(cookies_str, cookie_id)

        # 调用获取指定页商品信息的方法
        logger.info(f"开始获取账号 {cookie_id} 第{page_number}页商品信息（每页{page_size}条）")
        result = await xianyu_instance.get_item_list_info(page_number, page_size)

        # 关闭session
        await xianyu_instance.close_session()

        if result.get('error'):
            logger.error(f"获取商品信息失败: {result['error']}")
            return {"success": False, "message": result['error']}
        else:
            current_count = result.get('current_count', 0)
            logger.info(f"成功获取账号 {cookie_id} 第{page_number}页 {current_count} 个商品")
            return {
                "success": True,
                "message": f"成功获取第{page_number}页 {current_count} 个商品，详细信息已打印到控制台",
                "page_number": page_number,
                "page_size": page_size,
                "current_count": current_count
            }

    except Exception as e:
        logger.error(f"获取账号商品信息异常: {str(e)}")
        return {"success": False, "message": f"获取商品信息异常: {str(e)}"}


# ------------------------- 用户设置接口 -------------------------

@app.get('/user-settings')
def get_user_settings(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取当前用户的设置"""
    from db_manager import db_manager
    try:
        user_id = current_user['user_id']
        settings = db_manager.get_user_settings(user_id)
        return settings
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put('/user-settings/{key}')
def update_user_setting(key: str, setting_data: dict, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新用户设置"""
    from db_manager import db_manager
    try:
        user_id = current_user['user_id']
        value = setting_data.get('value')
        description = setting_data.get('description', '')

        log_with_user('info', f"更新用户设置: {key} = {value}", current_user)

        success = db_manager.set_user_setting(user_id, key, value, description)
        if success:
            log_with_user('info', f"用户设置更新成功: {key}", current_user)
            return {'msg': 'setting updated', 'key': key, 'value': value}
        else:
            log_with_user('error', f"用户设置更新失败: {key}", current_user)
            raise HTTPException(status_code=400, detail='更新失败')
    except Exception as e:
        log_with_user('error', f"更新用户设置异常: {key} - {str(e)}", current_user)
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/user-settings/{key}')
def get_user_setting(key: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取用户特定设置"""
    from db_manager import db_manager
    try:
        user_id = current_user['user_id']
        setting = db_manager.get_user_setting(user_id, key)
        if setting:
            return setting
        else:
            raise HTTPException(status_code=404, detail='设置不存在')
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ------------------------- 管理员专用接口 -------------------------

@app.get('/admin/users')
def get_all_users(admin_user: Dict[str, Any] = Depends(require_admin)):
    """获取所有用户信息（管理员专用）"""
    from db_manager import db_manager
    try:
        log_with_user('info', "查询所有用户信息", admin_user)
        users = db_manager.get_all_users()

        # 为每个用户添加统计信息
        for user in users:
            user_id = user['id']
            # 统计用户的Cookie数量
            user_cookies = db_manager.get_all_cookies(user_id)
            user['cookie_count'] = len(user_cookies)

            # 统计用户的卡券数量
            user_cards = db_manager.get_all_cards(user_id)
            user['card_count'] = len(user_cards) if user_cards else 0

            # 隐藏密码字段
            if 'password_hash' in user:
                del user['password_hash']

        log_with_user('info', f"返回用户信息，共 {len(users)} 个用户", admin_user)
        return {"users": users}
    except Exception as e:
        log_with_user('error', f"获取用户信息失败: {str(e)}", admin_user)
        raise HTTPException(status_code=500, detail=str(e))

@app.delete('/admin/users/{user_id}')
def delete_user(user_id: int, admin_user: Dict[str, Any] = Depends(require_admin)):
    """删除用户（管理员专用）"""
    from db_manager import db_manager
    try:
        # 不能删除管理员自己
        if user_id == admin_user['user_id']:
            log_with_user('warning', "尝试删除管理员自己", admin_user)
            raise HTTPException(status_code=400, detail="不能删除管理员自己")

        # 获取要删除的用户信息
        user_to_delete = db_manager.get_user_by_id(user_id)
        if not user_to_delete:
            raise HTTPException(status_code=404, detail="用户不存在")

        log_with_user('info', f"准备删除用户: {user_to_delete['username']} (ID: {user_id})", admin_user)

        # 删除用户及其相关数据
        success = db_manager.delete_user_and_data(user_id)

        if success:
            log_with_user('info', f"用户删除成功: {user_to_delete['username']} (ID: {user_id})", admin_user)
            return {"message": f"用户 {user_to_delete['username']} 删除成功"}
        else:
            log_with_user('error', f"用户删除失败: {user_to_delete['username']} (ID: {user_id})", admin_user)
            raise HTTPException(status_code=400, detail="删除失败")
    except HTTPException:
        raise
    except Exception as e:
        log_with_user('error', f"删除用户异常: {str(e)}", admin_user)
        raise HTTPException(status_code=500, detail=str(e))

@app.put('/admin/users/{user_id}/admin-status')
def update_user_admin_status(user_id: int, is_admin: bool, admin_user: Dict[str, Any] = Depends(require_admin)):
    """更新用户管理员状态（管理员专用）"""
    from db_manager import db_manager
    try:
        # 获取目标用户信息
        target_user = db_manager.get_user_by_id(user_id)
        if not target_user:
            raise HTTPException(status_code=404, detail="用户不存在")

        # 不能修改自己的管理员状态（防止误操作导致没有管理员）
        if user_id == admin_user['user_id']:
            log_with_user('warning', "尝试修改自己的管理员状态", admin_user)
            raise HTTPException(status_code=400, detail="不能修改自己的管理员状态")

        log_with_user('info', f"准备{'设置' if is_admin else '取消'}{target_user['username']}的管理员权限", admin_user)

        # 更新管理员状态
        success = db_manager.update_user_admin_status(user_id, is_admin)

        if success:
            action = "设置为管理员" if is_admin else "取消管理员权限"
            log_with_user('info', f"用户 {target_user['username']} 已{action}", admin_user)
            return {
                "success": True,
                "message": f"用户 {target_user['username']} 已{action}",
                "user_id": user_id,
                "is_admin": is_admin
            }
        else:
            log_with_user('error', f"更新用户管理员状态失败: {target_user['username']}", admin_user)
            raise HTTPException(status_code=400, detail="更新失败")
    except HTTPException:
        raise
    except Exception as e:
        log_with_user('error', f"更新用户管理员状态异常: {str(e)}", admin_user)
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/admin/risk-control-logs')
async def get_admin_risk_control_logs(
    cookie_id: str = None,
    processing_status: str = None,
    limit: int = 100,
    offset: int = 0,
    admin_user: Dict[str, Any] = Depends(require_admin)
):
    """获取风控日志（管理员专用）"""
    try:
        log_with_user('info', f"查询风控日志: cookie_id={cookie_id}, processing_status={processing_status}, limit={limit}, offset={offset}", admin_user)

        # 获取风控日志
        logs = db_manager.get_risk_control_logs(
            cookie_id=cookie_id,
            processing_status=processing_status,
            limit=limit,
            offset=offset
        )
        total_count = db_manager.get_risk_control_logs_count(
            cookie_id=cookie_id,
            processing_status=processing_status
        )

        log_with_user('info', f"风控日志查询成功，共 {len(logs)} 条记录，总计 {total_count} 条", admin_user)

        return {
            "success": True,
            "data": logs,
            "total": total_count,
            "limit": limit,
            "offset": offset
        }

    except Exception as e:
        log_with_user('error', f"查询风控日志失败: {str(e)}", admin_user)
        return {"success": False, "message": f"查询失败: {str(e)}", "data": [], "total": 0}


@app.get('/admin/cookies')
def get_admin_cookies(admin_user: Dict[str, Any] = Depends(require_admin)):
    """获取所有Cookie信息（管理员专用）"""
    try:
        log_with_user('info', "查询所有Cookie信息", admin_user)

        if cookie_manager.manager is None:
            return {
                "success": True,
                "cookies": [],
                "message": "CookieManager 未就绪"
            }

        # 获取所有用户的cookies
        from db_manager import db_manager
        all_users = db_manager.get_all_users()
        all_cookies = []

        for user in all_users:
            user_id = user['id']
            user_cookies = db_manager.get_all_cookies(user_id)
            for cookie_id, cookie_value in user_cookies.items():
                # 获取cookie详细信息
                cookie_details = db_manager.get_cookie_details(cookie_id)
                cookie_info = {
                    'cookie_id': cookie_id,
                    'user_id': user_id,
                    'username': user['username'],
                    'nickname': cookie_details.get('remark', '') if cookie_details else '',
                    'enabled': cookie_manager.manager.get_cookie_status(cookie_id)
                }
                all_cookies.append(cookie_info)

        log_with_user('info', f"获取到 {len(all_cookies)} 个Cookie", admin_user)
        return {
            "success": True,
            "cookies": all_cookies,
            "total": len(all_cookies)
        }

    except Exception as e:
        log_with_user('error', f"获取Cookie信息失败: {str(e)}", admin_user)
        return {
            "success": False,
            "cookies": [],
            "message": f"获取失败: {str(e)}"
        }


@app.get('/admin/logs')
def get_system_logs(admin_user: Dict[str, Any] = Depends(require_admin),
                   lines: int = 100,
                   level: str = None):
    """获取系统日志（管理员专用）"""
    import os
    import glob
    from datetime import datetime

    try:
        log_with_user('info', f"查询系统日志，行数: {lines}, 级别: {level}", admin_user)

        # 查找日志文件
        log_files = glob.glob("logs/xianyu_*.log")
        logger.info(f"找到日志文件: {log_files}")

        if not log_files:
            logger.warning("未找到日志文件")
            return {"logs": [], "message": "未找到日志文件", "success": False}

        # 获取最新的日志文件
        latest_log_file = max(log_files, key=os.path.getctime)
        logger.info(f"使用最新日志文件: {latest_log_file}")

        logs = []
        try:
            with open(latest_log_file, 'r', encoding='utf-8') as f:
                all_lines = f.readlines()
                logger.info(f"读取到 {len(all_lines)} 行日志")

                # 如果指定了日志级别，进行过滤
                if level:
                    filtered_lines = [line for line in all_lines if f"| {level.upper()} |" in line]
                    logger.info(f"按级别 {level} 过滤后剩余 {len(filtered_lines)} 行")
                else:
                    filtered_lines = all_lines

                # 获取最后N行
                recent_lines = filtered_lines[-lines:] if len(filtered_lines) > lines else filtered_lines
                logger.info(f"取最后 {len(recent_lines)} 行日志")

                for line in recent_lines:
                    logs.append(line.strip())

        except Exception as e:
            logger.error(f"读取日志文件失败: {str(e)}")
            log_with_user('error', f"读取日志文件失败: {str(e)}", admin_user)
            return {"logs": [], "message": f"读取日志文件失败: {str(e)}", "success": False}

        log_with_user('info', f"返回日志记录 {len(logs)} 条", admin_user)
        logger.info(f"成功返回 {len(logs)} 条日志记录")

        return {
            "logs": logs,
            "log_file": latest_log_file,
            "total_lines": len(logs),
            "success": True
        }

    except Exception as e:
        logger.error(f"获取系统日志失败: {str(e)}")
        log_with_user('error', f"获取系统日志失败: {str(e)}", admin_user)
        return {"logs": [], "message": f"获取系统日志失败: {str(e)}", "success": False}

@app.get('/admin/log-files')
def list_log_files(admin_user: Dict[str, Any] = Depends(require_admin)):
    """列出所有可用的系统日志文件"""
    import os
    import glob
    from datetime import datetime

    try:
        log_with_user('info', "查询日志文件列表", admin_user)

        log_dir = "logs"
        if not os.path.exists(log_dir):
            logger.warning("日志目录不存在")
            return {"success": True, "files": []}

        log_pattern = os.path.join(log_dir, "xianyu_*.log")
        log_files = glob.glob(log_pattern)

        files_info = []
        for file_path in log_files:
            try:
                stat_info = os.stat(file_path)
                files_info.append({
                    "name": os.path.basename(file_path),
                    "size": stat_info.st_size,
                    "modified_at": datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
                    "modified_ts": stat_info.st_mtime
                })
            except OSError as e:
                logger.warning(f"读取日志文件信息失败 {file_path}: {e}")

        # 按修改时间倒序排序
        files_info.sort(key=lambda item: item.get("modified_ts", 0), reverse=True)

        logger.info(f"返回日志文件列表，共 {len(files_info)} 个文件")
        return {"success": True, "files": files_info}

    except Exception as e:
        logger.error(f"获取日志文件列表失败: {str(e)}")
        log_with_user('error', f"获取日志文件列表失败: {str(e)}", admin_user)
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/admin/logs/export')
def export_log_file(file: str, admin_user: Dict[str, Any] = Depends(require_admin)):
    """导出指定的日志文件"""
    import os
    from fastapi.responses import StreamingResponse

    try:
        if not file:
            raise HTTPException(status_code=400, detail="缺少文件参数")

        safe_name = os.path.basename(file)
        log_dir = os.path.abspath("logs")
        target_path = os.path.abspath(os.path.join(log_dir, safe_name))

        # 防止目录遍历
        if not target_path.startswith(log_dir):
            log_with_user('warning', f"尝试访问非法日志文件: {file}", admin_user)
            raise HTTPException(status_code=400, detail="非法的日志文件路径")

        if not os.path.exists(target_path):
            log_with_user('warning', f"日志文件不存在: {file}", admin_user)
            raise HTTPException(status_code=404, detail="日志文件不存在")

        log_with_user('info', f"导出日志文件: {safe_name}", admin_user)
        def iter_file(path: str):
            file_handle = open(path, 'rb')
            try:
                while True:
                    chunk = file_handle.read(8192)
                    if not chunk:
                        break
                    yield chunk
            finally:
                file_handle.close()

        headers = {
            "Content-Disposition": f'attachment; filename="{safe_name}"'
        }
        return StreamingResponse(
            iter_file(target_path),
            media_type='text/plain; charset=utf-8',
            headers=headers
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"导出日志文件失败: {str(e)}")
        log_with_user('error', f"导出日志文件失败: {str(e)}", admin_user)
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/admin/stats')
def get_system_stats(admin_user: Dict[str, Any] = Depends(require_admin)):
    """获取系统统计信息（管理员专用）"""
    from db_manager import db_manager
    try:
        log_with_user('info', "查询系统统计信息", admin_user)

        stats = {
            "users": {
                "total": 0,
                "active_today": 0
            },
            "cookies": {
                "total": 0,
                "enabled": 0
            },
            "cards": {
                "total": 0,
                "enabled": 0
            },
            "system": {
                "uptime": "未知",
                "version": "1.0.0"
            }
        }

        # 用户统计
        all_users = db_manager.get_all_users()
        stats["users"]["total"] = len(all_users)

        # Cookie统计
        all_cookies = db_manager.get_all_cookies()
        stats["cookies"]["total"] = len(all_cookies)

        # 卡券统计
        all_cards = db_manager.get_all_cards()
        if all_cards:
            stats["cards"]["total"] = len(all_cards)
            stats["cards"]["enabled"] = len([card for card in all_cards if card.get('enabled', True)])

        log_with_user('info', "系统统计信息查询完成", admin_user)
        return stats

    except Exception as e:
        log_with_user('error', f"获取系统统计信息失败: {str(e)}", admin_user)
        raise HTTPException(status_code=500, detail=str(e))

# ------------------------- 指定商品回复接口 -------------------------

@app.get("/itemReplays")
def get_all_items(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取当前用户的所有商品回复信息"""
    try:
        # 只返回当前用户的商品信息
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        all_items = []
        for cookie_id in user_cookies.keys():
            items = db_manager.get_itemReplays_by_cookie(cookie_id)
            all_items.extend(items)

        return {"items": all_items}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取商品回复信息失败: {str(e)}")

@app.get("/itemReplays/cookie/{cookie_id}")
def get_items_by_cookie(cookie_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取指定Cookie的商品信息"""
    try:
        # 检查cookie是否属于当前用户
        user_id = current_user['user_id']
        from db_manager import db_manager
        user_cookies = db_manager.get_all_cookies(user_id)

        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限访问该Cookie")

        items = db_manager.get_itemReplays_by_cookie(cookie_id)
        return {"items": items}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取商品信息失败: {str(e)}")

@app.put("/item-reply/{cookie_id}/{item_id}")
def update_item_reply(
    cookie_id: str,
    item_id: str,
    data: dict,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    更新指定账号和商品的回复内容
    """
    try:
        user_id = current_user['user_id']
        from db_manager import db_manager

        # 验证cookie是否属于用户
        user_cookies = db_manager.get_all_cookies(user_id)
        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限访问该Cookie")

        reply_content = data.get("reply_content", "").strip()
        if not reply_content:
            raise HTTPException(status_code=400, detail="回复内容不能为空")

        db_manager.update_item_reply(cookie_id=cookie_id, item_id=item_id, reply_content=reply_content)

        return {"message": "商品回复更新成功"}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新商品回复失败: {str(e)}")

@app.delete("/item-reply/{cookie_id}/{item_id}")
def delete_item_reply(cookie_id: str, item_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    删除指定账号cookie_id和商品item_id的商品回复
    """
    try:
        user_id = current_user['user_id']
        user_cookies = db_manager.get_all_cookies(user_id)
        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限访问该Cookie")

        success = db_manager.delete_item_reply(cookie_id, item_id)
        if not success:
            raise HTTPException(status_code=404, detail="商品回复不存在")

        return {"message": "商品回复删除成功"}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除商品回复失败: {str(e)}")

class ItemToDelete(BaseModel):
    cookie_id: str
    item_id: str

class BatchDeleteRequest(BaseModel):
    items: List[ItemToDelete]

@app.delete("/item-reply/batch")
async def batch_delete_item_reply(
    req: BatchDeleteRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    批量删除商品回复
    """
    user_id = current_user['user_id']
    from db_manager import db_manager

    # 先校验当前用户是否有权限删除每个cookie对应的回复
    user_cookies = db_manager.get_all_cookies(user_id)
    for item in req.items:
        if item.cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail=f"无权限访问Cookie {item.cookie_id}")

    result = db_manager.batch_delete_item_replies([item.dict() for item in req.items])
    return {
        "success_count": result["success_count"],
        "failed_count": result["failed_count"]
    }

@app.get("/item-reply/{cookie_id}/{item_id}")
def get_item_reply(cookie_id: str, item_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    获取指定账号cookie_id和商品item_id的商品回复内容
    """
    try:
        user_id = current_user['user_id']
        # 校验cookie_id是否属于当前用户
        user_cookies = db_manager.get_all_cookies(user_id)
        if cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权限访问该Cookie")

        # 获取指定商品回复
        item_replies = db_manager.get_itemReplays_by_cookie(cookie_id)
        # 找对应item_id的回复
        item_reply = next((r for r in item_replies if r['item_id'] == item_id), None)

        if item_reply is None:
            raise HTTPException(status_code=404, detail="商品回复不存在")

        return item_reply

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取商品回复失败: {str(e)}")


# ------------------------- 数据库备份和恢复接口 -------------------------

@app.get('/admin/backup/download')
def download_database_backup(admin_user: Dict[str, Any] = Depends(require_admin)):
    """下载数据库备份文件（管理员专用）"""
    import os
    from fastapi.responses import FileResponse
    from datetime import datetime

    try:
        log_with_user('info', "请求下载数据库备份", admin_user)

        # 使用db_manager的实际数据库路径
        from db_manager import db_manager
        db_file_path = db_manager.db_path

        # 检查数据库文件是否存在
        if not os.path.exists(db_file_path):
            log_with_user('error', f"数据库文件不存在: {db_file_path}", admin_user)
            raise HTTPException(status_code=404, detail="数据库文件不存在")

        # 生成带时间戳的文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        download_filename = f"xianyu_backup_{timestamp}.db"

        log_with_user('info', f"开始下载数据库备份: {download_filename}", admin_user)

        return FileResponse(
            path=db_file_path,
            filename=download_filename,
            media_type='application/octet-stream'
        )

    except HTTPException:
        raise
    except Exception as e:
        log_with_user('error', f"下载数据库备份失败: {str(e)}", admin_user)
        raise HTTPException(status_code=500, detail=str(e))

@app.post('/admin/backup/upload')
async def upload_database_backup(admin_user: Dict[str, Any] = Depends(require_admin),
                                backup_file: UploadFile = File(...)):
    """上传并恢复数据库备份文件（管理员专用）"""
    import os
    import shutil
    import sqlite3
    from datetime import datetime

    try:
        log_with_user('info', f"开始上传数据库备份: {backup_file.filename}", admin_user)

        # 验证文件类型
        if not backup_file.filename.endswith('.db'):
            log_with_user('warning', f"无效的备份文件类型: {backup_file.filename}", admin_user)
            raise HTTPException(status_code=400, detail="只支持.db格式的数据库文件")

        # 验证文件大小（限制100MB）
        content = await backup_file.read()
        if len(content) > 100 * 1024 * 1024:  # 100MB
            log_with_user('warning', f"备份文件过大: {len(content)} bytes", admin_user)
            raise HTTPException(status_code=400, detail="备份文件大小不能超过100MB")

        # 验证是否为有效的SQLite数据库文件
        temp_file_path = f"temp_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"

        try:
            # 保存临时文件
            with open(temp_file_path, 'wb') as temp_file:
                temp_file.write(content)

            # 验证数据库文件完整性
            conn = sqlite3.connect(temp_file_path)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            conn.close()

            # 检查是否包含必要的表
            table_names = [table[0] for table in tables]
            required_tables = ['users', 'cookies']  # 最基本的表

            missing_tables = [table for table in required_tables if table not in table_names]
            if missing_tables:
                log_with_user('warning', f"备份文件缺少必要的表: {missing_tables}", admin_user)
                raise HTTPException(status_code=400, detail=f"备份文件不完整，缺少表: {', '.join(missing_tables)}")

            log_with_user('info', f"备份文件验证通过，包含 {len(table_names)} 个表", admin_user)

        except sqlite3.Error as e:
            log_with_user('error', f"备份文件验证失败: {str(e)}", admin_user)
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
            raise HTTPException(status_code=400, detail="无效的数据库文件")

        # 备份当前数据库
        from db_manager import db_manager
        current_db_path = db_manager.db_path

        # 生成备份文件路径（与原数据库在同一目录）
        db_dir = os.path.dirname(current_db_path)
        backup_filename = f"xianyu_data_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        backup_current_path = os.path.join(db_dir, backup_filename)

        if os.path.exists(current_db_path):
            shutil.copy2(current_db_path, backup_current_path)
            log_with_user('info', f"当前数据库已备份为: {backup_current_path}", admin_user)

        # 关闭当前数据库连接
        if hasattr(db_manager, 'conn') and db_manager.conn:
            db_manager.conn.close()
            log_with_user('info', "已关闭当前数据库连接", admin_user)

        # 替换数据库文件
        shutil.move(temp_file_path, current_db_path)
        log_with_user('info', f"数据库文件已替换: {current_db_path}", admin_user)

        # 重新初始化数据库连接（使用原有的db_path）
        db_manager.__init__(db_manager.db_path)
        log_with_user('info', "数据库连接已重新初始化", admin_user)

        # 验证新数据库
        try:
            test_users = db_manager.get_all_users()
            log_with_user('info', f"数据库恢复成功，包含 {len(test_users)} 个用户", admin_user)
        except Exception as e:
            log_with_user('error', f"数据库恢复后验证失败: {str(e)}", admin_user)
            # 如果验证失败，尝试恢复原数据库
            if os.path.exists(backup_current_path):
                shutil.copy2(backup_current_path, current_db_path)
                db_manager.__init__()
                log_with_user('info', "已恢复原数据库", admin_user)
            raise HTTPException(status_code=500, detail="数据库恢复失败，已回滚到原数据库")

        return {
            "success": True,
            "message": "数据库恢复成功",
            "backup_file": backup_current_path,
            "user_count": len(test_users)
        }

    except HTTPException:
        raise
    except Exception as e:
        log_with_user('error', f"上传数据库备份失败: {str(e)}", admin_user)
        # 清理临时文件
        if 'temp_file_path' in locals() and os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/admin/backup/list')
def list_backup_files(admin_user: Dict[str, Any] = Depends(require_admin)):
    """列出服务器上的备份文件（管理员专用）"""
    import os
    import glob
    from datetime import datetime

    try:
        log_with_user('info', "查询备份文件列表", admin_user)

        # 查找备份文件（在data目录中）
        backup_files = glob.glob("data/xianyu_data_backup_*.db")

        backup_list = []
        for file_path in backup_files:
            try:
                stat = os.stat(file_path)
                backup_list.append({
                    'filename': os.path.basename(file_path),
                    'size': stat.st_size,
                    'size_mb': round(stat.st_size / (1024 * 1024), 2),
                    'created_time': datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S'),
                    'modified_time': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
                })
            except Exception as e:
                log_with_user('warning', f"读取备份文件信息失败: {file_path} - {str(e)}", admin_user)

        # 按修改时间倒序排列
        backup_list.sort(key=lambda x: x['modified_time'], reverse=True)

        log_with_user('info', f"找到 {len(backup_list)} 个备份文件", admin_user)

        return {
            "backups": backup_list,
            "total": len(backup_list)
        }

    except Exception as e:
        log_with_user('error', f"查询备份文件列表失败: {str(e)}", admin_user)
        raise HTTPException(status_code=500, detail=str(e))


# ------------------------- 数据管理接口 -------------------------

@app.get('/admin/data/{table_name}')
def get_table_data(table_name: str, admin_user: Dict[str, Any] = Depends(require_admin)):
    """获取指定表的所有数据（管理员专用）"""
    from db_manager import db_manager
    try:
        log_with_user('info', f"查询表数据: {table_name}", admin_user)

        # 验证表名安全性
        allowed_tables = [
            'users', 'cookies', 'cookie_status', 'keywords', 'default_replies', 'default_reply_records',
            'ai_reply_settings', 'ai_conversations', 'ai_item_cache', 'item_info',
            'message_notifications', 'cards', 'delivery_rules', 'notification_channels',
            'user_settings', 'system_settings', 'email_verifications', 'captcha_codes', 'orders', "item_replay"
        ]

        if table_name not in allowed_tables:
            log_with_user('warning', f"尝试访问不允许的表: {table_name}", admin_user)
            raise HTTPException(status_code=400, detail="不允许访问该表")

        # 获取表数据
        data, columns = db_manager.get_table_data(table_name)

        log_with_user('info', f"表 {table_name} 查询成功，共 {len(data)} 条记录", admin_user)

        return {
            "success": True,
            "data": data,
            "columns": columns,
            "count": len(data)
        }

    except HTTPException:
        raise
    except Exception as e:
        log_with_user('error', f"查询表数据失败: {table_name} - {str(e)}", admin_user)
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/admin/data/{table_name}/export')
def export_table_data(table_name: str, admin_user: Dict[str, Any] = Depends(require_admin)):
    """导出指定表的数据为Excel文件（管理员专用）"""
    from db_manager import db_manager
    import io
    try:
        log_with_user('info', f"导出表数据: {table_name}", admin_user)

        # 验证表名安全性
        allowed_tables = [
            'users', 'cookies', 'cookie_status', 'keywords', 'default_replies', 'default_reply_records',
            'ai_reply_settings', 'ai_conversations', 'ai_item_cache', 'item_info',
            'message_notifications', 'cards', 'delivery_rules', 'notification_channels',
            'user_settings', 'system_settings', 'email_verifications', 'captcha_codes', 'orders', 'item_replay',
            'risk_control_logs'
        ]

        if table_name not in allowed_tables:
            log_with_user('warning', f"尝试导出不允许的表: {table_name}", admin_user)
            raise HTTPException(status_code=400, detail="不允许导出该表")

        # 获取表数据
        data, columns = db_manager.get_table_data(table_name)

        if not data:
            raise HTTPException(status_code=400, detail="表中没有数据")

        # 创建Excel文件
        import openpyxl
        from openpyxl.utils import get_column_letter
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = table_name

        # 写入表头
        for col_idx, col_name in enumerate(columns, 1):
            ws.cell(row=1, column=col_idx, value=col_name)

        # 写入数据
        for row_idx, row_data in enumerate(data, 2):
            for col_idx, col_name in enumerate(columns, 1):
                value = row_data.get(col_name, '')
                ws.cell(row=row_idx, column=col_idx, value=str(value) if value is not None else '')

        # 保存到内存
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        log_with_user('info', f"表 {table_name} 导出成功，共 {len(data)} 条记录", admin_user)

        from fastapi.responses import StreamingResponse
        return StreamingResponse(
            output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={table_name}_export.xlsx"}
        )

    except HTTPException:
        raise
    except Exception as e:
        log_with_user('error', f"导出表数据失败: {table_name} - {str(e)}", admin_user)
        raise HTTPException(status_code=500, detail=str(e))

@app.delete('/admin/data/{table_name}/{record_id}')
def delete_table_record(table_name: str, record_id: str, admin_user: Dict[str, Any] = Depends(require_admin)):
    """删除指定表的指定记录（管理员专用）"""
    from db_manager import db_manager
    try:
        log_with_user('info', f"删除表记录: {table_name}.{record_id}", admin_user)

        # 验证表名安全性
        allowed_tables = [
            'users', 'cookies', 'cookie_status', 'keywords', 'default_replies', 'default_reply_records',
            'ai_reply_settings', 'ai_conversations', 'ai_item_cache', 'item_info',
            'message_notifications', 'cards', 'delivery_rules', 'notification_channels',
            'user_settings', 'system_settings', 'email_verifications', 'captcha_codes', 'orders','item_replay'
        ]

        if table_name not in allowed_tables:
            log_with_user('warning', f"尝试删除不允许的表记录: {table_name}", admin_user)
            raise HTTPException(status_code=400, detail="不允许操作该表")

        # 特殊保护：不能删除管理员用户
        if table_name == 'users' and record_id == str(admin_user['user_id']):
            log_with_user('warning', "尝试删除管理员自己", admin_user)
            raise HTTPException(status_code=400, detail="不能删除管理员自己")

        # 删除记录
        success = db_manager.delete_table_record(table_name, record_id)

        if success:
            log_with_user('info', f"表记录删除成功: {table_name}.{record_id}", admin_user)
            return {"success": True, "message": "删除成功"}
        else:
            log_with_user('warning', f"表记录删除失败: {table_name}.{record_id}", admin_user)
            raise HTTPException(status_code=400, detail="删除失败，记录可能不存在")

    except HTTPException:
        raise
    except Exception as e:
        log_with_user('error', f"删除表记录异常: {table_name}.{record_id} - {str(e)}", admin_user)
        raise HTTPException(status_code=500, detail=str(e))

@app.delete('/admin/data/{table_name}')
def clear_table_data(table_name: str, admin_user: Dict[str, Any] = Depends(require_admin)):
    """清空指定表的所有数据（管理员专用）"""
    from db_manager import db_manager
    try:
        log_with_user('info', f"清空表数据: {table_name}", admin_user)

        # 验证表名安全性
        allowed_tables = [
            'cookies', 'cookie_status', 'keywords', 'default_replies', 'default_reply_records',
            'ai_reply_settings', 'ai_conversations', 'ai_item_cache', 'item_info',
            'message_notifications', 'cards', 'delivery_rules', 'notification_channels',
            'user_settings', 'system_settings', 'email_verifications', 'captcha_codes', 'orders', 'item_replay',
            'risk_control_logs'
        ]

        # 不允许清空用户表
        if table_name == 'users':
            log_with_user('warning', "尝试清空用户表", admin_user)
            raise HTTPException(status_code=400, detail="不允许清空用户表")

        if table_name not in allowed_tables:
            log_with_user('warning', f"尝试清空不允许的表: {table_name}", admin_user)
            raise HTTPException(status_code=400, detail="不允许清空该表")

        # 清空表数据
        success = db_manager.clear_table_data(table_name)

        if success:
            log_with_user('info', f"表数据清空成功: {table_name}", admin_user)
            return {"success": True, "message": "清空成功"}
        else:
            log_with_user('warning', f"表数据清空失败: {table_name}", admin_user)
            raise HTTPException(status_code=400, detail="清空失败")

    except HTTPException:
        raise
    except Exception as e:
        log_with_user('error', f"清空表数据异常: {table_name} - {str(e)}", admin_user)
        raise HTTPException(status_code=500, detail=str(e))


# 商品多规格管理API
@app.put("/items/{cookie_id}/{item_id}/multi-spec")
def update_item_multi_spec(cookie_id: str, item_id: str, spec_data: dict, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新商品的多规格状态"""
    try:
        from db_manager import db_manager

        is_multi_spec = spec_data.get('is_multi_spec', False)

        success = db_manager.update_item_multi_spec_status(cookie_id, item_id, is_multi_spec)

        if success:
            return {"message": f"商品多规格状态已{'开启' if is_multi_spec else '关闭'}"}
        else:
            raise HTTPException(status_code=404, detail="商品不存在")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# 商品多数量发货管理API
@app.put("/items/{cookie_id}/{item_id}/multi-quantity-delivery")
def update_item_multi_quantity_delivery(cookie_id: str, item_id: str, delivery_data: dict, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新商品的多数量发货状态"""
    try:
        from db_manager import db_manager

        multi_quantity_delivery = delivery_data.get('multi_quantity_delivery', False)

        success = db_manager.update_item_multi_quantity_delivery_status(cookie_id, item_id, multi_quantity_delivery)

        if success:
            return {"message": f"商品多数量发货状态已{'开启' if multi_quantity_delivery else '关闭'}"}
        else:
            raise HTTPException(status_code=404, detail="商品不存在")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))





# ==================== 订单管理接口 ====================

@app.get('/api/orders')
def get_user_orders(
    cookie_id: str = Query(default=""),
    days: int = Query(default=0, ge=0, le=365),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """获取当前用户订单信息（支持按账号和最近N天过滤）"""
    try:
        from db_manager import db_manager

        user_id = current_user['user_id']
        cookie_id = str(cookie_id or "").strip()
        days = max(0, min(int(days or 0), 365))
        log_with_user('info', f"查询用户订单信息: cookie_id={cookie_id or 'ALL'}, days={days or 'ALL'}", current_user)

        # 获取用户的所有Cookie
        user_cookies = db_manager.get_all_cookies(user_id) or {}
        if cookie_id and cookie_id not in user_cookies:
            raise HTTPException(status_code=403, detail="无权查询该账号订单")

        if cookie_id:
            target_cookie_ids = [cookie_id]
        else:
            target_cookie_ids = list(user_cookies.keys())

        # 获取所有订单数据
        all_orders = []
        for target_cookie_id in target_cookie_ids:
            per_cookie_limit = 3000 if cookie_id else 1200
            orders = db_manager.get_orders_by_cookie(
                target_cookie_id,
                limit=per_cookie_limit,
                days=days
            )
            # 为每个订单添加cookie_id信息
            for order in orders:
                order['cookie_id'] = target_cookie_id
                all_orders.append(order)

        # 按创建时间倒序排列
        all_orders.sort(key=lambda x: x.get('created_at', ''), reverse=True)

        order_ids = [str(order.get('order_id') or '').strip() for order in all_orders if str(order.get('order_id') or '').strip()]
        summary_map = db_manager.get_order_proxy_info_summary_map(order_ids, user_id=user_id) if order_ids else {}
        for order in all_orders:
            order_id = str(order.get('order_id') or '').strip()
            summary = summary_map.get(order_id) or {}
            order['proxy_info_count'] = int(summary.get('proxy_info_count') or 0)
            order['proxy_info_latest_at'] = summary.get('proxy_info_latest_at')
            order['proxy_info_latest_summary'] = summary.get('proxy_info_latest_summary') or ''

        log_with_user('info', f"用户订单查询成功，共 {len(all_orders)} 条记录", current_user)
        return {
            "success": True,
            "data": all_orders,
            "filters": {
                "cookie_id": cookie_id or None,
                "days": days
            }
        }

    except Exception as e:
        log_with_user('error', f"查询用户订单失败: {str(e)}", current_user)
        raise HTTPException(status_code=500, detail=f"查询订单失败: {str(e)}")


@app.post('/api/orders/sync-recent')
async def sync_recent_orders(payload: Dict[str, Any] = Body(default={}), current_user: Dict[str, Any] = Depends(get_current_user)):
    """主动同步最近订单（不依赖消息推送）"""
    try:
        from db_manager import db_manager
        import cookie_manager
        import aiohttp
        from urllib.parse import unquote
        from order_event_hub import publish_order_update_event

        user_id = current_user['user_id']
        payload = payload or {}
        cookie_id_filter = str(payload.get('cookie_id') or '').strip()
        force_seller_fallback = parse_bool_like(payload.get('force_seller_fallback'), False)

        try:
            limit = int(payload.get('limit') or 20)
        except (TypeError, ValueError):
            limit = 20
        limit = max(1, min(limit, 100))
        try:
            days = int(payload.get('days') or 0)
        except (TypeError, ValueError):
            days = 0
        days = max(0, min(days, 90))
        cutoff_ts_ms = 0
        if days > 0:
            cutoff_ts_ms = int((get_local_now() - timedelta(days=days)).timestamp() * 1000)
        discover_limit = max(10, min(limit * 2, 30))
        session_fetch_num = max(20, min(limit * 2, 40))
        message_fetch_num = max(10, min(limit, 20))

        user_cookies = db_manager.get_all_cookies(user_id) or {}
        if cookie_id_filter:
            if cookie_id_filter not in user_cookies:
                raise HTTPException(status_code=403, detail="无权同步该账号订单")
            target_cookie_ids = [cookie_id_filter]
        else:
            target_cookie_ids = list(user_cookies.keys())

        if not target_cookie_ids:
            return {
                "success": True,
                "message": "当前用户暂无可同步账号",
                "data": {
                    "total_accounts": 0,
                    "synced_accounts": 0,
                    "skipped_accounts": 0,
                    "processed_orders": 0,
                    "success_orders": 0,
                    "failed_orders": 0,
                    "seller_fallback_discovered": 0,
                    "seller_fallback_new": 0,
                    "seller_fallback_processed": 0,
                    "force_seller_fallback": force_seller_fallback,
                    "days": days,
                    "results": []
                }
            }

        results = []
        total_processed = 0
        total_success = 0
        total_failed = 0
        total_discovered = 0
        total_new = 0
        total_seller_fallback_discovered = 0
        total_seller_fallback_new = 0
        total_seller_fallback_processed = 0
        synced_accounts = 0
        skipped_accounts = 0

        def _is_success_ret(response_json: Dict[str, Any]) -> bool:
            ret_list = response_json.get('ret')
            if not isinstance(ret_list, list):
                return False
            return any('SUCCESS' in str(ret).upper() for ret in ret_list)

        def _parse_int(value: Any, default: int = 0) -> int:
            try:
                return int(str(value).strip())
            except (TypeError, ValueError):
                return default

        def _safe_json_dumps(value: Any) -> str:
            try:
                return json.dumps(value, ensure_ascii=False, separators=(',', ':'))
            except Exception:
                return str(value or '')

        def _extract_cookie_string(cookie_id: str, xianyu_instance: Any) -> str:
            cookie_string = str(getattr(xianyu_instance, 'cookies_str', '') or '').strip()
            if cookie_string:
                return cookie_string
            cookie_info = db_manager.get_cookie_details(cookie_id) or {}
            for key in ('value', 'cookie_value', 'cookie', 'cookies'):
                raw_value = str(cookie_info.get(key) or '').strip()
                if raw_value:
                    return raw_value
            fallback_cookie = user_cookies.get(cookie_id)
            return str(fallback_cookie or '').strip()

        def _extract_candidate_dict_values(payload_obj: Any, keys: set, max_depth: int = 5) -> List[str]:
            matched_values: List[str] = []
            if max_depth < 0:
                return matched_values
            if isinstance(payload_obj, dict):
                for key, value in payload_obj.items():
                    key_text = str(key or '').strip().lower()
                    if key_text in keys and value not in (None, ''):
                        matched_values.append(str(value).strip())
                    matched_values.extend(_extract_candidate_dict_values(value, keys, max_depth=max_depth - 1))
            elif isinstance(payload_obj, list):
                for item in payload_obj[:30]:
                    matched_values.extend(_extract_candidate_dict_values(item, keys, max_depth=max_depth - 1))
            elif isinstance(payload_obj, str):
                text = payload_obj.strip()
                if text[:1] in {'{', '['}:
                    try:
                        parsed = json.loads(text)
                    except Exception:
                        return matched_values
                    matched_values.extend(_extract_candidate_dict_values(parsed, keys, max_depth=max_depth - 1))
            return matched_values

        def _extract_item_id_from_text(raw_text: Any) -> Optional[str]:
            text = str(raw_text or '').strip()
            if not text:
                return None
            candidate_text = unquote(text)
            patterns = [
                r'itemId(?:=|:|%3[Dd]|\\u003[dD])\s*"?(\d{6,})',
                r'item[_-]?id["\']?\s*[:=]\s*"?(\d{6,})',
            ]
            for pattern in patterns:
                match = re.search(pattern, candidate_text)
                if match:
                    return match.group(1)
            return None

        def _extract_item_id(payload_obj: Any) -> Optional[str]:
            key_candidates = _extract_candidate_dict_values(
                payload_obj,
                keys={'itemid', 'item_id', 'item_idstr', 'itemidstr'}
            )
            for candidate in key_candidates:
                item_id = _extract_item_id_from_text(candidate)
                if item_id:
                    return item_id
                if candidate.isdigit() and len(candidate) >= 6:
                    return candidate

            text = _safe_json_dumps(payload_obj)
            return _extract_item_id_from_text(text)

        def _normalize_optional_text(raw_value: Any) -> Optional[str]:
            if raw_value is None:
                return None
            text = str(raw_value).strip()
            return text or None

        def _normalize_quantity_text(raw_quantity: Any) -> Optional[str]:
            quantity_text = _normalize_optional_text(raw_quantity)
            if not quantity_text:
                return None
            if re.fullmatch(r'\d{1,4}', quantity_text):
                return quantity_text
            quantity_match = re.search(r'(?:x|X|\*)?\s*(\d{1,4})\s*(?:pcs?)?$', quantity_text)
            if quantity_match:
                return quantity_match.group(1)
            return None

        def _normalize_amount_text(raw_amount: Any) -> Optional[str]:
            amount_text = _normalize_optional_text(raw_amount)
            if not amount_text:
                return None
            cleaned_amount = amount_text.replace('\uFFE5', '').replace('\u00A5', '').replace('$', '').replace(',', '')
            if not re.search(r'\d', cleaned_amount):
                return None
            parsed_amount = parse_order_amount_value(cleaned_amount)
            if parsed_amount is None or parsed_amount <= 0:
                fallback_match = re.search(r'\d+(?:\.\d{1,2})?', cleaned_amount)
                if fallback_match:
                    parsed_amount = parse_order_amount_value(fallback_match.group(0))
            if parsed_amount is None or parsed_amount <= 0:
                return None
            return f"{parsed_amount:.2f}".rstrip('0').rstrip('.')

        def _parse_spec_pairs(raw_spec_text: Any) -> Dict[str, Optional[str]]:
            spec_text = _normalize_optional_text(raw_spec_text)
            parsed_result: Dict[str, Optional[str]] = {
                'spec_name': None,
                'spec_value': None,
                'spec_name_2': None,
                'spec_value_2': None,
            }
            if not spec_text:
                return parsed_result

            normalized_spec = re.sub(r'\s+', ' ', spec_text)
            normalized_spec = normalized_spec.replace('\uFF1B', ';').replace('\uFF0C', ',').replace('\uFF1A', ':')
            if ':' not in normalized_spec:
                return parsed_result

            spec_parts = [part.strip() for part in re.split(r'[;,|]', normalized_spec) if part.strip()]
            parsed_pairs = []
            for part in spec_parts:
                if ':' not in part:
                    continue
                name, value = part.split(':', 1)
                normalized_name = _normalize_optional_text(name)
                normalized_value = _normalize_optional_text(value)
                if normalized_name and normalized_value:
                    parsed_pairs.append((normalized_name, normalized_value))
                if len(parsed_pairs) >= 2:
                    break

            if parsed_pairs:
                parsed_result['spec_name'], parsed_result['spec_value'] = parsed_pairs[0]
            if len(parsed_pairs) > 1:
                parsed_result['spec_name_2'], parsed_result['spec_value_2'] = parsed_pairs[1]
            return parsed_result

        def _extract_fallback_order_enrichment(candidate_payload: Any) -> Dict[str, Optional[str]]:
            result: Dict[str, Optional[str]] = {
                'spec_name': None,
                'spec_value': None,
                'spec_name_2': None,
                'spec_value_2': None,
                'quantity': None,
                'amount': None,
            }
            if candidate_payload is None:
                return result

            quantity_candidates = _extract_candidate_dict_values(
                candidate_payload,
                keys={'quantity', 'buyamount', 'buy_amount', 'itemcount', 'item_count', 'count', 'num'}
            )
            for candidate in quantity_candidates:
                normalized_quantity = _normalize_quantity_text(candidate)
                if normalized_quantity:
                    result['quantity'] = normalized_quantity
                    break

            amount_candidates = _extract_candidate_dict_values(
                candidate_payload,
                keys={
                    'actualpay', 'actual_pay', 'payamount', 'pay_amount', 'realpay', 'real_pay',
                    'orderamount', 'order_amount', 'paymentamount', 'payment_amount',
                    'buyerpayamount', 'buyer_pay_amount', 'finalamount', 'final_amount',
                    'tradeamount', 'trade_amount', 'paidamount', 'paid_amount',
                    'dealprice', 'deal_price', 'amount', 'money', 'price'
                }
            )
            for candidate in amount_candidates:
                normalized_amount = _normalize_amount_text(candidate)
                if normalized_amount:
                    result['amount'] = normalized_amount
                    break

            spec_name_candidates = _extract_candidate_dict_values(
                candidate_payload,
                keys={'specname', 'spec_name', 'skuname', 'sku_name', 'attrname', 'attributename'}
            )
            spec_value_candidates = _extract_candidate_dict_values(
                candidate_payload,
                keys={'specvalue', 'spec_value', 'skuvalue', 'sku_value', 'attrvalue', 'attributevalue'}
            )
            spec_name_2_candidates = _extract_candidate_dict_values(
                candidate_payload,
                keys={'specname2', 'spec_name_2', 'skuname2', 'sku_name_2'}
            )
            spec_value_2_candidates = _extract_candidate_dict_values(
                candidate_payload,
                keys={'specvalue2', 'spec_value_2', 'skuvalue2', 'sku_value_2'}
            )

            result['spec_name'] = next((value for value in (_normalize_optional_text(item) for item in spec_name_candidates) if value), None)
            result['spec_value'] = next((value for value in (_normalize_optional_text(item) for item in spec_value_candidates) if value), None)
            result['spec_name_2'] = next((value for value in (_normalize_optional_text(item) for item in spec_name_2_candidates) if value), None)
            result['spec_value_2'] = next((value for value in (_normalize_optional_text(item) for item in spec_value_2_candidates) if value), None)

            if (result['spec_name'] and result['spec_value']) or (result['spec_name_2'] and result['spec_value_2']):
                return result

            spec_text_candidates = _extract_candidate_dict_values(
                candidate_payload,
                keys={
                    'skuinfo', 'sku_info', 'skutext', 'sku_text', 'skudesc', 'sku_desc',
                    'specinfo', 'spec_info', 'spectext', 'spec_text', 'specdesc', 'spec_desc'
                }
            )
            for spec_text in spec_text_candidates:
                parsed = _parse_spec_pairs(spec_text)
                if not result['spec_name'] and parsed.get('spec_name'):
                    result['spec_name'] = parsed.get('spec_name')
                if not result['spec_value'] and parsed.get('spec_value'):
                    result['spec_value'] = parsed.get('spec_value')
                if not result['spec_name_2'] and parsed.get('spec_name_2'):
                    result['spec_name_2'] = parsed.get('spec_name_2')
                if not result['spec_value_2'] and parsed.get('spec_value_2'):
                    result['spec_value_2'] = parsed.get('spec_value_2')
                if (
                    (result['spec_name'] and result['spec_value']) or
                    (result['spec_name_2'] and result['spec_value_2'])
                ):
                    break

            return result

        def _pick_if_missing(existing_value: Any, incoming_value: Any) -> Optional[str]:
            normalized_incoming = _normalize_optional_text(incoming_value)
            if not normalized_incoming:
                return None
            normalized_existing = _normalize_optional_text(existing_value)
            if normalized_existing:
                return None
            return normalized_incoming

        def _extract_order_ids_from_payload(payload_obj: Any, xianyu_instance: Any) -> List[str]:
            order_ids: List[str] = []
            seen_ids = set()

            if (
                xianyu_instance
                and hasattr(xianyu_instance, '_collect_order_id_candidate_texts')
                and hasattr(xianyu_instance, '_extract_order_id_from_candidate_text')
            ):
                try:
                    candidates = xianyu_instance._collect_order_id_candidate_texts(payload_obj, root='manual_sync')
                    for source, candidate_text in candidates:
                        try:
                            order_id = xianyu_instance._extract_order_id_from_candidate_text(candidate_text, source=source)
                        except Exception:
                            order_id = None
                        normalized = str(order_id or '').strip()
                        if normalized and normalized not in seen_ids:
                            seen_ids.add(normalized)
                            order_ids.append(normalized)
                except Exception:
                    pass

            if not order_ids:
                text = unquote(_safe_json_dumps(payload_obj))
                fallback_patterns = [
                    r'orderId(?:=|:|%3[Dd]|\\u003[dD])\s*"?(\d{10,})',
                    r'bizOrderId["\']?\s*[:=]\s*"?(\d{10,})',
                    r'order[_-]?id["\']?\s*[:=]\s*"?(\d{10,})',
                    r'updateKey["\']?\s*[:=]\s*["\']([^"\']+)',
                ]
                for pattern in fallback_patterns:
                    for match in re.findall(pattern, text):
                        if isinstance(match, tuple):
                            match = next((part for part in match if part), '')
                        candidate = str(match or '').strip()
                        if 'trade_' in candidate and ':' in candidate:
                            trade_match = re.search(r'\d{16,}', candidate)
                            if trade_match:
                                candidate = trade_match.group(0)
                        if candidate.isdigit() and len(candidate) >= 10 and candidate not in seen_ids:
                            seen_ids.add(candidate)
                            order_ids.append(candidate)
            return order_ids

        def _extract_sessions(response_json: Dict[str, Any]) -> List[Dict[str, Any]]:
            data = response_json.get('data')
            if isinstance(data, str):
                try:
                    data = json.loads(data)
                except Exception:
                    data = None

            if isinstance(data, dict):
                for key in ('sessions', 'sessionList', 'list'):
                    value = data.get(key)
                    if isinstance(value, list):
                        return [item for item in value if isinstance(item, dict)]

            sessions: List[Dict[str, Any]] = []

            def walk(node: Any, depth: int = 0):
                if depth > 6 or sessions:
                    return
                if isinstance(node, dict):
                    for value in node.values():
                        walk(value, depth + 1)
                        if sessions:
                            return
                elif isinstance(node, list):
                    dict_items = [item for item in node if isinstance(item, dict)]
                    if dict_items:
                        has_session_shape = any(
                            ('sessionId' in item)
                            or ('summary' in item)
                            or ('message' in item and isinstance(item.get('message'), dict))
                            for item in dict_items
                        )
                        if has_session_shape:
                            sessions.extend(dict_items)
                            return
                    for item in node[:40]:
                        walk(item, depth + 1)
                        if sessions:
                            return

            walk(response_json)
            return sessions

        def _extract_messages(response_json: Dict[str, Any]) -> List[Dict[str, Any]]:
            data = response_json.get('data')
            if isinstance(data, str):
                try:
                    data = json.loads(data)
                except Exception:
                    data = None

            if isinstance(data, dict):
                for key in ('messages', 'messageList', 'msgs', 'list'):
                    value = data.get(key)
                    if isinstance(value, list):
                        return [item for item in value if isinstance(item, dict)]

            messages: List[Dict[str, Any]] = []

            def walk(node: Any, depth: int = 0):
                if depth > 8:
                    return
                if isinstance(node, dict):
                    for value in node.values():
                        walk(value, depth + 1)
                elif isinstance(node, list):
                    dict_items = [item for item in node if isinstance(item, dict)]
                    if dict_items and any(
                        any(k in item for k in ('updateKey', 'reminderUrl', 'targetUrl', 'content'))
                        for item in dict_items
                    ):
                        messages.extend(dict_items)
                    for item in node[:60]:
                        walk(item, depth + 1)

            walk(response_json)
            return messages

        def _to_timestamp_ms(raw_value: Any) -> Optional[int]:
            if raw_value is None:
                return None

            numeric_value: Optional[float] = None
            if isinstance(raw_value, (int, float)):
                numeric_value = float(raw_value)
            else:
                text = str(raw_value).strip()
                if not text:
                    return None
                if re.fullmatch(r'\d+(?:\.\d+)?', text):
                    try:
                        numeric_value = float(text)
                    except Exception:
                        numeric_value = None
                else:
                    normalized_text = text.replace('Z', '+00:00')
                    try:
                        parsed_dt = datetime.fromisoformat(normalized_text)
                        return int(parsed_dt.timestamp() * 1000)
                    except Exception:
                        return None

            if numeric_value is None or numeric_value <= 0:
                return None

            # 微秒/毫秒/秒三种常见时间戳兜底
            if numeric_value > 10_000_000_000_000:
                return int(numeric_value / 1000)
            if numeric_value > 10_000_000_000:
                return int(numeric_value)
            if numeric_value > 1_000_000_000:
                return int(numeric_value * 1000)
            return None

        def _extract_timestamp_ms(payload_obj: Any) -> Optional[int]:
            time_key_candidates = _extract_candidate_dict_values(
                payload_obj,
                keys={
                    'timestamp', 'time', 'msgtime', 'sendtime', 'createtime', 'createdat',
                    'updatetime', 'updateat', 'modifiedtime', 'lastmodifiedtime',
                    'gmtcreate', 'gmtmodified'
                }
            )
            for candidate in time_key_candidates:
                ts_ms = _to_timestamp_ms(candidate)
                if ts_ms:
                    return ts_ms
            return None

        async def _call_mtop_api(
            *,
            api_name: str,
            api_version: str,
            payload_obj: Dict[str, Any],
            cookie_string: str,
            proxy_url: Optional[str] = None
        ) -> Tuple[Dict[str, Any], str, Optional[str]]:
            cookie_string = str(cookie_string or '').strip()
            if not cookie_string:
                return {}, cookie_string, "cookie为空"

            cookies_map = trans_cookies(cookie_string)
            if '_m_h5_tk' not in cookies_map:
                fallback_cookie_map: Dict[str, str] = {}
                for cookie_part in cookie_string.split(';'):
                    if '=' not in cookie_part:
                        continue
                    key, value = cookie_part.split('=', 1)
                    key = key.strip()
                    if key:
                        fallback_cookie_map[key] = value.strip()
                if fallback_cookie_map:
                    cookies_map = fallback_cookie_map
            token = str(cookies_map.get('_m_h5_tk') or '').split('_')[0]
            if not token:
                return {}, cookie_string, "cookie缺少_m_h5_tk"

            params = {
                'jsv': '2.7.2',
                'appKey': '34839810',
                't': str(int(time.time() * 1000)),
                'sign': '',
                'v': api_version,
                'type': 'originaljson',
                'accountSite': 'xianyu',
                'dataType': 'json',
                'timeout': '20000',
                'api': api_name,
                'sessionOption': 'AutoLoginOnly',
            }
            data_val = _safe_json_dumps(payload_obj)
            params['sign'] = generate_sign(params['t'], token, data_val)
            api_url = f'https://h5api.m.goofish.com/h5/{api_name}/{api_version}/'
            headers = {
                'accept': 'application/json',
                'content-type': 'application/x-www-form-urlencoded',
                'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                              '(KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36',
                'origin': 'https://www.goofish.com',
                'referer': 'https://www.goofish.com/',
                'cookie': cookie_string,
            }

            timeout_obj = aiohttp.ClientTimeout(total=20)
            updated_cookie_string = cookie_string
            try:
                async with aiohttp.ClientSession(headers=headers, timeout=timeout_obj) as session:
                    async with session.post(
                        api_url,
                        params=params,
                        data={'data': data_val},
                        proxy=proxy_url
                    ) as response:
                        try:
                            response_json = await response.json(content_type=None)
                        except Exception:
                            response_text = await response.text()
                            return {}, updated_cookie_string, f"响应解析失败: HTTP {response.status}, body={response_text[:200]}"

                        try:
                            set_cookie_headers = response.headers.getall('set-cookie', [])
                        except Exception:
                            set_cookie_headers = []

                        if set_cookie_headers:
                            for cookie_item in set_cookie_headers:
                                if '=' not in cookie_item:
                                    continue
                                cookie_pair = cookie_item.split(';', 1)[0]
                                name, value = cookie_pair.split('=', 1)
                                if name.strip():
                                    cookies_map[name.strip()] = value.strip()
                            updated_cookie_string = '; '.join([f'{k}={v}' for k, v in cookies_map.items()])

                        return response_json if isinstance(response_json, dict) else {}, updated_cookie_string, None
            except Exception as request_error:
                return {}, updated_cookie_string, str(request_error)

        for cookie_id in target_cookie_ids:
            xianyu_instance = cookie_manager.manager.get_xianyu_instance(cookie_id) if cookie_manager.manager else None
            if not xianyu_instance:
                skipped_accounts += 1
                results.append({
                    "cookie_id": cookie_id,
                    "success": False,
                    "message": "账号未运行，已跳过",
                    "processed_orders": 0,
                    "success_orders": 0,
                    "failed_orders": 0,
                })
                continue

            synced_accounts += 1
            account_processed = 0
            account_success = 0
            account_failed = 0
            account_discovered = 0
            account_new = 0
            account_seller_fallback_discovered = 0
            account_seller_fallback_new = 0
            account_seller_fallback_processed = 0
            processed_order_ids = set()
            discovered_order_ids = set()
            cookie_string = _extract_cookie_string(cookie_id, xianyu_instance)
            current_proxy_url = getattr(xianyu_instance, '_http_proxy_url', None)

            orders = db_manager.get_orders_by_cookie(
                cookie_id,
                limit=max(limit * 3, 60),
                days=days
            ) or []

            def _priority(order: Dict[str, Any]) -> int:
                status = str(order.get('order_status') or '').strip()
                if status in ('processing', 'pending_payment', 'pending_ship', 'unknown'):
                    return 0
                return 1

            orders.sort(key=lambda order: str(order.get('created_at') or ''), reverse=True)
            orders.sort(key=_priority)
            orders_to_sync = orders[:limit]

            for order in orders_to_sync:
                order_id = str(order.get('order_id') or '').strip()
                if not order_id:
                    continue
                if order_id in processed_order_ids:
                    continue
                account_processed += 1
                total_processed += 1
                processed_order_ids.add(order_id)

                try:
                    result = await xianyu_instance.fetch_order_detail_info(
                        order_id=order_id,
                        item_id=order.get('item_id'),
                        buyer_id=order.get('buyer_id'),
                        sid=order.get('sid'),
                        force_refresh=True
                    )
                    if result:
                        account_success += 1
                        total_success += 1
                        try:
                            publish_order_update_event(order_id, source='manual_sync_recent')
                        except Exception:
                            pass
                    else:
                        account_failed += 1
                        total_failed += 1
                except Exception:
                    account_failed += 1
                    total_failed += 1

            session_payload = {
                "sessionTypes": "[1]",
                "fetchNum": session_fetch_num,
                "includeLastMessage": True
            }
            session_json, updated_cookie_string, session_error = await _call_mtop_api(
                api_name='mtop.taobao.idlemessage.pc.session.sync',
                api_version='3.0',
                payload_obj=session_payload,
                cookie_string=cookie_string,
                proxy_url=current_proxy_url,
            )
            if updated_cookie_string and updated_cookie_string != cookie_string:
                cookie_string = updated_cookie_string
                try:
                    xianyu_instance.cookies_str = updated_cookie_string
                    xianyu_instance.cookies = trans_cookies(updated_cookie_string)
                except Exception:
                    pass

            sessions = []
            if session_error:
                log_with_user('warning', f"主动同步会话失败: cookie={cookie_id}, error={session_error}", current_user)
            elif _is_success_ret(session_json):
                sessions = _extract_sessions(session_json)
            else:
                ret_info = session_json.get('ret') if isinstance(session_json, dict) else None
                log_with_user('warning', f"主动同步会话返回异常: cookie={cookie_id}, ret={ret_info}", current_user)

            for session in sessions[:discover_limit]:
                session_id = str(
                    session.get('sessionId')
                    or session.get('id')
                    or session.get('session_id')
                    or ''
                ).strip()
                if not session_id:
                    continue
                session_ts_ms = _extract_timestamp_ms(session)
                if cutoff_ts_ms and session_ts_ms and session_ts_ms < cutoff_ts_ms:
                    continue

                summary = session.get('summary')
                if not isinstance(summary, dict):
                    summary = ((session.get('message') or {}).get('summary') if isinstance(session.get('message'), dict) else {}) or {}
                message_version = _parse_int(summary.get('version'), default=0)
                session_item_id = _extract_item_id(session) or ''
                session_sid = session_id if '@' in session_id else f"{session_id}@goofish"
                buyer_id_candidates = _extract_candidate_dict_values(
                    session,
                    keys={'targetuserid', 'senderuserid', 'buyerid', 'userid', 'receiverid', 'touserid'}
                )
                session_buyer_id = next((value for value in buyer_id_candidates if value), None)
                buyer_nick_candidates = _extract_candidate_dict_values(
                    session,
                    keys={'targetnick', 'sendernick', 'buyernick', 'nickname', 'nick', 'displayname'}
                )
                session_buyer_nick = next((value for value in buyer_nick_candidates if value), None)

                message_req_payload = {
                    "req": _safe_json_dumps({
                        "type": 1,
                        "fetchs": message_fetch_num,
                        "sessionId": session_id,
                        "version": message_version,
                        "start": 0,
                        "includeRequestMsg": True
                    })
                }
                message_json, updated_cookie_string, message_error = await _call_mtop_api(
                    api_name='mtop.taobao.idlemessage.pc.message.sync',
                    api_version='1.0',
                    payload_obj=message_req_payload,
                    cookie_string=cookie_string,
                    proxy_url=current_proxy_url,
                )
                if updated_cookie_string and updated_cookie_string != cookie_string:
                    cookie_string = updated_cookie_string
                    try:
                        xianyu_instance.cookies_str = updated_cookie_string
                        xianyu_instance.cookies = trans_cookies(updated_cookie_string)
                    except Exception:
                        pass

                if message_error:
                    continue
                if not _is_success_ret(message_json):
                    continue

                messages = _extract_messages(message_json)
                if not messages:
                    continue

                for message_item in messages:
                    message_ts_ms = _extract_timestamp_ms(message_item) or session_ts_ms
                    if cutoff_ts_ms and message_ts_ms and message_ts_ms < cutoff_ts_ms:
                        continue
                    discovered_ids = _extract_order_ids_from_payload(
                        {"session": session, "message": message_item},
                        xianyu_instance=xianyu_instance
                    )
                    if not discovered_ids:
                        continue

                    message_item_id = _extract_item_id(message_item) or session_item_id
                    buyer_id_candidates = _extract_candidate_dict_values(
                        message_item,
                        keys={'senderuserid', 'buyerid', 'userid', 'receiverid', 'touserid'}
                    )
                    message_buyer_id = next((value for value in buyer_id_candidates if value), None) or session_buyer_id
                    buyer_nick_candidates = _extract_candidate_dict_values(
                        message_item,
                        keys={'sendernick', 'buyernick', 'nickname', 'nick', 'displayname'}
                    )
                    message_buyer_nick = next((value for value in buyer_nick_candidates if value), None) or session_buyer_nick

                    for order_id in discovered_ids:
                        normalized_order_id = str(order_id or '').strip()
                        if not normalized_order_id:
                            continue
                        if normalized_order_id in discovered_order_ids:
                            continue

                        existing_order = db_manager.get_order_by_id(normalized_order_id)
                        if existing_order and str(existing_order.get('cookie_id') or '').strip() not in {'', str(cookie_id)}:
                            continue

                        discovered_order_ids.add(normalized_order_id)
                        account_discovered += 1
                        total_discovered += 1

                        if not existing_order:
                            account_new += 1
                            total_new += 1
                            if hasattr(xianyu_instance, '_preload_basic_order_info'):
                                try:
                                    xianyu_instance._preload_basic_order_info(
                                        normalized_order_id,
                                        item_id=message_item_id,
                                        buyer_id=message_buyer_id,
                                        sid=session_sid,
                                        buyer_nick=message_buyer_nick
                                    )
                                except Exception:
                                    db_manager.insert_or_update_order(
                                        order_id=normalized_order_id,
                                        item_id=message_item_id,
                                        buyer_id=message_buyer_id,
                                        buyer_nick=message_buyer_nick,
                                        sid=session_sid,
                                        cookie_id=cookie_id,
                                        order_status='processing'
                                    )
                            else:
                                db_manager.insert_or_update_order(
                                    order_id=normalized_order_id,
                                    item_id=message_item_id,
                                    buyer_id=message_buyer_id,
                                    buyer_nick=message_buyer_nick,
                                    sid=session_sid,
                                    cookie_id=cookie_id,
                                    order_status='processing'
                                )

                        if normalized_order_id in processed_order_ids:
                            continue

                        account_processed += 1
                        total_processed += 1
                        processed_order_ids.add(normalized_order_id)

                        detail_item_id = message_item_id or (existing_order or {}).get('item_id')
                        detail_buyer_id = message_buyer_id or (existing_order or {}).get('buyer_id')
                        detail_sid = session_sid or (existing_order or {}).get('sid')
                        detail_buyer_nick = message_buyer_nick or (existing_order or {}).get('buyer_nick')

                        try:
                            detail_result = await xianyu_instance.fetch_order_detail_info(
                                order_id=normalized_order_id,
                                item_id=detail_item_id,
                                buyer_id=detail_buyer_id,
                                sid=detail_sid,
                                force_refresh=True,
                                buyer_nick=detail_buyer_nick
                            )
                            if detail_result:
                                account_success += 1
                                total_success += 1
                                try:
                                    publish_order_update_event(normalized_order_id, source='manual_sync_recent_discovery')
                                except Exception:
                                    pass
                            else:
                                account_failed += 1
                                total_failed += 1
                        except Exception:
                            account_failed += 1
                            total_failed += 1

            fallback_threshold = max(1, min(limit, 3))
            should_try_seller_fallback = force_seller_fallback or bool(session_error) or account_discovered < fallback_threshold
            if should_try_seller_fallback and hasattr(xianyu_instance, 'discover_recent_orders_via_seller_page'):
                try:
                    fallback_candidates = await xianyu_instance.discover_recent_orders_via_seller_page(
                        max_orders=max(discover_limit, limit),
                        timeout_seconds=20,
                    ) or []
                except Exception as fallback_error:
                    fallback_candidates = []
                    log_with_user(
                        'warning',
                        f"官方页兜底抓单失败: cookie={cookie_id}, error={str(fallback_error)}",
                        current_user
                    )

                for candidate in fallback_candidates:
                    normalized_order_id = str(candidate.get('order_id') or '').strip()
                    if not normalized_order_id:
                        continue
                    if not normalized_order_id.isdigit() or len(normalized_order_id) < 10:
                        continue
                    if normalized_order_id in discovered_order_ids:
                        continue

                    existing_order = db_manager.get_order_by_id(normalized_order_id)
                    if existing_order and str(existing_order.get('cookie_id') or '').strip() not in {'', str(cookie_id)}:
                        continue

                    candidate_item_id = str(candidate.get('item_id') or '').strip() or None
                    if candidate_item_id and (not candidate_item_id.isdigit() or len(candidate_item_id) < 6):
                        candidate_item_id = None
                    candidate_buyer_id = str(candidate.get('buyer_id') or '').strip() or None
                    candidate_buyer_nick = str(candidate.get('buyer_nick') or '').strip() or None
                    candidate_sid = str(candidate.get('sid') or '').strip() or None
                    if candidate_sid and '@' not in candidate_sid:
                        candidate_sid = f"{candidate_sid}@goofish"
                    candidate_order_status = str(candidate.get('order_status') or '').strip()
                    normalized_candidate_status = (
                        db_manager._normalize_order_status(candidate_order_status)
                        if candidate_order_status else 'processing'
                    )
                    if not normalized_candidate_status:
                        normalized_candidate_status = 'processing'
                    candidate_enrichment = _extract_fallback_order_enrichment(candidate)
                    candidate_spec_name = candidate_enrichment.get('spec_name')
                    candidate_spec_value = candidate_enrichment.get('spec_value')
                    candidate_spec_name_2 = candidate_enrichment.get('spec_name_2')
                    candidate_spec_value_2 = candidate_enrichment.get('spec_value_2')
                    candidate_quantity = candidate_enrichment.get('quantity')
                    candidate_amount = candidate_enrichment.get('amount')

                    discovered_order_ids.add(normalized_order_id)
                    account_discovered += 1
                    total_discovered += 1
                    account_seller_fallback_discovered += 1
                    total_seller_fallback_discovered += 1

                    if not existing_order:
                        account_new += 1
                        total_new += 1
                        account_seller_fallback_new += 1
                        total_seller_fallback_new += 1

                    save_item_id = candidate_item_id if not existing_order else _pick_if_missing(existing_order.get('item_id'), candidate_item_id)
                    save_buyer_id = candidate_buyer_id if not existing_order else _pick_if_missing(existing_order.get('buyer_id'), candidate_buyer_id)
                    save_buyer_nick = candidate_buyer_nick if not existing_order else _pick_if_missing(existing_order.get('buyer_nick'), candidate_buyer_nick)
                    save_sid = candidate_sid if not existing_order else _pick_if_missing(existing_order.get('sid'), candidate_sid)
                    save_spec_name = candidate_spec_name if not existing_order else _pick_if_missing(existing_order.get('spec_name'), candidate_spec_name)
                    save_spec_value = candidate_spec_value if not existing_order else _pick_if_missing(existing_order.get('spec_value'), candidate_spec_value)
                    save_spec_name_2 = candidate_spec_name_2 if not existing_order else _pick_if_missing(existing_order.get('spec_name_2'), candidate_spec_name_2)
                    save_spec_value_2 = candidate_spec_value_2 if not existing_order else _pick_if_missing(existing_order.get('spec_value_2'), candidate_spec_value_2)
                    save_quantity = candidate_quantity if not existing_order else _pick_if_missing(existing_order.get('quantity'), candidate_quantity)
                    save_amount = candidate_amount if not existing_order else _pick_if_missing(existing_order.get('amount'), candidate_amount)
                    save_order_status = normalized_candidate_status if not existing_order else _pick_if_missing(existing_order.get('order_status'), normalized_candidate_status)

                    if not existing_order and hasattr(xianyu_instance, '_preload_basic_order_info'):
                        try:
                            xianyu_instance._preload_basic_order_info(
                                normalized_order_id,
                                item_id=candidate_item_id,
                                buyer_id=candidate_buyer_id,
                                sid=candidate_sid,
                                buyer_nick=candidate_buyer_nick,
                            )
                        except Exception:
                            pass

                    snapshot_saved = db_manager.insert_or_update_order(
                        order_id=normalized_order_id,
                        item_id=save_item_id,
                        buyer_id=save_buyer_id,
                        buyer_nick=save_buyer_nick,
                        sid=save_sid,
                        spec_name=save_spec_name,
                        spec_value=save_spec_value,
                        spec_name_2=save_spec_name_2,
                        spec_value_2=save_spec_value_2,
                        quantity=save_quantity,
                        amount=save_amount,
                        cookie_id=cookie_id,
                        order_status=save_order_status
                    )
                    if snapshot_saved:
                        try:
                            publish_order_update_event(normalized_order_id, source='manual_sync_recent_seller_snapshot')
                        except Exception:
                            pass

                    if normalized_order_id in processed_order_ids:
                        continue

                    account_processed += 1
                    total_processed += 1
                    account_seller_fallback_processed += 1
                    total_seller_fallback_processed += 1
                    processed_order_ids.add(normalized_order_id)

                    detail_item_id = candidate_item_id or (existing_order or {}).get('item_id')
                    detail_buyer_id = candidate_buyer_id or (existing_order or {}).get('buyer_id')
                    detail_sid = candidate_sid or (existing_order or {}).get('sid')
                    detail_buyer_nick = candidate_buyer_nick or (existing_order or {}).get('buyer_nick')

                    try:
                        detail_result = await xianyu_instance.fetch_order_detail_info(
                            order_id=normalized_order_id,
                            item_id=detail_item_id,
                            buyer_id=detail_buyer_id,
                            sid=detail_sid,
                            force_refresh=True,
                            buyer_nick=detail_buyer_nick
                        )
                        if detail_result:
                            account_success += 1
                            total_success += 1
                            try:
                                publish_order_update_event(normalized_order_id, source='manual_sync_recent_seller_fallback')
                            except Exception:
                                pass
                        else:
                            account_failed += 1
                            total_failed += 1
                    except Exception:
                        account_failed += 1
                        total_failed += 1

            results.append({
                "cookie_id": cookie_id,
                "success": True,
                "message": (
                    f"已同步 {account_success}/{account_processed} 条订单，发现 {account_discovered} 条新线索"
                    f"（新入库 {account_new} 条，官方页兜底发现 {account_seller_fallback_discovered} 条）"
                ),
                "processed_orders": account_processed,
                "success_orders": account_success,
                "failed_orders": account_failed,
                "discovered_orders": account_discovered,
                "new_orders": account_new,
                "seller_fallback_discovered": account_seller_fallback_discovered,
                "seller_fallback_new": account_seller_fallback_new,
                "seller_fallback_processed": account_seller_fallback_processed,
                "force_seller_fallback": force_seller_fallback,
                "days": days,
            })

        return {
            "success": True,
            "message": (
                f"同步完成：成功 {total_success} 条，失败 {total_failed} 条，发现 {total_discovered} 条订单线索"
                f"（新入库 {total_new} 条，官方页兜底发现 {total_seller_fallback_discovered} 条）"
            ),
            "data": {
                "total_accounts": len(target_cookie_ids),
                "synced_accounts": synced_accounts,
                "skipped_accounts": skipped_accounts,
                "processed_orders": total_processed,
                "success_orders": total_success,
                "failed_orders": total_failed,
                "discovered_orders": total_discovered,
                "new_orders": total_new,
                "seller_fallback_discovered": total_seller_fallback_discovered,
                "seller_fallback_new": total_seller_fallback_new,
                "seller_fallback_processed": total_seller_fallback_processed,
                "force_seller_fallback": force_seller_fallback,
                "days": days,
                "results": results
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        log_with_user('error', f"主动同步最近订单失败: {str(e)}", current_user)
        raise HTTPException(status_code=500, detail=f"主动同步最近订单失败: {str(e)}")


@app.get('/api/orders/stream')
def stream_user_orders(current_user: Dict[str, Any] = Depends(get_current_user)):
    """订单实时事件流，仅在订单页激活时使用。"""
    user_id = current_user['user_id']
    subscriber = order_event_hub.subscribe(user_id)

    def event_generator():
        try:
            yield format_sse_event('stream.ready', {'type': 'stream.ready', 'timestamp': int(time.time() * 1000)})
            while True:
                try:
                    event = subscriber.get(timeout=25)
                    yield format_sse_event(event.get('type', 'message'), event)
                except queue.Empty:
                    yield format_sse_event('ping', {'type': 'ping', 'timestamp': int(time.time() * 1000)})
        finally:
            order_event_hub.unsubscribe(user_id, subscriber)

    return StreamingResponse(
        event_generator(),
        media_type='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no',
        }
    )


@app.get('/api/orders/{order_id}/proxy-info')
def get_order_proxy_infos(order_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取指定订单的代拍信息时间线（只读）"""
    try:
        from db_manager import db_manager

        user_id = current_user['user_id']
        order = db_manager.get_order_by_id(order_id)
        if not order:
            raise HTTPException(status_code=404, detail="订单不存在")

        cookie_id = order.get('cookie_id')
        cookie_info = db_manager.get_cookie_details(cookie_id) if cookie_id else None
        if not cookie_info or cookie_info.get('user_id') != user_id:
            raise HTTPException(status_code=403, detail="无权查看此订单")

        records = db_manager.get_order_proxy_infos(order_id=order_id, user_id=user_id, limit=500)
        return {
            "success": True,
            "order_id": order_id,
            "count": len(records),
            "data": records,
        }
    except HTTPException:
        raise
    except Exception as e:
        log_with_user('error', f"查询订单代拍信息失败: order_id={order_id}, error={str(e)}", current_user)
        raise HTTPException(status_code=500, detail=f"查询订单代拍信息失败: {str(e)}")


@app.get('/api/proxy-info/recent')
def get_recent_proxy_infos(
    limit: int = Query(default=20, ge=1, le=200),
    days: int = Query(default=0, ge=0, le=365),
    cookie_id: str = Query(default=""),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """获取当前用户最近代拍信息记录（只读）"""
    try:
        from db_manager import db_manager

        user_id = current_user['user_id']
        cookie_id = str(cookie_id or "").strip()
        days = max(0, min(int(days or 0), 365))
        if cookie_id:
            user_cookies = db_manager.get_all_cookies(user_id) or {}
            if cookie_id not in user_cookies:
                raise HTTPException(status_code=403, detail="无权访问该 cookie_id")

        records = db_manager.get_recent_order_proxy_infos(
            user_id=user_id,
            limit=limit,
            cookie_id=cookie_id or None,
            days=days
        )
        return {
            "success": True,
            "total": len(records),
            "data": records,
            "filters": {
                "cookie_id": cookie_id or None,
                "days": days
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        log_with_user('error', f"查询最近代拍信息失败: {str(e)}", current_user)
        raise HTTPException(status_code=500, detail=f"查询最近代拍信息失败: {str(e)}")


@app.get('/api/proxy-info/keywords')
def get_proxy_capture_keywords(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取当前用户的代拍采集关键词配置。"""
    try:
        user_id = int(current_user['user_id'])
        setting = db_manager.get_user_setting(user_id, 'proxy_capture_keywords')
        customized_keywords = normalize_proxy_capture_keywords(setting.get('value')) if setting else []
        using_customized = len(customized_keywords) > 0
        effective_keywords = list(customized_keywords)
        return {
            "success": True,
            "keywords": effective_keywords,
            "customized": using_customized,
            "default_keywords": [],
            "max_keywords": PROXY_CAPTURE_MAX_KEYWORDS,
            "max_keyword_length": PROXY_CAPTURE_KEYWORD_MAX_LEN,
        }
    except Exception as e:
        log_with_user('error', f"查询代拍关键词配置失败: {str(e)}", current_user)
        raise HTTPException(status_code=500, detail=f"查询代拍关键词配置失败: {str(e)}")


@app.put('/api/proxy-info/keywords')
def update_proxy_capture_keywords(payload: Dict[str, Any], current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新当前用户的代拍采集关键词配置。"""
    try:
        from XianyuAutoAsync import XianyuLive
        user_id = int(current_user['user_id'])
        use_default = bool(payload.get('use_default', False))
        if use_default:
            saved = db_manager.set_user_setting(
                user_id=user_id,
                key='proxy_capture_keywords',
                value='',
                description='付款后代拍信息采集关键词（空值=不采集）',
            )
            if not saved:
                raise HTTPException(status_code=500, detail='清空代拍关键词配置失败')
            try:
                XianyuLive.invalidate_proxy_keyword_cache(user_id=user_id)
            except Exception:
                pass
            return {
                "success": True,
                "keywords": [],
                "customized": False,
                "message": "已清空关键词，代拍采集已暂停",
            }

        if 'keywords' not in payload:
            raise HTTPException(status_code=400, detail='缺少 keywords 字段')

        keywords = normalize_proxy_capture_keywords(payload.get('keywords'))
        if not keywords:
            raise HTTPException(status_code=400, detail='关键词不能为空，请至少填写1个关键词')

        saved = db_manager.set_user_setting(
            user_id=user_id,
            key='proxy_capture_keywords',
            value=json.dumps(keywords, ensure_ascii=False),
            description='付款后代拍信息采集关键词（JSON数组）',
        )
        if not saved:
            raise HTTPException(status_code=500, detail='保存代拍关键词配置失败')
        try:
            XianyuLive.invalidate_proxy_keyword_cache(user_id=user_id)
        except Exception:
            pass

        return {
            "success": True,
            "keywords": keywords,
            "customized": True,
            "message": f"保存成功，共 {len(keywords)} 个关键词",
        }
    except HTTPException:
        raise
    except Exception as e:
        log_with_user('error', f"更新代拍关键词配置失败: {str(e)}", current_user)
        raise HTTPException(status_code=500, detail=f"更新代拍关键词配置失败: {str(e)}")


@app.delete('/api/orders/{order_id}')
def delete_user_order(order_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """删除当前用户自己的订单"""
    try:
        from db_manager import db_manager

        user_id = current_user['user_id']
        order = db_manager.get_order_by_id(order_id)
        if not order:
            raise HTTPException(status_code=404, detail="订单不存在")

        cookie_id = order.get('cookie_id')
        cookie_info = db_manager.get_cookie_details(cookie_id) if cookie_id else None
        if not cookie_info or cookie_info.get('user_id') != user_id:
            raise HTTPException(status_code=403, detail="无权删除此订单")

        success = db_manager.delete_order(order_id, cookie_id=cookie_id)
        if not success:
            raise HTTPException(status_code=400, detail="删除订单失败")

        log_with_user('info', f"删除订单成功: {order_id}", current_user)
        return {"success": True, "message": "订单删除成功"}
    except HTTPException:
        raise
    except Exception as e:
        log_with_user('error', f"删除订单失败: {order_id} - {mask_sensitive_text(e)}", current_user)
        raise HTTPException(status_code=500, detail="删除订单失败，请稍后重试")


@app.post('/api/orders/{order_id}/deliver')
async def manual_deliver_order(order_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """手动发货 - 根据订单信息匹配发货规则并发送卡券"""
    try:
        from db_manager import db_manager
        import cookie_manager

        user_id = current_user['user_id']
        log_with_user('info', f"手动发货请求: 订单 {order_id}", current_user)

        # 获取订单信息
        order = db_manager.get_order_by_id(order_id)
        if not order:
            return {"success": False, "delivered": False, "message": "订单不存在"}

        # 验证订单属于当前用户
        cookie_id = order.get('cookie_id')
        if not cookie_id:
            return {"success": False, "delivered": False, "message": "订单缺少账号信息"}

        cookie_info = db_manager.get_cookie_details(cookie_id)
        if not cookie_info or cookie_info.get('user_id') != user_id:
            return {"success": False, "delivered": False, "message": "无权操作此订单"}

        # 获取 XianyuLive 实例
        xianyu_instance = cookie_manager.manager.get_xianyu_instance(cookie_id) if cookie_manager.manager else None
        if not xianyu_instance:
            return {"success": False, "delivered": False, "message": f"账号 {cookie_id} 未运行，请先启动账号"}

        # 获取订单详情
        item_id = order.get('item_id')
        buyer_id = order.get('buyer_id')

        if not item_id:
            return {"success": False, "delivered": False, "message": "订单缺少商品信息"}

        if not buyer_id:
            return {"success": False, "delivered": False, "message": "订单缺少买家信息，无法发送消息"}

        # 获取商品标题
        item_info = db_manager.get_item_info(cookie_id, item_id)
        item_title = item_info.get('item_title', '') if item_info else ''

        try:
            expected_quantity = max(1, int(order.get('quantity') or 1))
        except (TypeError, ValueError):
            expected_quantity = 1

        progress_summary_before = xianyu_instance._summarize_delivery_progress(order_id, expected_quantity)
        pending_finalize_units = list(progress_summary_before.get('pending_finalize_unit_indexes') or [])
        finalize_completed_units = 0
        for unit_index in pending_finalize_units:
            pending_finalize_meta = xianyu_instance._get_pending_delivery_finalization_meta(order_id, unit_index)
            if not pending_finalize_meta:
                continue

            finalize_result = await xianyu_instance._finalize_delivery_after_send(
                delivery_meta=pending_finalize_meta,
                order_id=order_id,
                item_id=item_id
            )
            if not finalize_result.get('success'):
                xianyu_instance._persist_delivery_finalization_state(
                    order_id=order_id,
                    item_id=item_id,
                    buyer_id=buyer_id,
                    delivery_meta=pending_finalize_meta,
                    channel='manual',
                    status='sent',
                    last_error=finalize_result.get('error') or f'检测到第 {unit_index} 个发货单元已发送记录，但补完成收尾失败'
                )
                return {"success": False, "delivered": False, "message": finalize_result.get('error') or f'检测到第 {unit_index} 个发货单元已发送记录，但补完成收尾失败'}

            xianyu_instance._persist_delivery_finalization_state(
                order_id=order_id,
                item_id=item_id,
                buyer_id=buyer_id,
                delivery_meta=pending_finalize_meta,
                channel='manual',
                status='finalized'
            )
            finalize_completed_units += 1

        if finalize_completed_units > 0:
            progress_after_finalize = xianyu_instance._sync_order_delivery_progress(
                order_id=order_id,
                cookie_id=cookie_id,
                expected_quantity=expected_quantity,
                context="手动发货补完成收尾成功"
            )
            publish_order_update_event(order_id, source='manual_delivery_finalize')
            log_with_user('info', f"检测到订单 {order_id} 存在待完成收尾记录，已先补完成 {finalize_completed_units} 个单元，继续执行补发", current_user)
        else:
            progress_after_finalize = progress_summary_before

        remaining_unit_indexes = list(progress_after_finalize.get('remaining_unit_indexes') or [])
        if not remaining_unit_indexes:
            aggregate_status = progress_after_finalize.get('aggregate_status')
            if aggregate_status == 'shipped':
                return {"success": True, "delivered": True, "message": "订单所有发货单元都已完成，本次仅补完成未收尾记录"}
            return {"success": True, "delivered": True, "message": "订单当前没有可补发的未完成单元"}

        unit_results = []

        def format_delivery_reason(reason: str, order_spec_mode: str = None, rule_spec_mode: str = None, item_config_mode: str = None) -> str:
            context_parts = []
            if order_spec_mode:
                context_parts.append(f"order_spec_mode={order_spec_mode}")
            if rule_spec_mode:
                context_parts.append(f"rule_spec_mode={rule_spec_mode}")
            if item_config_mode:
                context_parts.append(f"item_config_mode={item_config_mode}")

            if not context_parts:
                return reason

            reason_text = (reason or '').strip() or '未提供发货日志原因'
            if any(part.split('=')[0] + '=' in reason_text for part in context_parts):
                return reason_text
            return f"{reason_text} [{', '.join(context_parts)}]"

        for unit_index in remaining_unit_indexes:
            delivery_result = await xianyu_instance._auto_delivery(
                item_id=item_id,
                item_title=item_title,
                order_id=order_id,
                send_user_id=buyer_id,
                include_meta=True,
                delivery_unit_index=unit_index
            )

            if isinstance(delivery_result, dict):
                delivery_content = delivery_result.get('content')
                delivery_steps = delivery_result.get('delivery_steps') or []
                delivery_success = bool(delivery_result.get('success') and delivery_content)
                rule_id = delivery_result.get('rule_id')
                rule_keyword = delivery_result.get('rule_keyword')
                card_type = delivery_result.get('card_type')
                card_id = delivery_result.get('card_id')
                match_mode = delivery_result.get('match_mode')
                order_spec_mode = delivery_result.get('order_spec_mode')
                rule_spec_mode = delivery_result.get('rule_spec_mode')
                item_config_mode = delivery_result.get('item_config_mode')
                data_card_pending_consume = delivery_result.get('data_card_pending_consume')
                data_line = delivery_result.get('data_line')
                data_reservation_id = delivery_result.get('data_reservation_id')
                data_reservation_status = delivery_result.get('data_reservation_status')
                failure_reason = delivery_result.get('error')
            else:
                delivery_content = delivery_result
                delivery_steps = []
                delivery_success = bool(delivery_content)
                rule_id = None
                rule_keyword = None
                card_type = None
                card_id = None
                match_mode = None
                order_spec_mode = None
                rule_spec_mode = None
                item_config_mode = None
                data_card_pending_consume = None
                data_line = None
                data_reservation_id = None
                data_reservation_status = None
                failure_reason = None

            if delivery_success:
                if not delivery_steps:
                    delivery_steps = xianyu_instance._build_delivery_steps(delivery_content, '')

                try:
                    ws = getattr(xianyu_instance, 'ws', None)
                    if ws:
                        sid = order.get('sid', '')
                        if sid:
                            cid = sid.replace('@goofish', '')
                            log_with_user('info', f"手动发货: 使用现有WebSocket连接发送, cid={cid}, buyer_id={buyer_id}, unit={unit_index}", current_user)
                            await xianyu_instance._send_delivery_steps(
                                ws,
                                cid,
                                buyer_id,
                                delivery_steps,
                                log_prefix=f"手动发货 order_id={order_id} unit={unit_index}"
                            )
                        else:
                            log_with_user('warning', f"手动发货: 订单无sid，尝试使用buyer_id作为cid, unit={unit_index}", current_user)
                            await xianyu_instance._send_delivery_steps(
                                ws,
                                buyer_id,
                                buyer_id,
                                delivery_steps,
                                log_prefix=f"手动发货 order_id={order_id} unit={unit_index}"
                            )
                    else:
                        log_with_user('warning', f"手动发货: 无现有WebSocket连接，使用send_delivery_steps_once, unit={unit_index}", current_user)
                        await xianyu_instance.send_delivery_steps_once(buyer_id, item_id, delivery_steps)

                    if not xianyu_instance._mark_data_reservation_sent_if_needed({
                        'data_reservation_id': data_reservation_id,
                        'data_reservation_status': data_reservation_status
                    }):
                        xianyu_instance._release_data_reservation_if_needed(
                            {'data_reservation_id': data_reservation_id},
                            error=f'手动发货发送成功后标记预占已发送失败(unit={unit_index})'
                        )
                        unit_results.append({'unit_index': unit_index, 'status': 'failed', 'error': '批量数据预占标记已发送失败'})
                        continue

                    delivery_meta = {
                        'success': True,
                        'rule_id': rule_id,
                        'card_id': card_id,
                        'card_type': card_type,
                        'data_card_pending_consume': data_card_pending_consume,
                        'data_line': data_line,
                        'data_reservation_id': data_reservation_id,
                        'data_reservation_status': data_reservation_status,
                        'delivery_unit_index': unit_index,
                    }
                    xianyu_instance._persist_delivery_finalization_state(
                        order_id=order_id,
                        item_id=item_id,
                        buyer_id=buyer_id,
                        delivery_meta=delivery_meta,
                        channel='manual',
                        status='sent'
                    )

                    finalize_result = await xianyu_instance._finalize_delivery_after_send(
                        delivery_meta=delivery_meta,
                        order_id=order_id,
                        item_id=item_id
                    )
                    if not finalize_result.get('success'):
                        xianyu_instance._persist_delivery_finalization_state(
                            order_id=order_id,
                            item_id=item_id,
                            buyer_id=buyer_id,
                            delivery_meta=delivery_meta,
                            channel='manual',
                            status='sent',
                            last_error=finalize_result.get('error') or f'第 {unit_index} 个发货单元发送成功但提交发货副作用失败'
                        )
                        db_manager.create_delivery_log(
                            user_id=user_id,
                            cookie_id=cookie_id,
                            order_id=order_id,
                            item_id=item_id,
                            buyer_id=buyer_id,
                            buyer_nick=order.get('buyer_nick'),
                            rule_id=rule_id,
                            rule_keyword=rule_keyword,
                            card_type=card_type,
                            match_mode=match_mode,
                            channel='manual',
                            status='failed',
                            reason=format_delivery_reason(finalize_result.get('error') or f'第 {unit_index} 个发货单元发送成功但提交发货副作用失败', order_spec_mode, rule_spec_mode, item_config_mode)
                        )
                        unit_results.append({'unit_index': unit_index, 'status': 'pending_finalize', 'error': finalize_result.get('error') or '发送成功但提交发货副作用失败'})
                        continue

                    xianyu_instance._persist_delivery_finalization_state(
                        order_id=order_id,
                        item_id=item_id,
                        buyer_id=buyer_id,
                        delivery_meta=delivery_meta,
                        channel='manual',
                        status='finalized'
                    )
                    db_manager.create_delivery_log(
                        user_id=user_id,
                        cookie_id=cookie_id,
                        order_id=order_id,
                        item_id=item_id,
                        buyer_id=buyer_id,
                        buyer_nick=order.get('buyer_nick'),
                        rule_id=rule_id,
                        rule_keyword=rule_keyword,
                        card_type=card_type,
                        match_mode=match_mode,
                        channel='manual',
                        status='success',
                        reason=format_delivery_reason(f'手动发货第 {unit_index} 个单元发送成功', order_spec_mode, rule_spec_mode, item_config_mode)
                    )
                    unit_results.append({'unit_index': unit_index, 'status': 'finalized'})
                except Exception as send_error:
                    xianyu_instance._release_data_reservation_if_needed(
                        {'data_reservation_id': data_reservation_id},
                        error=f"手动发货发送失败(unit={unit_index}): {str(send_error)}"
                    )
                    db_manager.create_delivery_log(
                        user_id=user_id,
                        cookie_id=cookie_id,
                        order_id=order_id,
                        item_id=item_id,
                        buyer_id=buyer_id,
                        buyer_nick=order.get('buyer_nick'),
                        rule_id=rule_id,
                        rule_keyword=rule_keyword,
                        card_type=card_type,
                        match_mode=match_mode,
                        channel='manual',
                        status='failed',
                        reason=format_delivery_reason(f"第 {unit_index} 个发货单元消息发送失败: {str(send_error)}", order_spec_mode, rule_spec_mode, item_config_mode)
                    )
                    unit_results.append({'unit_index': unit_index, 'status': 'failed', 'error': str(send_error)})
            else:
                fail_reason = failure_reason or f"第 {unit_index} 个发货单元未匹配到发货规则，请检查卡券和发货规则配置"
                db_manager.create_delivery_log(
                    user_id=user_id,
                    cookie_id=cookie_id,
                    order_id=order_id,
                    item_id=item_id,
                    buyer_id=buyer_id,
                    buyer_nick=order.get('buyer_nick'),
                    rule_id=rule_id,
                    rule_keyword=rule_keyword,
                    card_type=card_type,
                    match_mode=match_mode,
                    channel='manual',
                    status='failed',
                    reason=format_delivery_reason(fail_reason, order_spec_mode, rule_spec_mode, item_config_mode)
                )
                unit_results.append({'unit_index': unit_index, 'status': 'failed', 'error': fail_reason})

        progress_summary_after = xianyu_instance._sync_order_delivery_progress(
            order_id=order_id,
            cookie_id=cookie_id,
            expected_quantity=expected_quantity,
            context="手动发货发送成功"
        )
        publish_order_update_event(order_id, source='manual_delivery')

        finalized_now = [r for r in unit_results if r.get('status') == 'finalized']
        pending_finalize_now = [r for r in unit_results if r.get('status') == 'pending_finalize']
        failed_now = [r for r in unit_results if r.get('status') == 'failed']

        message_parts = []
        if finalize_completed_units > 0:
            message_parts.append(f"已补完成 {finalize_completed_units} 个未收尾单元")
        if finalized_now:
            message_parts.append(f"本次补发成功 {len(finalized_now)} 个单元")
        if pending_finalize_now:
            message_parts.append(f"仍有 {len(pending_finalize_now)} 个单元待收尾")
        if failed_now:
            message_parts.append(f"仍有 {len(failed_now)} 个单元补发失败")

        aggregate_status = progress_summary_after.get('aggregate_status')
        if aggregate_status == 'shipped':
            message_parts.append(f"订单已全部完成（{progress_summary_after.get('finalized_count', 0)}/{expected_quantity}）")
        elif aggregate_status == 'partial_pending_finalize':
            message_parts.append(
                f"订单当前为部分待收尾（已完成 {progress_summary_after.get('finalized_count', 0)}/{expected_quantity}，待收尾 {progress_summary_after.get('pending_finalize_count', 0)}）"
            )
        elif aggregate_status == 'partial_success':
            message_parts.append(
                f"订单当前为部分发货（已完成 {progress_summary_after.get('finalized_count', 0)}/{expected_quantity}，待补发 {progress_summary_after.get('remaining_count', 0)}）"
            )

        delivered = bool(finalized_now or finalize_completed_units > 0)
        if not message_parts:
            message_parts.append("订单当前没有可推进的发货单元")

        return {"success": True, "delivered": delivered, "message": '，'.join(message_parts)}

    except Exception as e:
        log_with_user('error', f"手动发货异常: 订单 {order_id} - {str(e)}", current_user)
        import traceback
        logger.error(f"手动发货异常堆栈: {traceback.format_exc()}")
        return {"success": False, "delivered": False, "message": f"发货失败: {str(e)}"}


@app.post('/api/orders/{order_id}/refresh')
async def refresh_order_status(order_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """刷新订单状态 - 从闲鱼平台获取最新订单状态"""
    try:
        from db_manager import db_manager
        import cookie_manager

        user_id = current_user['user_id']
        log_with_user('info', f"刷新订单状态请求: 订单 {order_id}", current_user)

        # 获取订单信息
        order = db_manager.get_order_by_id(order_id)
        if not order:
            return {"success": False, "updated": False, "message": "订单不存在"}

        old_status = order.get('order_status', '')

        # 验证订单属于当前用户
        cookie_id = order.get('cookie_id')
        if not cookie_id:
            return {"success": False, "updated": False, "message": "订单缺少账号信息"}

        cookie_info = db_manager.get_cookie_details(cookie_id)
        if not cookie_info or cookie_info.get('user_id') != user_id:
            return {"success": False, "updated": False, "message": "无权操作此订单"}

        # 获取 XianyuLive 实例
        xianyu_instance = cookie_manager.manager.get_xianyu_instance(cookie_id) if cookie_manager.manager else None
        if not xianyu_instance:
            return {"success": False, "updated": False, "message": f"账号 {cookie_id} 未运行，请先启动账号"}

        # 获取订单详情（强制从闲鱼平台获取最新信息，跳过缓存）
        item_id = order.get('item_id')
        buyer_id = order.get('buyer_id')
        sid = order.get('sid')

        result = await xianyu_instance.fetch_order_detail_info(
            order_id=order_id,
            item_id=item_id,
            buyer_id=buyer_id,
            sid=sid,
            force_refresh=True  # 强制刷新，跳过缓存
        )

        if result:
            # 获取更新后的订单信息
            updated_order = db_manager.get_order_by_id(order_id)
            new_status = updated_order.get('order_status', '') if updated_order else ''
            status_changed = old_status != new_status
            log_with_user('info', f"刷新订单状态成功: 订单 {order_id}, 状态: {old_status} -> {new_status}", current_user)
            return {
                "success": True,
                "updated": status_changed,
                "new_status": new_status,
                "message": f"状态已更新: {new_status}" if status_changed else "订单状态无变化"
            }
        else:
            log_with_user('warning', f"刷新订单状态失败: 订单 {order_id}", current_user)
            return {"success": False, "updated": False, "message": "获取订单详情失败，请稍后重试"}

    except Exception as e:
        log_with_user('error', f"刷新订单状态异常: 订单 {order_id} - {str(e)}", current_user)
        import traceback
        logger.error(f"刷新订单状态异常堆栈: {traceback.format_exc()}")
        return {"success": False, "updated": False, "message": f"刷新失败: {str(e)}"}


# ==================== 自动更新接口 ====================

from auto_updater import get_updater, AutoUpdater
from pydantic import BaseModel as PydanticBaseModel

UPDATE_SOURCE_REPO_URL_KEY = "update_github_repo_url"
UPDATE_SOURCE_TOKEN_KEY = "update_github_token"
UPDATE_SOURCE_SAMPLE_URL = "https://github.com/sizhui2567/xianyu"


def _build_default_update_source() -> Dict[str, str]:
    owner = AutoUpdater.DEFAULT_GITHUB_OWNER
    repo = AutoUpdater.DEFAULT_GITHUB_REPO
    return {
        "github_owner": owner,
        "github_repo": repo,
        "normalized_repo_url": f"https://github.com/{owner}/{repo}",
    }


def _parse_update_repo_url(repo_url: str) -> Dict[str, str]:
    raw_value = str(repo_url or "").strip()
    if not raw_value:
        return _build_default_update_source()

    value = raw_value.strip()
    if value.startswith(("http://", "https://")):
        parsed = urlparse(value)
        netloc = (parsed.netloc or "").lower()
        if netloc not in {"github.com", "www.github.com"}:
            raise ValueError("更新源地址必须是 github.com 仓库地址")
        parts = [part for part in (parsed.path or "").split("/") if part]
    else:
        normalized_text = re.sub(r"^https?://", "", value, flags=re.IGNORECASE)
        normalized_text = re.sub(r"^www\.", "", normalized_text, flags=re.IGNORECASE)
        if normalized_text.lower().startswith("github.com/"):
            normalized_text = normalized_text[len("github.com/"):]
        parts = [part for part in normalized_text.split("/") if part]

    if len(parts) < 2:
        raise ValueError("更新源格式不正确，请使用 OWNER/REPO 或 https://github.com/OWNER/REPO")

    owner = parts[0].strip()
    repo = parts[1].strip()
    if repo.endswith(".git"):
        repo = repo[:-4]

    if not owner or not repo:
        raise ValueError("更新源缺少 owner 或 repo")

    pattern = re.compile(r"^[A-Za-z0-9_.-]+$")
    if not pattern.match(owner) or not pattern.match(repo):
        raise ValueError("更新源仅支持字母、数字、点、下划线、短横线")

    return {
        "github_owner": owner,
        "github_repo": repo,
        "normalized_repo_url": f"https://github.com/{owner}/{repo}",
    }


def _get_update_source_config() -> Dict[str, Any]:
    raw_repo_url = str(db_manager.get_system_setting(UPDATE_SOURCE_REPO_URL_KEY) or "").strip()
    raw_token = str(db_manager.get_system_setting(UPDATE_SOURCE_TOKEN_KEY) or "").strip()

    parse_warning = ""
    try:
        parsed = _parse_update_repo_url(raw_repo_url)
    except ValueError as exc:
        parsed = _build_default_update_source()
        parse_warning = f"更新源配置无效，已回退默认仓库: {exc}"

    return {
        "raw_repo_url": raw_repo_url,
        "github_token": raw_token,
        "sample_repo_url": UPDATE_SOURCE_SAMPLE_URL,
        "parse_warning": parse_warning,
        **parsed,
    }


def _get_configured_updater() -> Tuple[Any, Dict[str, Any]]:
    source = _get_update_source_config()
    updater = get_updater()

    should_update_source = (
        updater.github_owner != source["github_owner"]
        or updater.github_repo != source["github_repo"]
        or (updater.github_token or "").strip() != source["github_token"]
    )
    if should_update_source:
        updater.github_owner = source["github_owner"]
        updater.github_repo = source["github_repo"]
        updater.github_token = source["github_token"]
        updater.update_server = f"{source['github_owner']}/{source['github_repo']}"
        logger.info(
            f"自动更新源已切换为: {source['github_owner']}/{source['github_repo']}"
        )

    return updater, source


class UpdateSourceConfigIn(PydanticBaseModel):
    repo_url: Optional[str] = ""
    github_token: Optional[str] = ""


class UpdateCheckResponse(PydanticBaseModel):
    """更新检查响应"""
    has_update: bool
    current_version: str
    new_version: str = ""
    description: str = ""
    changelog: list = []
    files_count: int = 0
    total_size: int = 0
    release_date: str = ""


class UpdateProgressResponse(PydanticBaseModel):
    """更新进度响应"""
    status: str
    current_file: str = ""
    current_index: int = 0
    total_files: int = 0
    downloaded_bytes: int = 0
    total_bytes: int = 0
    message: str = ""
    error: str = ""


class UpdateResultResponse(PydanticBaseModel):
    """更新结果响应"""
    success: bool
    message: str
    updated_files: list = []
    deleted_files: list = []
    needs_restart: bool = False
    new_version: str = ""


@app.get('/api/update/source-config')
def get_update_source_config(current_user: Dict[str, Any] = Depends(require_admin)):
    """获取自动更新源配置（仅管理员）"""
    source = _get_update_source_config()
    return {
        "success": True,
        "data": {
            "repo_url": source["raw_repo_url"] or source["normalized_repo_url"],
            "normalized_repo_url": source["normalized_repo_url"],
            "github_owner": source["github_owner"],
            "github_repo": source["github_repo"],
            "has_token": bool(source["github_token"]),
            "sample_repo_url": source["sample_repo_url"],
            "parse_warning": source["parse_warning"],
        }
    }


@app.put('/api/update/source-config')
def update_update_source_config(
    payload: UpdateSourceConfigIn,
    current_user: Dict[str, Any] = Depends(require_admin)
):
    """更新自动更新源配置（仅管理员）"""
    try:
        repo_url = str(payload.repo_url or "").strip()
        fields_set = getattr(payload, "__fields_set__", set())
        if "github_token" in fields_set:
            github_token = str(payload.github_token or "").strip()
        else:
            github_token = str(db_manager.get_system_setting(UPDATE_SOURCE_TOKEN_KEY) or "").strip()

        # 非空时严格校验输入格式
        _parse_update_repo_url(repo_url)

        db_manager.set_system_setting(
            UPDATE_SOURCE_REPO_URL_KEY,
            repo_url,
            "自动更新仓库地址（支持 OWNER/REPO 或 GitHub URL）"
        )
        db_manager.set_system_setting(
            UPDATE_SOURCE_TOKEN_KEY,
            github_token,
            "自动更新 GitHub Token（可选）"
        )

        _, source = _get_configured_updater()
        log_with_user(
            "info",
            f"更新源配置已修改为 {source['github_owner']}/{source['github_repo']}",
            current_user
        )

        return {
            "success": True,
            "message": "更新源配置已保存",
            "data": {
                "repo_url": source["raw_repo_url"] or source["normalized_repo_url"],
                "normalized_repo_url": source["normalized_repo_url"],
                "github_owner": source["github_owner"],
                "github_repo": source["github_repo"],
                "has_token": bool(source["github_token"]),
                "sample_repo_url": source["sample_repo_url"],
                "parse_warning": source["parse_warning"],
            }
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"更新更新源配置失败: {exc}")
        raise HTTPException(status_code=500, detail=f"更新源保存失败: {exc}")


@app.get('/api/update/check')
async def check_for_updates(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    检查是否有可用更新
    
    返回更新信息，包括新版本号、更新内容等
    """
    try:
        updater, source = _get_configured_updater()
        manifest = await updater.check_for_updates()
        
        if manifest is None:
            return {
                "success": True,
                "data": {
                    "has_update": False,
                    "current_version": updater.current_version,
                    "message": "未检测到可用更新（如长期为空，请在系统设置中检查更新源地址）",
                    "update_source": {
                        "repo_url": source["normalized_repo_url"],
                        "repo": f"{source['github_owner']}/{source['github_repo']}",
                        "sample_repo_url": source["sample_repo_url"],
                        "parse_warning": source["parse_warning"],
                    }
                }
            }
        
        # 获取需要更新的文件
        files_to_update = await updater.get_files_to_update(manifest)
        files_to_delete = await updater.get_files_to_delete(manifest)
        total_size = sum(f.size for f in files_to_update)

        if not files_to_update and not files_to_delete:
            return {
                "success": True,
                "data": {
                    "has_update": False,
                    "current_version": updater.current_version,
                    "message": "已是最新版本",
                    "update_source": {
                        "repo_url": source["normalized_repo_url"],
                        "repo": f"{source['github_owner']}/{source['github_repo']}",
                        "sample_repo_url": source["sample_repo_url"],
                        "parse_warning": source["parse_warning"],
                    }
                }
            }
        
        return {
            "success": True,
            "data": {
                "has_update": True,
                "current_version": updater.current_version,
                "new_version": manifest.version,
                "description": manifest.description,
                "changelog": manifest.changelog or [],
                "files_count": len(files_to_update),
                "deleted_files_count": len(files_to_delete),
                "total_size": total_size,
                "release_date": manifest.release_date,
                "update_source": {
                    "repo_url": source["normalized_repo_url"],
                    "repo": f"{source['github_owner']}/{source['github_repo']}",
                    "sample_repo_url": source["sample_repo_url"],
                    "parse_warning": source["parse_warning"],
                },
                "files": [
                    {
                        "path": f.path,
                        "size": f.size,
                        "requires_restart": f.requires_restart,
                        "description": f.description
                    }
                    for f in files_to_update
                ],
                "deleted_files": [
                    {
                        "path": f.path,
                        "requires_restart": f.requires_restart,
                        "description": f.description
                    }
                    for f in files_to_delete
                ]
            }
        }
        
    except Exception as e:
        logger.error(f"检查更新失败: {e}")
        return {
            "success": False,
            "message": f"检查更新失败: {str(e)}"
        }


@app.post('/api/update/apply')
async def apply_updates(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    应用更新
    
    下载并安装所有可用更新
    """
    try:
        # 只允许管理员执行更新，兼容历史 admin 用户名判断
        if not current_user.get('is_admin') and current_user.get('username') != 'admin':
            raise HTTPException(status_code=403, detail="只有管理员可以执行更新")
        
        updater, _ = _get_configured_updater()
        
        log_with_user('info', "开始执行自动更新", current_user)
        
        result = await updater.perform_update()
        
        if result["success"]:
            log_with_user('info', f"更新完成: {result['message']}", current_user)
        else:
            log_with_user('error', f"更新失败: {result['message']}", current_user)
        
        return {
            "success": result["success"],
            "data": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"应用更新失败: {e}")
        return {
            "success": False,
            "message": f"应用更新失败: {str(e)}"
        }


@app.get('/api/update/progress')
async def get_update_progress(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    获取更新进度
    
    返回当前更新状态和进度信息
    """
    try:
        updater, _ = _get_configured_updater()
        progress = updater.progress
        
        return {
            "success": True,
            "data": {
                "status": progress.status.value,
                "current_file": progress.current_file,
                "current_index": progress.current_index,
                "total_files": progress.total_files,
                "downloaded_bytes": progress.downloaded_bytes,
                "total_bytes": progress.total_bytes,
                "message": progress.message,
                "error": progress.error
            }
        }
        
    except Exception as e:
        logger.error(f"获取更新进度失败: {e}")
        return {
            "success": False,
            "message": f"获取更新进度失败: {str(e)}"
        }


@app.get('/api/update/local-hashes')
async def get_local_file_hashes(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    获取本地文件哈希值
    
    用于服务端比对哪些文件需要更新
    """
    try:
        # 只允许管理员查看（检查username是否为admin）
        if current_user.get('username') != 'admin':
            raise HTTPException(status_code=403, detail="只有管理员可以查看文件哈希")
        
        updater, _ = _get_configured_updater()
        hashes = updater.get_local_file_hashes()
        
        return {
            "success": True,
            "data": {
                "version": updater.current_version,
                "files": hashes,
                "count": len(hashes)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取文件哈希失败: {e}")
        return {
            "success": False,
            "message": f"获取文件哈希失败: {str(e)}"
        }


@app.post('/api/update/cleanup-backups')
async def cleanup_old_backups(days: int = 7, current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    清理旧的备份文件
    
    Args:
        days: 保留天数，默认7天
    """
    try:
        # 只允许管理员执行（检查username是否为admin）
        if current_user.get('username') != 'admin':
            raise HTTPException(status_code=403, detail="只有管理员可以清理备份")
        
        updater, _ = _get_configured_updater()
        updater.cleanup_old_backups(keep_days=days)
        
        log_with_user('info', f"清理了 {days} 天前的备份文件", current_user)
        
        return {
            "success": True,
            "message": f"已清理 {days} 天前的备份文件"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"清理备份失败: {e}")
        return {
            "success": False,
            "message": f"清理备份失败: {str(e)}"
        }


@app.get('/api/update/file-changes')
async def get_file_changes(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    比较当前文件与上次更新后的哈希清单
    
    用于检测哪些文件在更新后被本地修改过
    """
    try:
        # 只允许管理员查看
        if current_user.get('username') != 'admin':
            raise HTTPException(status_code=403, detail="只有管理员可以查看文件变化")
        
        updater, _ = _get_configured_updater()
        result = updater.compare_file_hashes()
        
        return {
            "success": True,
            "data": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"比较文件变化失败: {e}")
        return {
            "success": False,
            "message": f"比较文件变化失败: {str(e)}"
        }


@app.post('/api/update/save-hashes')
async def save_current_hashes(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    手动保存当前文件的哈希清单
    
    用于记录当前状态，以便以后比较
    """
    try:
        # 只允许管理员执行
        if current_user.get('username') != 'admin':
            raise HTTPException(status_code=403, detail="只有管理员可以保存哈希清单")
        
        updater, _ = _get_configured_updater()
        updater.save_file_hashes(updater.current_version)
        
        log_with_user('info', "手动保存文件哈希清单", current_user)
        
        return {
            "success": True,
            "message": "文件哈希清单已保存"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"保存哈希清单失败: {e}")
        return {
            "success": False,
            "message": f"保存哈希清单失败: {str(e)}"
        }


@app.get('/api/update/saved-hashes')
async def get_saved_hashes(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    获取上次保存的文件哈希清单
    """
    try:
        # 只允许管理员查看
        if current_user.get('username') != 'admin':
            raise HTTPException(status_code=403, detail="只有管理员可以查看哈希清单")
        
        updater, _ = _get_configured_updater()
        saved_hashes = updater.load_file_hashes()
        
        if saved_hashes is None:
            return {
                "success": True,
                "data": None,
                "message": "没有保存的哈希清单"
            }
        
        return {
            "success": True,
            "data": {
                "version": saved_hashes.get("version"),
                "updated_at": saved_hashes.get("updated_at"),
                "total_files": saved_hashes.get("total_files"),
                "last_updated_files": saved_hashes.get("last_updated_files", []),
                "last_updated_count": saved_hashes.get("last_updated_count", 0)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取哈希清单失败: {e}")
        return {
            "success": False,
            "message": f"获取哈希清单失败: {str(e)}"
        }


@app.post('/api/update/restart')
async def restart_application(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    重启应用（用于更新后重启）
    
    注意：此操作会重启整个应用
    """
    try:
        # 只允许管理员执行
        if not current_user.get('is_admin'):
            raise HTTPException(status_code=403, detail="只有管理员可以重启应用")
        
        log_with_user('info', "用户请求重启应用", current_user)
        
        import subprocess
        import sys
        
        # 返回响应后异步重启
        async def delayed_restart():
            await asyncio.sleep(2)  # 等待2秒让响应返回
            logger.info("正在重启应用...")
            
            # 获取当前Python解释器和脚本路径
            python = sys.executable
            script = sys.argv[0]
            
            # 在Windows上使用start命令启动新进程
            if sys.platform == 'win32':
                subprocess.Popen(
                    [python, script],
                    creationflags=subprocess.CREATE_NEW_CONSOLE
                )
            else:
                # Linux/Mac
                subprocess.Popen([python, script])
            
            # 退出当前进程
            os._exit(0)
        
        # 创建后台任务
        asyncio.create_task(delayed_restart())
        
        return {
            "success": True,
            "message": "应用将在2秒后重启"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"重启应用失败: {e}")
        return {
            "success": False,
            "message": f"重启应用失败: {str(e)}"
        }


# ==================== 一键擦亮API ====================

@app.post("/accounts/{cid}/polish-items")
async def polish_account_items(cid: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """擦亮指定账号的所有在售商品"""
    try:
        cookie_info = db_manager.get_cookie_by_id(cid)
        if not cookie_info:
            return {"success": False, "message": "未找到指定的账号信息"}

        cookies_str = cookie_info.get('cookies_str', '')
        if not cookies_str:
            return {"success": False, "message": "账号cookie信息为空"}

        from XianyuAutoAsync import XianyuLive
        xianyu_instance = XianyuLive(cookies_str, cid)

        logger.info(f"开始擦亮账号 {cid} 的所有商品")
        result = await xianyu_instance.polish_all_items()

        await xianyu_instance.close_session()

        return result

    except Exception as e:
        logger.error(f"擦亮账号商品异常: {str(e)}")
        return {"success": False, "message": f"擦亮异常: {str(e)}"}


# ==================== 定时任务管理API ====================

def _parse_enabled_flag(value):
    """将不同类型的 enabled 入参统一转换为 0/1"""
    if isinstance(value, bool):
        return 1 if value else 0
    if isinstance(value, (int, float)):
        return 1 if int(value) else 0
    if isinstance(value, str):
        return 1 if value.strip().lower() in {'1', 'true', 'yes', 'on'} else 0
    return 1 if value else 0


def _parse_run_hour(value, default=8):
    run_hour = default if value is None else int(value)
    if run_hour < 0 or run_hour > 23:
        raise ValueError("运行时间必须在 0-23 之间")
    return run_hour


def _parse_random_delay(value, default=10):
    random_delay_max = default if value is None else int(value)
    if random_delay_max < 0:
        raise ValueError("随机分钟不能小于 0")
    return random_delay_max

@app.post("/scheduled-tasks")
async def create_scheduled_task(request: dict, current_user: Dict[str, Any] = Depends(get_current_user)):
    """创建定时任务"""
    try:
        account_id = request.get('account_id', '').strip()
        run_hour = _parse_run_hour(request.get('run_hour', request.get('delay_minutes', 8)))
        random_delay_max = _parse_random_delay(request.get('random_delay_max', 10), 10)
        enabled = _parse_enabled_flag(request.get('enabled', True))

        if not account_id:
            return {"success": False, "message": "账号ID不能为空"}

        name = f"每日擦亮-{account_id}"
        next_run_at = db_manager.calculate_next_daily_run(run_hour, random_delay_max, include_today=True)

        existing_task = db_manager.get_scheduled_task_by_account(
            account_id,
            user_id=current_user['user_id'],
            task_type='item_polish'
        )

        if existing_task:
            updated = db_manager.update_scheduled_task(
                existing_task['id'],
                name=name,
                interval_hours=24,
                delay_minutes=run_hour,
                random_delay_max=random_delay_max,
                enabled=enabled,
                next_run_at=next_run_at
            )
            if updated:
                task = db_manager.get_scheduled_task(existing_task['id'])
                return {
                    "success": True,
                    "message": "定时擦亮任务更新成功",
                    "task_id": existing_task['id'],
                    "task": task
                }
            return {"success": False, "message": "更新定时任务失败"}

        task_id = db_manager.create_scheduled_task(
            name=name, task_type='item_polish', account_id=account_id,
            user_id=current_user['user_id'],
            interval_hours=24, delay_minutes=run_hour,
            random_delay_max=random_delay_max,
            next_run_at=next_run_at,
            enabled=enabled
        )

        if task_id:
            task = db_manager.get_scheduled_task(task_id)
            return {"success": True, "message": "定时擦亮任务创建成功", "task_id": task_id, "task": task}
        else:
            return {"success": False, "message": "创建定时任务失败"}
    except Exception as e:
        logger.error(f"创建定时任务异常: {str(e)}")
        return {"success": False, "message": f"创建定时任务异常: {str(e)}"}


@app.get("/scheduled-tasks")
async def list_scheduled_tasks(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取定时任务列表"""
    try:
        tasks = db_manager.get_scheduled_tasks(user_id=current_user['user_id'])
        return {"success": True, "tasks": tasks}
    except Exception as e:
        logger.error(f"获取定时任务列表异常: {str(e)}")
        return {"success": False, "message": f"获取定时任务列表异常: {str(e)}"}


@app.put("/scheduled-tasks/{task_id}")
async def update_scheduled_task(task_id: int, request: dict, current_user: Dict[str, Any] = Depends(get_current_user)):
    """更新定时任务"""
    try:
        task = db_manager.get_scheduled_task(task_id)
        if not task:
            return {"success": False, "message": "任务不存在"}
        if task['user_id'] != current_user['user_id']:
            return {"success": False, "message": "无权修改此任务"}

        kwargs = {}

        if 'name' in request:
            name = str(request.get('name') or '').strip()
            if name:
                kwargs['name'] = name

        if 'interval_hours' in request:
            kwargs['interval_hours'] = int(request.get('interval_hours', task.get('interval_hours', 24)))

        if 'run_hour' in request or 'delay_minutes' in request:
            kwargs['delay_minutes'] = _parse_run_hour(request.get('run_hour', request.get('delay_minutes')))

        if 'random_delay_max' in request:
            kwargs['random_delay_max'] = _parse_random_delay(
                request.get('random_delay_max'),
                task.get('random_delay_max', 10)
            )

        if 'enabled' in request:
            kwargs['enabled'] = _parse_enabled_flag(request.get('enabled'))

        effective_enabled = kwargs.get('enabled', 1 if task['enabled'] else 0)
        effective_run_hour = kwargs.get('delay_minutes', task.get('delay_minutes', 8))
        effective_random_delay = kwargs.get('random_delay_max', task.get('random_delay_max', 10))

        if task['task_type'] == 'item_polish' and effective_enabled:
            should_reschedule = (
                'delay_minutes' in kwargs or
                'random_delay_max' in kwargs or
                ('enabled' in kwargs and not task['enabled'])
            )
            if should_reschedule:
                kwargs['next_run_at'] = db_manager.calculate_next_daily_run(
                    effective_run_hour,
                    effective_random_delay,
                    include_today=True
                )

        if not kwargs:
            return {"success": False, "message": "没有可更新的字段"}

        if db_manager.update_scheduled_task(task_id, **kwargs):
            updated_task = db_manager.get_scheduled_task(task_id)
            return {"success": True, "message": "定时任务更新成功", "task": updated_task}
        else:
            return {"success": False, "message": "更新失败"}
    except Exception as e:
        logger.error(f"更新定时任务异常: {str(e)}")
        return {"success": False, "message": f"更新定时任务异常: {str(e)}"}


@app.delete("/scheduled-tasks/{task_id}")
async def delete_scheduled_task(task_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    """删除定时任务"""
    try:
        task = db_manager.get_scheduled_task(task_id)
        if not task:
            return {"success": False, "message": "任务不存在"}
        if task['user_id'] != current_user['user_id']:
            return {"success": False, "message": "无权删除此任务"}

        if db_manager.delete_scheduled_task(task_id):
            return {"success": True, "message": "定时任务已删除"}
        else:
            return {"success": False, "message": "删除失败"}
    except Exception as e:
        logger.error(f"删除定时任务异常: {str(e)}")
        return {"success": False, "message": f"删除定时任务异常: {str(e)}"}


@app.put("/scheduled-tasks/{task_id}/toggle")
async def toggle_scheduled_task(task_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    """启用/禁用定时任务"""
    try:
        task = db_manager.get_scheduled_task(task_id)
        if not task:
            return {"success": False, "message": "任务不存在"}
        if task['user_id'] != current_user['user_id']:
            return {"success": False, "message": "无权操作此任务"}

        new_enabled = 0 if task['enabled'] else 1
        update_kwargs = {'enabled': new_enabled}
        if new_enabled:
            update_kwargs['next_run_at'] = db_manager.calculate_next_daily_run(
                task.get('delay_minutes', 8),
                task.get('random_delay_max', 10),
                include_today=True
            )

        if db_manager.update_scheduled_task(task_id, **update_kwargs):
            status = "启用" if new_enabled else "禁用"
            updated_task = db_manager.get_scheduled_task(task_id)
            return {
                "success": True,
                "message": f"定时任务已{status}",
                "enabled": bool(new_enabled),
                "task": updated_task
            }
        else:
            return {"success": False, "message": "操作失败"}
    except Exception as e:
        logger.error(f"切换定时任务状态异常: {str(e)}")
        return {"success": False, "message": f"操作异常: {str(e)}"}


# ==================== 定时任务调度器 ====================

async def scheduled_task_checker():
    """每60秒检查并执行到期的定时任务"""
    while True:
        try:
            due_tasks = db_manager.get_due_tasks()
            for task in due_tasks:
                try:
                    account_id = task['account_id']
                    task_id = task['id']
                    task_type = task['task_type']

                    logger.info(f"执行定时任务: {task['name']} (ID: {task_id}, 账号: {account_id})")

                    if task_type == 'item_polish':
                        cookie_info = db_manager.get_cookie_by_id(account_id)
                        if not cookie_info:
                            logger.warning(f"定时任务 {task_id} 账号 {account_id} 不存在，跳过")
                            result = {"success": False, "message": "账号不存在"}
                        else:
                            cookies_str = cookie_info.get('cookies_str', '')
                            if not cookies_str:
                                result = {"success": False, "message": "账号cookie为空"}
                            else:
                                from XianyuAutoAsync import XianyuLive
                                xianyu_instance = XianyuLive(cookies_str, account_id)
                                result = await xianyu_instance.polish_all_items()
                                await xianyu_instance.close_session()
                    else:
                        result = {"success": False, "message": f"未知任务类型: {task_type}"}

                    run_hour = task.get('delay_minutes', 8)  # delay_minutes 复用为每日运行小时
                    random_max = task.get('random_delay_max', 10)
                    next_run_str = db_manager.calculate_next_daily_run(
                        run_hour,
                        random_max,
                        include_today=False
                    )

                    db_manager.update_task_run_result(task_id, result, next_run_str)
                    logger.info(f"定时任务 {task_id} 执行完毕，下次运行: {next_run_str}")

                except Exception as e:
                    logger.error(f"执行定时任务 {task.get('id')} 异常: {str(e)}")
        except Exception as e:
            logger.error(f"定时任务检查异常: {str(e)}")
        await asyncio.sleep(60)


# 移除自动启动，由Start.py或手动启动
# if __name__ == "__main__":
#     uvicorn.run(app, host="0.0.0.0", port=8080)
