# Implementation Plan: Xianyu Management Platform

## Context

Building a comprehensive web-based platform for managing Xianyu (闲鱼/Goofish - Alibaba's secondhand marketplace) operations. The platform will support product crawling, one-click publishing, intelligent auto-reply, automated shipping, order management, multi-account support, AI bargaining, analytics, and multi-user permissions.

**Why this is needed:**
- Automate repetitive tasks for Xianyu sellers (replying to messages, shipping orders, publishing products)
- Enable efficient multi-account management for power sellers
- Provide intelligent AI-powered customer service and price negotiation
- Offer data insights and trend analysis for business optimization

**Tech Stack Decision:**
- Backend: Python 3.11+ with FastAPI (async support)
- Frontend: React 18 + TypeScript + Vite + Tailwind CSS
- Database: SQLite with encrypted sensitive fields
- Automation: Playwright (browser automation) + direct API calls (hybrid approach)
- State Management: Zustand
- Real-time: WebSocket + Server-Sent Events (SSE)

**Reference Projects Analyzed:**
- xianyu-super-butler: Modern UI, FastAPI backend, Playwright automation, multi-account support
- Architecture patterns: Async task queues, per-account locks, WebSocket real-time updates, encrypted credentials

## Architecture Overview

### High-Level Structure

```
xianyu-platform/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app factory
│   │   ├── config.py            # Configuration management
│   │   ├── database/
│   │   │   ├── db.py            # Database connection & encryption
│   │   │   └── models.py        # SQLAlchemy models
│   │   ├── api/
│   │   │   ├── auth.py          # User authentication
│   │   │   ├── accounts.py      # Xianyu account management
│   │   │   ├── products.py      # Product crawling & publishing
│   │   │   ├── orders.py        # Order management
│   │   │   ├── replies.py       # Auto-reply configuration
│   │   │   ├── shipping.py      # Auto-shipping rules
│   │   │   └── analytics.py     # Data statistics
│   │   ├── services/
│   │   │   ├── xianyu_client.py      # Hybrid API/Playwright client
│   │   │   ├── product_crawler.py    # Product info extraction
│   │   │   ├── product_publisher.py  # One-click publishing
│   │   │   ├── reply_engine.py       # Auto-reply logic
│   │   │   ├── ai_bargain.py         # AI price negotiation
│   │   │   ├── shipping_engine.py    # Auto-shipping logic
│   │   │   ├── order_manager.py      # Order operations
│   │   │   ├── task_queue.py         # Async task management
│   │   │   └── websocket_handler.py  # Real-time Xianyu events
│   │   └── utils/
│   │       ├── crypto.py        # Encryption utilities
│   │       ├── slider.py        # Slider verification bypass
│   │       └── excel.py         # Excel import/export
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── Accounts.tsx
│   │   │   ├── Products.tsx
│   │   │   ├── Orders.tsx
│   │   │   ├── AutoReply.tsx
│   │   │   ├── AutoShipping.tsx
│   │   │   ├── Analytics.tsx
│   │   │   └── Settings.tsx
│   │   ├── components/
│   │   ├── stores/
│   │   ├── api/
│   │   └── App.tsx
│   ├── package.json
│   └── vite.config.ts
├── docker-compose.yml
└── README.md
```

### Core Components

**1. Multi-User Authentication System**
- JWT-based authentication with refresh tokens
- Role-based access control (admin, user)
- Per-user data isolation in database
- CAPTCHA on login, brute-force protection

**2. Multi-Account Management**
- Support QR code login, password login, and manual cookie input
- Per-account enable/disable toggle
- Account health monitoring (cookie expiration, login status)
- Concurrent operation locks per account (prevent conflicts)

**3. Xianyu Client (Hybrid Approach)**
- Direct HTTP API calls for fast operations (search, list orders)
- Playwright fallback for protected operations (login, slider verification, publishing)
- Automatic cookie refresh and token management
- WebSocket connection for real-time message/order events

**4. Product System**
- Crawl product details by URL or seller ID
- Extract images, title, description, price, specifications
- One-click publish with customizable templates
- Batch publishing with task queue
- Publish history tracking

**5. Intelligent Auto-Reply**
- Keyword-based matching with priority levels
- Default replies for common scenarios
- Product-specific reply templates
- AI-powered fallback using LLM (configurable model)
- Context-aware responses (order status, buyer questions)

**6. AI Bargaining Engine**
- Configurable discount rules per account
- Price negotiation strategies (firm, flexible, aggressive)
- Automatic counter-offers based on profit margins
- Learning from successful negotiations

**7. Auto-Shipping System**
- Rule-based automatic shipment confirmation
- Support for multiple specifications
- Delayed shipping schedules
- Voucher/coupon management
- Logistics provider integration

**8. Order Management**
- Real-time order list with filtering and search
- Batch refresh using concurrent Playwright instances
- Order detail panels with recipient info
- Status tracking and manual updates
- Export to Excel

**9. Data Analytics**
- Sales trends and revenue charts
- Product performance metrics
- Customer interaction analysis
- Account comparison dashboard
- Excel export for custom analysis

**10. Task Queue System**
- Async task processing with status tracking
- Per-account locks to prevent concurrent operations
- Global concurrency limits
- Task history and retry logic

## Database Schema

### Core Tables

**users**
- id, username, password_hash, role, created_at, last_login
- Multi-user support with role-based permissions

**xianyu_accounts**
- id, user_id, nickname, cookie (encrypted), login_method, enabled, ai_config, created_at
- Stores Xianyu account credentials per user

**keywords**
- id, account_id, keyword, reply_text, priority, match_type, enabled
- Auto-reply keyword mappings

**products**
- id, account_id, xianyu_product_id, title, price, images, description, status, published_at
- Product catalog and publish history

**orders**
- id, account_id, order_id, buyer_name, product_title, amount, status, recipient_info, created_at
- Order records with full details

**auto_reply_logs**
- id, account_id, order_id, message, reply, method (keyword/ai), timestamp
- Audit trail for auto-replies

**shipping_rules**
- id, account_id, rule_name, conditions, delay_hours, enabled
- Configurable auto-shipping rules

**tasks**
- id, user_id, account_id, task_type, status, result, created_at, completed_at
- Async task tracking

**analytics_cache**
- id, account_id, metric_type, data (JSON), date, created_at
- Pre-computed analytics for performance

## Implementation Phases

### Phase 1: Foundation (Core Infrastructure)

**1.1 Project Setup**

创建项目目录结构：
```bash
mkdir -p backend/app/{api,services,database,utils}
mkdir -p frontend/src/{pages,components,stores,api}
```

**Backend 初始化 (`backend/app/main.py`)**
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时初始化数据库、WebSocket连接等
    yield
    # 关闭时清理资源

def create_app() -> FastAPI:
    app = FastAPI(title="Xianyu Platform", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=["*"])
    # 注册路由
    return app
```

**参考文件：**
- `xianyu-super-butler/Start.py` - 应用启动逻辑
- `xianyu-super-butler/reply_server.py` - FastAPI 路由注册

**Frontend 初始化 (`frontend/vite.config.ts`)**
```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': 'http://localhost:8080' } }
})
```

**参考文件：**
- `xianyu-super-butler/xy/vite.config.ts`
- `xianyu-super-butler/xy/package.json`

**数据库配置 (`backend/app/database/db.py`)**
```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from cryptography.fernet import Fernet
import threading

class Database:
    def __init__(self, db_path: str, encryption_key: str):
        self.engine = create_engine(f"sqlite:///{db_path}")
        self.SessionLocal = sessionmaker(bind=self.engine)
        self.cipher = Fernet(encryption_key)
        self.lock = threading.RLock()

    def encrypt(self, data: str) -> str:
        return self.cipher.encrypt(data.encode()).decode()

    def decrypt(self, data: str) -> str:
        return self.cipher.decrypt(data.encode()).decode()
```

**参考文件：**
- `xianyu-super-butler/db_manager.py` - 数据库管理、加密实现
- `xianyu-super-butler/config.py` - 配置加载

**Docker 配置 (`docker-compose.yml`)**
```yaml
services:
  backend:
    build: ./backend
    ports: ["8080:8080"]
    volumes: ["./data:/app/data"]
  frontend:
    build: ./frontend
    ports: ["3000:3000"]
  nginx:
    image: nginx:alpine
    ports: ["80:80"]
```

**参考文件：**
- `xianyu-super-butler/docker-compose.yml`
- `xianyu-super-butler/Dockerfile`

---

**1.2 Authentication System**

**用户模型 (`backend/app/database/models.py`)**
```python
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, default="user")  # admin, user
    created_at = Column(DateTime)
```

**认证端点 (`backend/app/api/auth.py`)**
```python
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer
import jwt
import bcrypt

router = APIRouter(prefix="/api/auth")
security = HTTPBearer()

@router.post("/register")
async def register(username: str, password: str):
    # 检查用户名是否存在
    # 哈希密码：bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    # 保存到数据库
    pass

@router.post("/login")
async def login(username: str, password: str):
    # 验证用户名密码
    # 生成 JWT token
    access_token = jwt.encode({"sub": user_id}, SECRET_KEY, algorithm="HS256")
    return {"access_token": access_token, "token_type": "bearer"}
```

**参考文件：**
- `xianyu-super-butler/reply_server.py` - 搜索 `/api/login`, `/api/register`
- `xianyu-super-butler/db_manager.py` - 用户验证逻辑

**暴力破解保护 (中间件)**
```python
from collections import defaultdict
from datetime import datetime, timedelta

login_attempts = defaultdict(list)

def check_brute_force(ip: str) -> bool:
    now = datetime.now()
    attempts = [t for t in login_attempts[ip] if now - t < timedelta(minutes=15)]
    login_attempts[ip] = attempts
    return len(attempts) < 5
```

**参考文件：**
- `xianyu-super-butler/reply_server.py` - 搜索 `brute_force_tracker`

---

**1.3 Basic Frontend Shell**

**路由配置 (`frontend/src/App.tsx`)**
```typescript
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { useAuthStore } from './stores/authStore'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Login from './pages/Login'

function ProtectedRoute({ children }) {
  const isAuthenticated = useAuthStore(state => state.isAuthenticated)
  return isAuthenticated ? children : <Navigate to="/login" />
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/" element={<ProtectedRoute><Layout /></ProtectedRoute>}>
          <Route index element={<Dashboard />} />
          {/* 其他路由 */}
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
```

**认证状态管理 (`frontend/src/stores/authStore.ts`)**
```typescript
import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface AuthState {
  token: string | null
  user: User | null
  isAuthenticated: boolean
  login: (token: string, user: User) => void
  logout: () => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      user: null,
      isAuthenticated: false,
      login: (token, user) => set({ token, user, isAuthenticated: true }),
      logout: () => set({ token: null, user: null, isAuthenticated: false })
    }),
    { name: 'auth-storage' }
  )
)
```

**参考文件：**
- `xianyu-super-butler/xy/src/App.tsx` - 路由配置
- `xianyu-super-butler/xy/src/stores/` - Zustand store 示例

**布局组件 (`frontend/src/components/Layout.tsx`)**
```typescript
import { Outlet, Link } from 'react-router-dom'

export default function Layout() {
  return (
    <div className="flex h-screen">
      <aside className="w-64 bg-gray-800 text-white">
        <nav className="p-4">
          <Link to="/" className="block py-2">Dashboard</Link>
          <Link to="/accounts" className="block py-2">Accounts</Link>
          <Link to="/products" className="block py-2">Products</Link>
          <Link to="/orders" className="block py-2">Orders</Link>
        </nav>
      </aside>
      <main className="flex-1 overflow-auto">
        <Outlet />
      </main>
    </div>
  )
}
```

**参考文件：**
- `xianyu-super-butler/xy/src/components/Layout.tsx`
- `xianyu-super-butler/xy/src/components/Sidebar.tsx`

---

### Phase 2: Account Management

**2.1 Xianyu Account CRUD**

**账号模型 (`backend/app/database/models.py`)**
```python
class XianyuAccount(Base):
    __tablename__ = "xianyu_accounts"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    nickname = Column(String)
    cookie = Column(String)  # 加密存储
    login_method = Column(String)  # qr, password, manual
    enabled = Column(Boolean, default=True)
    ai_config = Column(JSON)  # AI 配置
    created_at = Column(DateTime)
```

**账号管理 API (`backend/app/api/accounts.py`)**
```python
from fastapi import APIRouter, Depends
from app.database.db import Database

router = APIRouter(prefix="/api/accounts")

@router.get("/")
async def list_accounts(user_id: int = Depends(get_current_user)):
    # 查询当前用户的所有账号
    # 返回时解密 cookie（仅显示部分）
    pass

@router.post("/")
async def create_account(nickname: str, cookie: str, user_id: int = Depends(get_current_user)):
    # 加密 cookie 后保存
    encrypted_cookie = db.encrypt(cookie)
    # 验证 cookie 有效性
    pass

@router.put("/{account_id}")
async def update_account(account_id: int, enabled: bool):
    # 更新账号状态
    pass

@router.delete("/{account_id}")
async def delete_account(account_id: int):
    # 删除账号
    pass
```

**参考文件：**
- `xianyu-super-butler/reply_server.py` - 搜索 `/api/cookies`
- `xianyu-super-butler/cookie_manager.py` - 账号管理逻辑
- `xianyu-super-butler/db_manager.py` - 加密/解密实现

**前端账号页面 (`frontend/src/pages/Accounts.tsx`)**
```typescript
import { useState, useEffect } from 'react'
import { api } from '../api/client'

export default function Accounts() {
  const [accounts, setAccounts] = useState([])
  const [showModal, setShowModal] = useState(false)

  useEffect(() => {
    api.get('/api/accounts').then(res => setAccounts(res.data))
  }, [])

  return (
    <div className="p-6">
      <button onClick={() => setShowModal(true)}>Add Account</button>
      <table>
        {accounts.map(acc => (
          <tr key={acc.id}>
            <td>{acc.nickname}</td>
            <td>{acc.enabled ? 'Enabled' : 'Disabled'}</td>
            <td>
              <button onClick={() => toggleAccount(acc.id)}>Toggle</button>
            </td>
          </tr>
        ))}
      </table>
    </div>
  )
}
```

**参考文件：**
- `xianyu-super-butler/xy/src/pages/Accounts.tsx`
- `xianyu-super-butler/xy/src/components/AccountCard.tsx`

---

**2.2 Login Methods**

**二维码登录 (`backend/app/services/qr_login.py`)**
```python
from playwright.async_api import async_playwright
import asyncio

async def qr_login() -> dict:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        # 访问闲鱼登录页
        await page.goto("https://login.taobao.com/")

        # 等待二维码加载
        qr_element = await page.wait_for_selector("#J_QRCodeImg")
        qr_url = await qr_element.get_attribute("src")

        # 返回二维码 URL 给前端显示
        # 轮询检查是否扫码成功
        while True:
            cookies = await page.context.cookies()
            if any(c['name'] == 'cookie2' for c in cookies):
                # 登录成功，提取 cookie
                return {"cookie": format_cookies(cookies)}
            await asyncio.sleep(1)
```

**参考文件：**
- `xianyu-super-butler/utils/qr_login.py` - 完整的二维码登录实现
- `xianyu-super-butler/XianyuAutoAsync.py` - Playwright 使用示例

**QR 登录 API (`backend/app/api/accounts.py`)**
```python
@router.post("/qr-login/start")
async def start_qr_login():
    # 启动二维码登录流程
    # 返回二维码 URL 和 session_id
    pass

@router.get("/qr-login/status/{session_id}")
async def check_qr_status(session_id: str):
    # 检查扫码状态
    # 如果成功，返回 cookie
    pass
```

**参考文件：**
- `xianyu-super-butler/reply_server.py` - 搜索 `qr_login` 相关端点

---

**2.3 Account Health Monitoring**

**Cookie 验证 (`backend/app/services/xianyu_client.py`)**
```python
import httpx

class XianyuClient:
    def __init__(self, cookie: str):
        self.cookie = cookie
        self.headers = {
            "Cookie": cookie,
            "User-Agent": "Mozilla/5.0..."
        }

    async def validate_cookie(self) -> bool:
        """验证 cookie 是否有效"""
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                "https://h5.m.goofish.com/app/idleFish-F2e/fish-mini-shop/page/my-shop",
                headers=self.headers
            )
            return resp.status_code == 200 and "登录" not in resp.text

    async def get_user_info(self) -> dict:
        """获取用户信息"""
        # 调用闲鱼 API 获取昵称、头像等
        pass
```

**参考文件：**
- `xianyu-super-butler/utils/refresh_util.py` - Cookie 刷新逻辑
- `xianyu-super-butler/XianyuAutoAsync.py` - API 调用示例

**健康检查任务 (`backend/app/services/health_checker.py`)**
```python
import asyncio
from datetime import datetime, timedelta

async def check_account_health():
    """定期检查所有账号的健康状态"""
    while True:
        accounts = db.get_all_enabled_accounts()
        for account in accounts:
            client = XianyuClient(db.decrypt(account.cookie))
            is_valid = await client.validate_cookie()
            if not is_valid:
                # 标记账号为失效
                db.update_account_status(account.id, enabled=False)
        await asyncio.sleep(3600)  # 每小时检查一次
```

**参考文件：**
- `xianyu-super-butler/cookie_manager.py` - 账号健康管理

---

### Phase 3: Product System

**3.1 Product Crawler**

**产品爬虫服务 (`backend/app/services/product_crawler.py`)**
```python
from playwright.async_api import async_playwright
import httpx
import re

class ProductCrawler:
    def __init__(self, cookie: str):
        self.cookie = cookie

    async def crawl_product_by_url(self, url: str) -> dict:
        """通过 URL 爬取商品详情"""
        # 提取商品 ID
        item_id = re.search(r'item_id=(\d+)', url).group(1)

        # 方法1: 直接 API 调用（更快）
        try:
            return await self._fetch_via_api(item_id)
        except:
            # 方法2: Playwright 爬取（备用）
            return await self._fetch_via_playwright(url)

    async def _fetch_via_api(self, item_id: str) -> dict:
        """通过 API 获取商品信息"""
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"https://h5.m.goofish.com/mtop/idleFish-F2e/item/detail",
                params={"itemId": item_id},
                headers={"Cookie": self.cookie}
            )
            data = resp.json()
            return {
                "title": data["data"]["title"],
                "price": data["data"]["price"],
                "images": data["data"]["images"],
                "description": data["data"]["description"],
                "category": data["data"]["category"]
            }

    async def _fetch_via_playwright(self, url: str) -> dict:
        """通过 Playwright 爬取商品信息"""
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            context = await browser.new_context()
            await context.add_cookies(self._parse_cookies(self.cookie))
            page = await context.new_page()

            await page.goto(url)
            await page.wait_for_selector(".item-title")

            title = await page.locator(".item-title").inner_text()
            price = await page.locator(".item-price").inner_text()
            images = await page.locator(".item-image img").all()
            image_urls = [await img.get_attribute("src") for img in images]

            return {
                "title": title,
                "price": price,
                "images": image_urls,
                "description": await page.locator(".item-desc").inner_text()
            }

    async def get_seller_items(self, seller_id: str) -> list:
        """获取卖家的所有商品"""
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"https://h5.m.goofish.com/mtop/idleFish-F2e/seller/items",
                params={"sellerId": seller_id, "pageSize": 50},
                headers={"Cookie": self.cookie}
            )
            items = resp.json()["data"]["items"]
            return [{"id": item["id"], "title": item["title"], "price": item["price"]}
                    for item in items]
```

**参考文件：**
- `xianyu-super-butler/utils/item_search.py` - 商品搜索实现
- `xianyu-super-butler/order_detail_fetcher.py` - Playwright 数据提取示例

**图片下载 (`backend/app/utils/image_downloader.py`)**
```python
import httpx
import hashlib
from pathlib import Path

async def download_images(image_urls: list[str], save_dir: str) -> list[str]:
    """下载图片并返回本地路径"""
    local_paths = []
    async with httpx.AsyncClient() as client:
        for url in image_urls:
            # 生成唯一文件名
            filename = hashlib.md5(url.encode()).hexdigest() + ".jpg"
            filepath = Path(save_dir) / filename

            # 下载图片
            resp = await client.get(url)
            filepath.write_bytes(resp.content)
            local_paths.append(str(filepath))

    return local_paths
```

**参考文件：**
- `xianyu-super-butler/utils/image_utils.py` - 图片处理工具

---

**3.2 Product Publisher**

**发布服务 (`backend/app/services/product_publisher.py`)**
```python
from playwright.async_api import async_playwright

class ProductPublisher:
    def __init__(self, cookie: str):
        self.cookie = cookie

    async def publish_product(self, product_data: dict) -> str:
        """发布商品到闲鱼"""
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            context = await browser.new_context()
            await context.add_cookies(self._parse_cookies(self.cookie))
            page = await context.new_page()

            # 访问发布页面
            await page.goto("https://h5.m.goofish.com/app/idleFish-F2e/fish-publish")

            # 上传图片
            for image_path in product_data["images"]:
                await page.locator("input[type=file]").set_input_files(image_path)
                await page.wait_for_timeout(1000)

            # 填写标题
            await page.locator("#title").fill(product_data["title"])

            # 填写价格
            await page.locator("#price").fill(str(product_data["price"]))

            # 填写描述
            await page.locator("#description").fill(product_data["description"])

            # 选择分类
            await page.locator("#category").select_option(product_data["category"])

            # 处理滑块验证（如果出现）
            if await page.locator(".nc-container").is_visible():
                await self._solve_slider(page)

            # 点击发布
            await page.locator("#publish-btn").click()

            # 等待发布成功
            await page.wait_for_selector(".success-message")

            # 提取商品 ID
            item_id = await page.locator(".item-id").inner_text()
            return item_id

    async def _solve_slider(self, page):
        """解决滑块验证"""
        slider = page.locator(".nc-lang-cnt")
        box = await slider.bounding_box()

        # 模拟人类滑动
        await page.mouse.move(box["x"], box["y"])
        await page.mouse.down()

        # 随机速度滑动
        for i in range(0, int(box["width"]), 5):
            await page.mouse.move(box["x"] + i, box["y"])
            await page.wait_for_timeout(10)

        await page.mouse.up()
```

**参考文件：**
- `xianyu-super-butler/utils/xianyu_slider_stealth.py` - 滑块验证破解（316KB，核心文件）
- `xianyu-super-butler/publisher_adapter/product_publisher.py` - 发布逻辑

**发布 API (`backend/app/api/products.py`)**
```python
from fastapi import APIRouter, BackgroundTasks
from app.services.task_queue import TaskQueue

router = APIRouter(prefix="/api/products")
task_queue = TaskQueue()

@router.post("/crawl")
async def crawl_product(url: str, account_id: int):
    """爬取商品信息"""
    account = db.get_account(account_id)
    crawler = ProductCrawler(db.decrypt(account.cookie))
    product = await crawler.crawl_product_by_url(url)
    return product

@router.post("/publish")
async def publish_product(product_data: dict, account_id: int, background_tasks: BackgroundTasks):
    """发布商品（异步）"""
    task_id = task_queue.create_task("publish", account_id, product_data)
    background_tasks.add_task(task_queue.execute_task, task_id)
    return {"task_id": task_id}

@router.get("/tasks/{task_id}")
async def get_task_status(task_id: str):
    """查询任务状态"""
    return task_queue.get_task(task_id)

@router.post("/batch-publish")
async def batch_publish(products: list[dict], account_id: int):
    """批量发布"""
    task_ids = []
    for product in products:
        task_id = task_queue.create_task("publish", account_id, product)
        task_ids.append(task_id)
    return {"task_ids": task_ids}
```

**参考文件：**
- `xianyu-super-butler/reply_server.py` - 搜索发布相关端点
- `xianyu-super-butler/publisher_adapter/api.py` - 发布 API 设计

---

**3.3 Product Management UI**

**产品页面 (`frontend/src/pages/Products.tsx`)**
```typescript
import { useState } from 'react'
import { api } from '../api/client'

export default function Products() {
  const [url, setUrl] = useState('')
  const [product, setProduct] = useState(null)
  const [publishing, setPublishing] = useState(false)

  const handleCrawl = async () => {
    const res = await api.post('/api/products/crawl', { url, account_id: 1 })
    setProduct(res.data)
  }

  const handlePublish = async () => {
    setPublishing(true)
    const res = await api.post('/api/products/publish', {
      product_data: product,
      account_id: 1
    })
    // 轮询任务状态
    const taskId = res.data.task_id
    const interval = setInterval(async () => {
      const status = await api.get(`/api/products/tasks/${taskId}`)
      if (status.data.status === 'completed') {
        clearInterval(interval)
        setPublishing(false)
        alert('发布成功！')
      }
    }, 2000)
  }

  return (
    <div className="p-6">
      <div className="mb-4">
        <input
          value={url}
          onChange={e => setUrl(e.target.value)}
          placeholder="输入商品 URL"
          className="border p-2 w-full"
        />
        <button onClick={handleCrawl} className="mt-2 bg-blue-500 text-white px-4 py-2">
          爬取商品
        </button>
      </div>

      {product && (
        <div className="border p-4">
          <h2 className="text-xl font-bold">{product.title}</h2>
          <p className="text-lg text-red-500">¥{product.price}</p>
          <div className="grid grid-cols-4 gap-2 my-4">
            {product.images.map((img, i) => (
              <img key={i} src={img} alt="" className="w-full" />
            ))}
          </div>
          <p>{product.description}</p>
          <button
            onClick={handlePublish}
            disabled={publishing}
            className="mt-4 bg-green-500 text-white px-4 py-2"
          >
            {publishing ? '发布中...' : '一键发布'}
          </button>
        </div>
      )}
    </div>
  )
}
```

**参考文件：**
- `xianyu-super-butler/xy/src/pages/Products.tsx`
- `xianyu-super-butler/xy/src/components/ProductCard.tsx`

---

### Phase 4: Order Management

**4.1 Order Sync**

**WebSocket 连接 (`backend/app/services/websocket_handler.py`)**
```python
import websocket
import json
import asyncio

class XianyuWebSocket:
    def __init__(self, cookie: str):
        self.cookie = cookie
        self.ws = None

    async def connect(self):
        """连接闲鱼 WebSocket"""
        ws_url = "wss://h5.m.goofish.com/ws"
        self.ws = await websocket.connect(ws_url, extra_headers={
            "Cookie": self.cookie
        })

        # 发送心跳
        asyncio.create_task(self._heartbeat())

        # 监听消息
        async for message in self.ws:
            data = json.loads(message)
            if data["type"] == "order":
                await self._handle_order_event(data)
            elif data["type"] == "message":
                await self._handle_message_event(data)

    async def _heartbeat(self):
        """每 15 秒发送心跳"""
        while True:
            await self.ws.send(json.dumps({"type": "ping"}))
            await asyncio.sleep(15)

    async def _handle_order_event(self, data):
        """处理订单事件"""
        order = data["order"]
        # 保存到数据库
        db.save_order(order)
        # 触发自动回复/自动发货
```

**参考文件：**
- `xianyu-super-butler/XianyuAutoAsync.py` - WebSocket 实现（核心文件）
- `xianyu-super-butler/order_event_hub.py` - 事件处理

**订单爬取 (`backend/app/services/order_manager.py`)**
```python
from playwright.async_api import async_playwright
import asyncio

class OrderManager:
    def __init__(self, cookie: str):
        self.cookie = cookie

    async def fetch_orders(self, page_size: int = 50) -> list:
        """获取订单列表"""
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            context = await browser.new_context()
            await context.add_cookies(self._parse_cookies(self.cookie))
            page = await context.new_page()

            await page.goto("https://h5.m.goofish.com/app/idleFish-F2e/fish-order/list")
            await page.wait_for_selector(".order-item")

            orders = []
            items = await page.locator(".order-item").all()
            for item in items:
                order = {
                    "order_id": await item.locator(".order-id").inner_text(),
                    "buyer_name": await item.locator(".buyer-name").inner_text(),
                    "product_title": await item.locator(".product-title").inner_text(),
                    "amount": await item.locator(".amount").inner_text(),
                    "status": await item.locator(".status").inner_text()
                }
                orders.append(order)

            return orders

    async def batch_refresh_orders(self, account_ids: list[int], concurrency: int = 5):
        """批量刷新订单"""
        semaphore = asyncio.Semaphore(concurrency)

        async def refresh_one(account_id):
            async with semaphore:
                account = db.get_account(account_id)
                orders = await self.fetch_orders()
                for order in orders:
                    db.upsert_order(account_id, order)

        tasks = [refresh_one(aid) for aid in account_ids]
        await asyncio.gather(*tasks)
```

**参考文件：**
- `xianyu-super-butler/order_status_query_playwright.py` - Playwright 订单查询
- `xianyu-super-butler/order_status_handler.py` - 订单状态处理

---

**4.2 Order Management UI**

**订单页面 (`frontend/src/pages/Orders.tsx`)**
```typescript
import { useState, useEffect } from 'react'
import { api } from '../api/client'

export default function Orders() {
  const [orders, setOrders] = useState([])
  const [selectedOrder, setSelectedOrder] = useState(null)
  const [filter, setFilter] = useState('all')

  useEffect(() => {
    loadOrders()
  }, [filter])

  const loadOrders = async () => {
    const res = await api.get('/api/orders', { params: { status: filter } })
    setOrders(res.data)
  }

  const handleBatchRefresh = async () => {
    await api.post('/api/orders/batch-refresh')
    loadOrders()
  }

  return (
    <div className="flex h-full">
      <div className="flex-1 p-6">
        <div className="mb-4 flex gap-2">
          <button onClick={handleBatchRefresh}>批量刷新</button>
          <select value={filter} onChange={e => setFilter(e.target.value)}>
            <option value="all">全部</option>
            <option value="pending">待发货</option>
            <option value="shipped">已发货</option>
          </select>
        </div>

        <table className="w-full">
          <thead>
            <tr>
              <th>订单号</th>
              <th>买家</th>
              <th>商品</th>
              <th>金额</th>
              <th>状态</th>
            </tr>
          </thead>
          <tbody>
            {orders.map(order => (
              <tr key={order.id} onClick={() => setSelectedOrder(order)}>
                <td>{order.order_id}</td>
                <td>{order.buyer_name}</td>
                <td>{order.product_title}</td>
                <td>¥{order.amount}</td>
                <td>{order.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selectedOrder && (
        <div className="w-96 border-l p-6">
          <h3 className="text-xl font-bold mb-4">订单详情</h3>
          <div className="space-y-2">
            <p><strong>订单号:</strong> {selectedOrder.order_id}</p>
            <p><strong>买家:</strong> {selectedOrder.buyer_name}</p>
            <p><strong>收货人:</strong> {selectedOrder.recipient_name}</p>
            <p><strong>地址:</strong> {selectedOrder.recipient_address}</p>
            <p><strong>电话:</strong> {selectedOrder.recipient_phone}</p>
          </div>
        </div>
      )}
    </div>
  )
}
```

**参考文件：**
- `xianyu-super-butler/xy/src/pages/Orders.tsx`
- `xianyu-super-butler/xy/src/components/OrderTable.tsx`

---

### Phase 5: Auto-Reply System

**5.1 Keyword Engine**

**关键词匹配 (`backend/app/services/reply_engine.py`)**
```python
import re
from typing import Optional

class ReplyEngine:
    def __init__(self, account_id: int):
        self.account_id = account_id
        self.keywords = db.get_keywords(account_id)

    def match_keyword(self, message: str) -> Optional[str]:
        """匹配关键词并返回回复"""
        # 按优先级排序
        sorted_keywords = sorted(self.keywords, key=lambda k: k.priority, reverse=True)

        for kw in sorted_keywords:
            if not kw.enabled:
                continue

            if kw.match_type == "exact":
                if kw.keyword == message:
                    return kw.reply_text
            elif kw.match_type == "fuzzy":
                if kw.keyword in message:
                    return kw.reply_text
            elif kw.match_type == "regex":
                if re.search(kw.keyword, message):
                    return kw.reply_text

        return None  # 没有匹配，使用 AI 回复

    async def handle_message(self, order_id: str, message: str):
        """处理消息"""
        # 先尝试关键词匹配
        reply = self.match_keyword(message)
        method = "keyword"

        # 如果没有匹配，使用 AI
        if reply is None:
            reply = await self.ai_reply(order_id, message)
            method = "ai"

        # 发送回复
        await self.send_reply(order_id, reply)

        # 记录日志
        db.log_reply(self.account_id, order_id, message, reply, method)
```

**参考文件：**
- `xianyu-super-butler/ai_reply_engine.py` - AI 回复引擎
- `xianyu-super-butler/db_manager.py` - 关键词存储

---

**5.2 AI Reply Engine**

**AI 回复 (`backend/app/services/ai_bargain.py`)**
```python
import anthropic

class AIReplyEngine:
    def __init__(self, api_key: str):
        self.client = anthropic.Anthropic(api_key=api_key)

    async def generate_reply(self, context: dict) -> str:
        """生成 AI 回复"""
        prompt = f"""
你是一个闲鱼卖家客服。根据以下信息回复买家：

商品信息：
- 标题：{context['product_title']}
- 价格：{context['product_price']}
- 描述：{context['product_description']}

买家消息：{context['buyer_message']}

订单状态：{context['order_status']}

请生成一个友好、专业的回复。如果买家在砍价，根据以下规则：
- 最低价格：{context['min_price']}
- 折扣策略：{context['discount_strategy']}
"""

        message = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}]
        )

        return message.content[0].text

    async def negotiate_price(self, offer: float, min_price: float, strategy: str) -> str:
        """价格谈判"""
        if offer >= min_price:
            return f"好的，{offer}元可以成交！"
        elif strategy == "firm":
            return f"抱歉，最低价格是{min_price}元，不能再低了。"
        elif strategy == "flexible":
            counter = (offer + min_price) / 2
            return f"这个价格有点低，{counter}元怎么样？"
```

**参考文件：**
- `xianyu-super-butler/ai_reply_engine.py` - 完整的 AI 回复实现

---

**5.3 Auto-Reply UI**

**自动回复配置页面 (`frontend/src/pages/AutoReply.tsx`)**
```typescript
import { useState, useEffect } from 'react'
import { api } from '../api/client'

export default function AutoReply() {
  const [keywords, setKeywords] = useState([])
  const [aiConfig, setAiConfig] = useState({})

  return (
    <div className="p-6">
      <div className="mb-6">
        <h2 className="text-xl font-bold mb-4">关键词管理</h2>
        <button onClick={() => setShowModal(true)}>添加关键词</button>
        <table className="w-full mt-4">
          <thead>
            <tr>
              <th>关键词</th>
              <th>回复内容</th>
              <th>优先级</th>
              <th>匹配方式</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            {keywords.map(kw => (
              <tr key={kw.id}>
                <td>{kw.keyword}</td>
                <td>{kw.reply_text}</td>
                <td>{kw.priority}</td>
                <td>{kw.match_type}</td>
                <td>{kw.enabled ? '启用' : '禁用'}</td>
                <td>
                  <button onClick={() => handleEdit(kw)}>编辑</button>
                  <button onClick={() => handleDelete(kw.id)}>删除</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div>
        <h2 className="text-xl font-bold mb-4">AI 配置</h2>
        <div className="space-y-4">
          <div>
            <label>API Key</label>
            <input type="password" value={aiConfig.api_key} />
          </div>
          <div>
            <label>最低价格</label>
            <input type="number" value={aiConfig.min_price} />
          </div>
          <div>
            <label>砍价策略</label>
            <select value={aiConfig.strategy}>
              <option value="firm">坚定</option>
              <option value="flexible">灵活</option>
            </select>
          </div>
          <button onClick={handleSaveAIConfig}>保存配置</button>
        </div>
      </div>
    </div>
  )
}
```

**参考文件：**
- `xianyu-super-butler/xy/src/pages/AutoReply.tsx`

---

### Phase 6: Auto-Shipping System

**6.1 Shipping Engine**

**自动发货服务 (`backend/app/services/shipping_engine.py`)**
```python
from datetime import datetime, timedelta
import asyncio

class ShippingEngine:
    def __init__(self, account_id: int):
        self.account_id = account_id
        self.rules = db.get_shipping_rules(account_id)

    def evaluate_rules(self, order: dict) -> Optional[dict]:
        """评估订单是否满足自动发货规则"""
        for rule in self.rules:
            if not rule.enabled:
                continue
            if self._check_conditions(order, rule.conditions):
                return rule
        return None

    def _check_conditions(self, order: dict, conditions: dict) -> bool:
        """检查条件"""
        if "min_amount" in conditions and order["amount"] < conditions["min_amount"]:
            return False
        if "product_types" in conditions and order["product_type"] not in conditions["product_types"]:
            return False
        return True

    async def auto_ship(self, order_id: str):
        """自动发货"""
        order = db.get_order(order_id)
        rule = self.evaluate_rules(order)
        if rule is None:
            return

        if rule.delay_hours > 0:
            await asyncio.sleep(rule.delay_hours * 3600)

        await self._ship_order(order_id, rule.logistics_provider)
        db.log_shipping(self.account_id, order_id, rule.id)
```

**参考文件：**
- `xianyu-super-butler/reply_server.py` - 搜索 `manual-ship`

---

**6.2 Shipping Rules UI**

**自动发货配置页面 (`frontend/src/pages/AutoShipping.tsx`)**
```typescript
export default function AutoShipping() {
  const [rules, setRules] = useState([])

  return (
    <div className="p-6">
      <h2 className="text-xl font-bold mb-4">自动发货规则</h2>
      <button onClick={handleAddRule}>添加规则</button>
      <div className="mt-4 space-y-4">
        {rules.map(rule => (
          <div key={rule.id} className="border p-4 rounded">
            <h3 className="font-bold">{rule.name}</h3>
            <p>最低金额: ¥{rule.conditions.min_amount}</p>
            <p>延迟: {rule.delay_hours}小时</p>
            <p>物流: {rule.logistics_provider}</p>
          </div>
        ))}
      </div>
    </div>
  )
}
```

**参考文件：**
- `xianyu-super-butler/xy/src/pages/AutoShipping.tsx`

---

### Phase 7: AI Bargaining

**AI 砍价已在 Phase 5.2 中实现**

**砍价配置 API (`backend/app/api/replies.py`)**
```python
@router.put("/accounts/{account_id}/ai-config")
async def update_ai_config(account_id: int, config: dict):
    db.update_account_ai_config(account_id, config)
    return {"success": True}

@router.get("/accounts/{account_id}/bargain-logs")
async def get_bargain_logs(account_id: int):
    return db.get_bargain_logs(account_id)
```

---

### Phase 8: Analytics & Reporting

**8.1 Data Collection**

**数据聚合 (`backend/app/services/analytics.py`)**
```python
from datetime import datetime, timedelta

class AnalyticsService:
    def get_dashboard_metrics(self, account_id: int) -> dict:
        today = datetime.now().date()
        orders = db.get_orders(account_id, date_from=today)
        return {
            "today_sales": sum(o.amount for o in orders),
            "today_orders": len(orders),
            "pending_orders": len([o for o in orders if o.status == "pending"])
        }

    def get_sales_trend(self, account_id: int, days: int = 30) -> list:
        date_from = datetime.now() - timedelta(days=days)
        orders = db.get_orders(account_id, date_from=date_from)
        daily_sales = {}
        for order in orders:
            date = order.created_at.date()
            daily_sales[date] = daily_sales.get(date, 0) + order.amount
        return [{"date": str(d), "sales": s} for d, s in sorted(daily_sales.items())]
```

**参考文件：**
- `xianyu-super-butler/reply_server.py` - 搜索 `analytics`

---

**8.2 Analytics UI**

**数据分析页面 (`frontend/src/pages/Analytics.tsx`)**
```typescript
import { Line } from 'react-chartjs-2'

export default function Analytics() {
  const [metrics, setMetrics] = useState({})
  const [salesTrend, setSalesTrend] = useState([])

  return (
    <div className="p-6">
      <div className="grid grid-cols-4 gap-4 mb-6">
        <div className="bg-white p-4 rounded shadow">
          <h3>今日销售额</h3>
          <p className="text-2xl font-bold">¥{metrics.today_sales}</p>
        </div>
        <div className="bg-white p-4 rounded shadow">
          <h3>今日订单</h3>
          <p className="text-2xl font-bold">{metrics.today_orders}</p>
        </div>
      </div>
      <div className="bg-white p-6 rounded shadow">
        <h3 className="text-xl font-bold mb-4">销售趋势</h3>
        <Line data={{
          labels: salesTrend.map(d => d.date),
          datasets: [{label: '销售额', data: salesTrend.map(d => d.sales)}]
        }} />
      </div>
    </div>
  )
}
```

**参考文件：**
- `xianyu-super-butler/xy/src/pages/Dashboard.tsx`

---

### Phase 9: Advanced Features

**9.1 Multi-User Permissions**
- Role-based access control (admin, user)
- User management endpoints
- Permission matrix in database
- Audit logging for sensitive operations

**9.2 Slider Verification**
- Playwright-based slider bypass with stealth techniques
- 99% success rate through pattern recognition
- Retry logic with exponential backoff
- Fallback to manual verification if needed

**参考文件：**
- `xianyu-super-butler/utils/xianyu_slider_stealth.py` - 核心滑块破解实现（316KB）

**9.3 System Monitoring**
- Real-time log streaming via SSE
- System health dashboard
- Task queue monitoring
- Error tracking and alerts

## Critical Files to Create

### Backend Core
- `backend/app/main.py` - FastAPI application factory, CORS, middleware setup
- `backend/app/config.py` - Environment-based configuration (database, secrets, API keys)
- `backend/app/database/db.py` - SQLAlchemy engine, session management, encryption wrapper
- `backend/app/database/models.py` - All SQLAlchemy models (User, XianyuAccount, Order, etc.)

### Backend API Routes
- `backend/app/api/auth.py` - Login, register, token refresh, logout
- `backend/app/api/accounts.py` - CRUD for Xianyu accounts, QR login, cookie validation
- `backend/app/api/products.py` - Crawl product, get seller items, publish, batch publish
- `backend/app/api/orders.py` - List orders, sync orders, order details, batch refresh
- `backend/app/api/replies.py` - Keyword CRUD, AI config, reply logs, test reply
- `backend/app/api/shipping.py` - Shipping rules CRUD, manual ship, shipping logs
- `backend/app/api/analytics.py` - Dashboard metrics, sales trends, product performance

### Backend Services
- `backend/app/services/xianyu_client.py` - Hybrid client (HTTP + Playwright), cookie management, WebSocket handler
- `backend/app/services/product_crawler.py` - Extract product info, download images, parse seller items
- `backend/app/services/product_publisher.py` - Publish logic, image upload, template rendering
- `backend/app/services/reply_engine.py` - Keyword matching, AI fallback, context building
- `backend/app/services/ai_bargain.py` - Price negotiation, discount rules, counter-offers
- `backend/app/services/shipping_engine.py` - Rule evaluation, delayed shipping, logistics API
- `backend/app/services/order_manager.py` - Order sync, batch refresh, status updates
- `backend/app/services/task_queue.py` - Async task executor, per-account locks, status tracking

### Backend Utils
- `backend/app/utils/crypto.py` - Fernet encryption for cookies/passwords
- `backend/app/utils/slider.py` - Playwright slider verification bypass
- `backend/app/utils/excel.py` - Excel import/export with openpyxl

### Frontend Core
- `frontend/src/App.tsx` - Router setup, auth provider, layout
- `frontend/src/stores/authStore.ts` - Zustand store for authentication
- `frontend/src/stores/accountStore.ts` - Zustand store for Xianyu accounts
- `frontend/src/api/client.ts` - Axios instance with interceptors

### Frontend Pages
- `frontend/src/pages/Dashboard.tsx` - Metrics overview, quick actions
- `frontend/src/pages/Accounts.tsx` - Account list, add/edit modal, QR login
- `frontend/src/pages/Products.tsx` - Product search, seller items, publish interface
- `frontend/src/pages/Orders.tsx` - Order table, filters, detail panel, batch operations
- `frontend/src/pages/AutoReply.tsx` - Keyword table, AI config, reply logs
- `frontend/src/pages/AutoShipping.tsx` - Shipping rules, rule builder
- `frontend/src/pages/Analytics.tsx` - Charts and data visualization
- `frontend/src/pages/Settings.tsx` - User settings, system config

### Frontend Components
- `frontend/src/components/Layout.tsx` - Sidebar, header, main content area
- `frontend/src/components/ui/` - Reusable UI components (Button, Input, Modal, Table, etc.)

### Configuration
- `backend/requirements.txt` - Python dependencies
- `frontend/package.json` - Node dependencies
- `docker-compose.yml` - Multi-container setup (backend, frontend, nginx)
- `.env.example` - Environment variable template

## Key Technical Decisions

### 1. Hybrid API Approach
- Use direct HTTP requests for read operations (faster, less resource-intensive)
- Use Playwright for write operations and protected endpoints (more reliable)
- Maintain persistent browser contexts per account (reduce startup overhead)
- Implement browser pooling (max 3 instances per account)

### 2. Concurrency Control
- Global semaphore for max concurrent tasks (e.g., 10)
- Per-account asyncio locks to prevent conflicts
- Task queue with priority levels
- Graceful degradation under load

### 3. Real-Time Updates
- WebSocket connection to Xianyu for order/message events
- Server-Sent Events (SSE) for log streaming to frontend
- Heartbeat mechanism to detect disconnections
- Automatic reconnection with exponential backoff

### 4. Security
- Fernet encryption for cookies and passwords in database
- JWT tokens with short expiration (15 min access, 7 day refresh)
- HTTPS only in production
- Rate limiting on sensitive endpoints
- CAPTCHA on login
- Per-user data isolation (all queries filtered by user_id)

### 5. Performance Optimizations
- Browser instance pooling (reuse contexts)
- Analytics data caching (pre-compute daily)
- Lazy loading for large order lists
- Pagination on all list endpoints
- Database indexes on frequently queried fields

### 6. Error Handling
- Structured logging with Loguru
- Retry logic with exponential backoff
- Graceful fallbacks (AI → keyword → default reply)
- User-friendly error messages
- Detailed error logs for debugging

## Verification & Testing

### End-to-End Testing Flow

**1. User Authentication**
- Register new user → verify JWT token returned
- Login with credentials → verify access token and refresh token
- Access protected endpoint → verify 401 without token
- Refresh token → verify new access token issued

**2. Account Management**
- Add Xianyu account with manual cookie → verify encrypted in database
- Enable/disable account → verify status updates
- Validate cookie → verify Xianyu API call succeeds
- QR login flow → verify cookie extracted and saved

**3. Product Crawling & Publishing**
- Crawl product by URL → verify all fields extracted (title, price, images, description)
- Get seller items → verify list of products returned
- One-click publish → verify task created and product published to Xianyu
- Check publish history → verify record saved

**4. Order Management**
- Sync orders → verify orders fetched from Xianyu and saved to database
- Batch refresh → verify concurrent processing completes
- View order details → verify recipient info displayed
- Update order status → verify status changed in database

**5. Auto-Reply**
- Add keyword → verify saved to database
- Receive message matching keyword → verify auto-reply sent
- Receive message with no keyword match → verify AI reply generated
- Check reply logs → verify all replies logged

**6. Auto-Shipping**
- Create shipping rule → verify rule saved
- Order meets rule conditions → verify automatic shipment triggered
- Check shipping logs → verify shipment recorded

**7. Analytics**
- View dashboard → verify metrics calculated correctly
- View sales trends → verify chart data accurate
- Export to Excel → verify file downloads with correct data

### Manual Testing Checklist
- [ ] User can register and login
- [ ] User can add Xianyu account (cookie input)
- [ ] User can crawl product details
- [ ] User can publish product to Xianyu
- [ ] User can view orders
- [ ] User can configure auto-reply keywords
- [ ] User can configure auto-shipping rules
- [ ] User can view analytics dashboard
- [ ] Multi-account operations don't conflict
- [ ] Real-time updates work (WebSocket)
- [ ] Slider verification bypasses successfully
- [ ] Excel import/export works
- [ ] System handles errors gracefully

## Development Workflow

### Initial Setup
1. Create project directories
2. Initialize backend with FastAPI and SQLAlchemy
3. Initialize frontend with Vite + React + TypeScript
4. Set up database models and migrations
5. Implement authentication system
6. Build basic frontend shell with routing

### Iterative Development
- Follow phases 1-9 sequentially
- Test each feature before moving to next
- Commit frequently with descriptive messages
- Keep frontend and backend in sync

### Deployment
- Build frontend static assets
- Configure nginx reverse proxy
- Set up Docker containers
- Configure environment variables
- Run database migrations
- Start services with docker-compose

## Notes

- This is a large project (~15,000-20,000 lines of code estimated)
- Development time: 2-3 weeks for MVP, 4-6 weeks for full features
- Xianyu API may change; hybrid approach provides resilience
- Slider verification success rate depends on Xianyu's anti-bot measures
- AI reply quality depends on LLM model choice and prompt engineering
- Consider rate limits when implementing batch operations
- User will handle testing with their own Xianyu accounts
