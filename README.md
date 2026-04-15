# 闲鱼自动化管理系统

> 仅供学习与技术研究，请勿用于任何违规或商业用途。

## 项目简介
本项目是一个基于 `FastAPI + Playwright + SQLite` 的闲鱼自动化管理系统，提供 Web 管理后台，支持多用户、多账号、自动回复、自动发货、定时任务、日志监控与在线更新。

## 功能概览
- 多用户与权限体系：登录鉴权、管理员能力、会话管理、安全防护（验证码/防暴力破解）。
- 多账号管理：支持多个闲鱼账号并行运行、启停、状态查看、Cookie 管理。
- 自动回复：支持通用关键词、商品专属关键词、默认回复、AI 回复（OpenAI/兼容接口）。
- 自动发货：支持规则匹配、多规格、延时发货、文本/图片/API 等发货方式。
- 订单与运营：订单状态流转、通知渠道、运营管理页面。
- 一键擦亮与定时任务：支持账号商品一键擦亮和每日定时擦亮。
- 实时日志与健康检查：Web 端查看日志，提供 `/health` 健康检查。
- 自动热更新：支持基于清单的增量更新、文件备份、回滚辅助。

## 运行环境
- Python 3.11+
- Node.js 16+（用于 `PyExecJS`）
- Docker 20.10+ / Docker Compose 2.0+（推荐部署方式）
- Windows / Linux / macOS

## 快速开始

### 方式一：Docker 脚本部署（推荐）

Linux/macOS:

```bash
git clone https://github.com/sizhui2567/xianyu.git
cd xianyu
chmod +x tools/scripts/docker-deploy.sh
./tools/scripts/docker-deploy.sh
```

Windows:

```bat
git clone https://github.com/sizhui2567/xianyu.git
cd xianyu
tools\scripts\docker-deploy.bat
```

默认访问地址：
- `docker-compose.yml`：`http://localhost:9000`
- `docker-compose-cn.yml`：`http://localhost:8000`

### 方式二：手动 Docker Compose

默认构建：

```bash
docker compose up -d --build
```

国内构建：

```bash
docker compose -f docker-compose-cn.yml up -d --build
```

### 方式三：本地直接运行

```bash
git clone https://github.com/sizhui2567/xianyu.git
cd xianyu

python -m venv venv
# Linux/macOS
source venv/bin/activate
# Windows
# venv\Scripts\activate

pip install --upgrade pip
pip install -r requirements.txt
playwright install chromium
# Linux 可能还需要
# playwright install-deps chromium

python Start.py
```

本地运行默认地址：`http://localhost:8090`

## 使用方法
1. 首次启动后访问 Web 后台并登录。
2. 进入账号管理，添加闲鱼账号（Cookie 或账号密码方式）。
3. 在“自动回复”中配置关键词、默认话术，按需启用 AI 回复。
4. 在“自动发货/卡券规则”中配置商品与发货规则映射。
5. 在“定时任务”中配置每日自动擦亮。
6. 在“日志/系统监控”中查看运行状态、异常与处理结果。

## 默认账户
- 用户名：`admin`
- 密码：`admin123`

首次登录请立即修改默认密码。

## 常用地址
- Web：`/`
- API 文档：`/docs`
- 健康检查：`/health`

## 项目目录（简）
- `Start.py`：主启动入口
- `app/api/`：API 与 Web 服务实现（含 `reply_server.py`）
- `app/automation/`：自动化核心逻辑（含 `XianyuAutoAsync.py`）
- `app/services/`：业务服务层（账号、AI、订单事件/状态）
- `app/data/`：数据访问层（`db_manager.py`）
- `app/infra/`：基础设施层（日志、更新、清单生成）
- `app/core/`：核心配置层（`config.py`）
- 根目录同名 `*.py`：兼容包装层（保留旧导入路径，逐步迁移用）
- `tools/scripts/`：部署、调试、预检查脚本
- `static/`：前端页面与静态资源
- `utils/`：工具与业务辅助模块
- `docs/analysis/`：分析文档
- `docs/manual/`：使用与运维手册
- `docs/reports/`：测试/联调报告

## 安全与配置建议
- `global_config.yml` 中可能包含 Cookie、Token、API Key 等敏感信息，请勿上传。
- 建议使用本地私有配置文件或环境变量管理密钥。
- 生产环境请修改默认管理员账号密码，并启用最小权限原则。
- 上传 GitHub 前请先看：[docs/manual/github_privacy_upload_checklist.md](docs/manual/github_privacy_upload_checklist.md)

## 参考项目
- [zhinianboke-new/xianyu-auto-reply](https://github.com/zhinianboke-new/xianyu-auto-reply)
- [cv-cat/XianYuApis](https://github.com/cv-cat/XianYuApis)
- [shaxiu/XianyuAutoAgent](https://github.com/shaxiu/XianyuAutoAgent)
- [Kaguya233qwq/myfish](https://github.com/Kaguya233qwq/myfish)

## 免责声明
本项目按“现状”提供。使用者需自行承担部署、配置与使用风险，并遵守当地法律法规及平台规则。
