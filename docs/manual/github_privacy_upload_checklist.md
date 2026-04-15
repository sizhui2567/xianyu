# GitHub 上传隐私安全手册（最简版）

适用场景：把项目代码上传到 GitHub，但不泄露 Cookie、Token、密码、数据库等隐私数据。  
适用系统：Windows PowerShell（本项目已内置检查脚本）。

## 1. 每次上传只做这 5 步

```powershell
git add -A
powershell -ExecutionPolicy Bypass -File tools/scripts/safe-publish-check.ps1
git diff --cached --name-status
git commit -m "chore: update"
git push origin <你的分支名>
```

说明：
- 第 2 步如果报 `[WARN]`，先不要 `commit/push`，按下文“失败处理”修完再执行。
- 第 3 步是最后确认本次会上传哪些文件。

## 2. 一条命令版（复制即用）

```powershell
git add -A; powershell -ExecutionPolicy Bypass -File tools/scripts/safe-publish-check.ps1; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; git diff --cached --name-status
```

这条命令会：暂存 -> 扫描 -> 失败即中止 -> 展示即将提交文件。  
确认没问题后再手动执行：

```powershell
git commit -m "chore: update"
git push origin <你的分支名>
```

## 3. 本项目重点禁止上传内容

- `global_config.yml` 里的真实 Cookie/Token/API Key
- `data/`、`logs/`、`*.db`、`*.sqlite*`
- 根目录临时预览文件：`__*.html`、`__*.js`、`__*.png`、`__*.txt`
- `.env`、`.env.*`（仅允许 `.env.example`）
- 任何包含真实账号、手机号、私钥、Webhook 密钥的调试文件

## 4. 检查失败怎么处理

1. 只是不想这次提交某文件：

```powershell
git restore --staged <文件路径>
```

2. 文件应永久不进 Git（但本地保留）：

```powershell
git rm --cached <文件路径>
```

3. 代码里误写了真实值：
- 改成占位符（如 `***`、`your_token_here`）再提交。

## 5. 如果曾经已经泄露过（重要）

1. 立刻让泄露的 Cookie/Token/API Key 失效并重置。  
2. 再清理 Git 历史（仅删最新提交不够，历史仍可被恢复）。  
3. 清理完成后强推并通知协作者重新同步。

## 6. 上传前打勾清单

- 我已执行 `safe-publish-check.ps1` 且结果为 `Check passed`
- `git diff --cached --name-status` 中没有隐私文件
- `global_config.yml` 没有真实敏感值
- 本次提交说明可读、可追溯

