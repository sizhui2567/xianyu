# xianyu-auto-reply-fix 联通测试报告（Docker + 本地）

- 测试时间: 2026-03-28 00:23:41 +08:00
- 测试目录: `d:\AI code\claude\xinayu_v3\xianyu-auto-reply-fix`
- 测试目标: 完成项目学习与“联通验证”级别测试（Docker 主路径 + 本地 Python 对照路径）

## 1. 基线信息

- 仓库: `https://github.com/GuDong2003/xianyu-auto-reply-fix`
- 分支: `main`
- Commit: `3c66933967626eb367fb4960681611d99cdd9bcb`
- 关键入口文件:
  - `Start.py`（本地启动入口，初始化 CookieManager + 启动 FastAPI）
  - `reply_server.py`（FastAPI 应用与核心 API 路由）
  - `docker-compose.yml`（默认端口 9000:8090）
  - `docker-compose-cn.yml`（国内配置，端口 8000:8090）
  - `entrypoint.sh`（容器启动脚本，最终 `exec python Start.py`）

## 2. 学习摘要（模块职责 + 启动链路）

### 2.1 模块职责

- `Start.py`
  - 启动前数据迁移检查（`data/` 下数据库文件）
  - Playwright 浏览器可用性检查与补装
  - 创建 `CookieManager`，加载数据库与配置中的账号任务
  - 以后台线程启动 `uvicorn`（`reply_server:app`）
- `reply_server.py`
  - 提供 Web 页面与 REST API（登录、账号管理、消息、自动回复、发货、验证码、系统设置等）
  - 健康检查接口 `/health`
  - OpenAPI 文档 `/docs`、`/openapi.json`
  - 登录接口 `/login`，默认启用登录验证码开关逻辑
- `docker-compose-cn.yml`
  - 端口映射 `8000:8090`
  - 挂载 `./data`、`./logs`、`./global_config.yml`、`./backups`
  - 环境变量提供默认管理员账号来源（`ADMIN_USERNAME=admin`、`ADMIN_PASSWORD=admin123`）

### 2.2 启动链路

- Docker 路径: `docker compose up` -> `entrypoint.sh` -> `python Start.py` -> `Start.py` 后台起 `uvicorn` -> `reply_server:app` 对外提供 8090（映射到主机 8000/9000）。
- 本地路径: `python Start.py` -> 同样流程，默认监听 `0.0.0.0:8090`。

### 2.3 端口与默认账号来源

- 端口映射:
  - `docker-compose.yml`: `9000 -> 8090`
  - `docker-compose-cn.yml`: `8000 -> 8090`
  - 本地: `8090`
- 默认管理员凭据来源:
  - `README.md`：默认管理员 `admin / admin123`
  - `docker-compose*.yml` 环境变量默认值同上

## 3. 环境信息

- OS: Windows `10.0.26200.0`
- PowerShell: `5.1.26100.7920`
- Node.js: `v22.18.0`
- Python:
  - 系统默认 `3.12.6`
  - 额外安装 `3.11.9`（用于本地主路径测试）
- Docker: `29.2.1`
- Docker Compose: `v5.0.2`

## 4. Docker 路径测试（先执行）

### 4.1 执行命令（可复现）

```powershell
git clone https://github.com/GuDong2003/xianyu-auto-reply-fix.git
cd xianyu-auto-reply-fix

# 首次按计划使用国内 compose
docker compose -f docker-compose-cn.yml up -d --build

# 状态与健康检查
docker compose -f docker-compose-cn.yml ps
docker inspect --format='{{json .State.Health}}' <container_id>

# 联通验证
GET http://localhost:8000/health
GET http://localhost:8000/docs
GET http://localhost:8000/
GET http://localhost:8000/openapi.json
```

### 4.2 首次失败点（已复现）

- 失败现象:
  - 构建阶段 `apt-get update` 访问 `mirrors.ustc.edu.cn` 失败（镜像站不可达）。
  - 同时 `pip` 走清华镜像，网络条件不稳定时也存在失败风险。
- 排查顺序（按计划执行）:
  1. 容器日志/构建日志
  2. 端口占用（`8000/8090/9000`）
  3. healthcheck
  4. 挂载项（`global_config.yml`、`data/`、`logs/`）
  5. 重建镜像

### 4.3 本次测试修复动作（为保证联通验证落地）

- 已修改（本地测试副本）:
  - `Dockerfile`
  - `Dockerfile-cn`
- 修改内容:
  - 去掉将 Debian 源替换为 `mirrors.ustc.edu.cn` 的步骤
  - `pip install` 从清华镜像回退到默认 PyPI
- 目的: 提升跨网络环境构建成功率。

### 4.4 Docker 联通验证结果

- `docker compose -f docker-compose-cn.yml ps`: `Up (healthy)`，映射 `0.0.0.0:8000->8090`
- `docker inspect` health: `Status=healthy`
- API/Web 验证:
  - `GET /health` -> `200`
  - `GET /docs` -> `200`
  - `GET /` -> `200`
  - `GET /openapi.json` -> `200`
  - `openapi paths` 数量: `157`

### 4.5 Docker 登录验证（admin/admin123）

- 直接 `POST /login`（仅用户名密码）返回:
  - `{"success":false,"message":"请输入验证码","captcha_required":true,...}`
- 原因:
  - 系统登录验证码开关默认启用（`/api/login-captcha-enabled` 返回 `{"enabled":true}`）
- 实际通过验证方式:
  1. `GET /captcha/generate` 获取验证码图片和 `X-Captcha-Id`
  2. OCR 识别验证码（`ddddocr`）
  3. `POST /login` 携带 `username/password/captcha_id/captcha_code`
- 结果:
  - 登录成功（`success=true`）
  - 返回 token（长度 43）

## 5. 本地 Python 路径测试（第二阶段）

### 5.1 Python 3.11 主路径

- 执行命令:

```powershell
# 安装 3.11（本机原先仅有 3.12）
winget install -e --id Python.Python.3.11 --accept-source-agreements --accept-package-agreements --silent

# 创建 venv 并安装依赖
py -3.11 -m venv .venv311
.\.venv311\Scripts\python -m pip install --upgrade pip
.\.venv311\Scripts\pip install -r requirements.txt
.\.venv311\Scripts\python -m playwright install chromium

# 启动（测试中用后台进程方式启动 Start.py）
.\.venv311\Scripts\python Start.py
```

### 5.2 本地联通验证结果（8090）

- `GET http://localhost:8090/health` -> `200`
- `GET http://localhost:8090/docs` -> `200`
- `GET http://localhost:8090/` -> `200`
- `GET http://localhost:8090/openapi.json` -> `200`
- `openapi paths` 数量: `157`

### 5.3 本地登录验证（admin/admin123）

- 仅账号密码调用 `/login`：要求验证码（同 Docker）
- 通过验证码流程（`/captcha/generate` + OCR + `/login`）后:
  - 登录成功 `success=true`
  - 返回 token（长度 43）

## 6. 场景验收（A-E）

- A Docker 启动与健康检查: `PASS`
- B Docker 前后端联通（`/`, `/docs`, `/openapi.json`, `/health`）: `PASS`
- C 默认管理账号登录可用（接口方式）: `PASS`
- D 本地 Python 启动并完成同等联通验证: `PASS`
- E 本地失败归因输出: `N/A`（主路径成功，无需兜底 3.12 失败归因）

## 7. 问题与修复建议（优先级）

1. P0: Dockerfile 镜像源硬编码存在地域依赖风险
- 表现: USTC 源不可达时构建失败。
- 建议: 使用官方源为默认；国内源做可选 `ARG`/`build-arg`。

2. P1: 登录验证码默认开启，自动化测试不便
- 表现: 仅 `admin/admin123` 不能直接通过 API 登录。
- 建议: 增加测试模式开关（仅测试环境允许关闭登录验证码）或提供测试专用认证接口。

3. P2: `docker-compose*.yml` 中文注释出现编码异常（显示乱码）
- 建议: 统一 UTF-8（无 BOM）并在 CI 增加编码检查。

## 8. 最终结论

- 结论: **项目可运行，Docker 与本地 Python 两条路径均已联通并验证通过。**
- 可运行路径:
  - Docker: `docker-compose-cn.yml`（本次在 Dockerfile 去镜像站硬编码后稳定）
  - 本地: Python 3.11 + `Start.py`
- 阻塞项:
  - 原始 Dockerfile 在当前网络下存在镜像源不可达导致的构建阻塞（已通过本地测试修复规避）。
- 说明:
  - 本次联通测试不包含真实闲鱼账号 Cookie 业务链路，仅验证服务可启动、接口可访问、默认管理员可登录。
  - 测试收尾已执行 `docker compose -f docker-compose-cn.yml down`，当前环境无残留容器常驻。
