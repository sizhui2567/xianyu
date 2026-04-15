#!/usr/bin/env python3
"""
Generate comprehensive project analysis docs:
1) docs/analysis/ANALYSIS_INDEX.md
2) docs/analysis/PROJECT_ANALYSIS_SUMMARY.md
3) docs/analysis/API_INTERFACE_ANALYSIS.md
4) docs/analysis/PYTHON_FUNCTION_CATALOG.md
5) docs/analysis/FILE_ANALYSIS.md
"""

from __future__ import annotations

import ast
import datetime as dt
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


HTTP_METHODS = {"get", "post", "put", "delete", "patch", "options", "head"}
TEXT_EXTENSIONS = {
    ".py",
    ".md",
    ".txt",
    ".yml",
    ".yaml",
    ".json",
    ".toml",
    ".ini",
    ".cfg",
    ".conf",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".css",
    ".html",
    ".sh",
    ".bat",
    ".ps1",
    ".csv",
}
BINARY_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".svg",
    ".ico",
    ".db",
    ".pyc",
    ".zip",
    ".gz",
    ".7z",
    ".woff",
    ".woff2",
    ".ttf",
    ".eot",
    ".map",
}


def safe_read_text(path: Path) -> str:
    for encoding in ("utf-8", "utf-8-sig", "gb18030", "latin-1"):
        try:
            return path.read_text(encoding=encoding)
        except Exception:
            continue
    return ""


def is_probably_text(path: Path) -> bool:
    ext = path.suffix.lower()
    if ext in TEXT_EXTENSIONS:
        return True
    if ext in BINARY_EXTENSIONS:
        return False
    try:
        with path.open("rb") as f:
            chunk = f.read(2048)
        if b"\x00" in chunk:
            return False
    except Exception:
        return False
    return True


def get_git_tracked_files(root: Path) -> list[str]:
    out = subprocess.check_output(
        ["git", "ls-files"], cwd=root, text=True, encoding="utf-8", errors="ignore"
    )
    return [line.strip() for line in out.splitlines() if line.strip()]


def first_markdown_heading(text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            return stripped.lstrip("#").strip()
    return ""


def first_nonempty_line(text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped[:160]
    return ""


def infer_file_role(rel_path: str, content: str) -> str:
    p = rel_path.lower()
    name = Path(rel_path).name.lower()
    if p.startswith("frontend/"):
        return "前端源码/构建配置"
    if p.startswith("frontend_backup/"):
        return "前端旧版备份源码"
    if p.startswith("openclaw-plugin/"):
        return "OpenClaw 插件实现"
    if p.startswith("standalone_publisher/") or p.startswith("xianyu-standalone-publisher/"):
        return "独立发布器模块"
    if p.startswith("utils/"):
        return "通用工具模块"
    if p.startswith("tests/") or p.startswith("e2e-tests/") or name.startswith("test_"):
        return "测试代码"
    if p.startswith("examples/"):
        return "示例数据/样例脚本"
    if p.startswith("docs/"):
        return "项目文档"
    if p.startswith("nginx/"):
        return "Nginx 反向代理配置"
    if p.startswith("static/"):
        return "静态资源/前端构建产物"
    if p.startswith("logs/"):
        return "运行日志/调试快照"
    if p.startswith("data/"):
        return "运行时数据库/持久化数据"
    if name in {"start.py", "reply_server.py", "db_manager.py", "xianyuautoasync.py"}:
        return "核心后端模块"
    if name.endswith(".py"):
        return "后端业务/脚本模块"
    if name.endswith(".md"):
        return "说明文档"
    if name.endswith((".yml", ".yaml")):
        return "配置文件"
    if name.startswith("dockerfile") or name.startswith("docker-compose"):
        return "容器化部署配置"
    if name.endswith((".json", ".toml")):
        return "项目配置/元数据"
    if name.endswith((".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico")):
        return "图片资源"
    if content:
        if "FastAPI" in content or "uvicorn" in content:
            return "后端服务相关文件"
    return "其他文件"


def get_signature(node: ast.AST) -> str:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return "()"
    args = node.args
    items: list[str] = []

    def fmt_arg(a: ast.arg, default: ast.AST | None = None) -> str:
        name = a.arg
        if default is not None:
            return f"{name}=..."
        return name

    posonly = getattr(args, "posonlyargs", [])
    normal = list(args.args)
    defaults = list(args.defaults)
    pad = len(normal) - len(defaults)
    default_map = [None] * pad + defaults

    for a in posonly:
        items.append(fmt_arg(a))
    if posonly:
        items.append("/")

    for a, d in zip(normal, default_map):
        items.append(fmt_arg(a, d))

    if args.vararg:
        items.append(f"*{args.vararg.arg}")
    elif args.kwonlyargs:
        items.append("*")

    for a, d in zip(args.kwonlyargs, args.kw_defaults):
        items.append(fmt_arg(a, d))

    if args.kwarg:
        items.append(f"**{args.kwarg.arg}")
    return "(" + ", ".join(items) + ")"


def ast_unparse(node: ast.AST) -> str:
    try:
        return ast.unparse(node)
    except Exception:
        return ""


@dataclass
class FunctionInfo:
    file: str
    qualname: str
    is_async: bool
    lineno: int
    end_lineno: int
    signature: str
    doc: str
    decorators: list[str]
    type: str  # function or method


@dataclass
class ClassInfo:
    file: str
    name: str
    lineno: int
    end_lineno: int
    bases: list[str]
    doc: str
    method_count: int


@dataclass
class ApiInfo:
    file: str
    lineno: int
    method: str
    path: str
    handler: str
    decorator: str


class PythonAnalyzer(ast.NodeVisitor):
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.stack: list[str] = []
        self.functions: list[FunctionInfo] = []
        self.classes: list[ClassInfo] = []
        self.apis: list[ApiInfo] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        bases = [ast_unparse(b) for b in node.bases]
        doc = ast.get_docstring(node) or ""
        doc_line = doc.splitlines()[0].strip() if doc else ""
        self.classes.append(
            ClassInfo(
                file=self.file_path,
                name=".".join(self.stack + [node.name]) if self.stack else node.name,
                lineno=node.lineno,
                end_lineno=getattr(node, "end_lineno", node.lineno),
                bases=bases,
                doc=doc_line[:200],
                method_count=0,
            )
        )
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    def _record_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        qualname = ".".join(self.stack + [node.name]) if self.stack else node.name
        doc = ast.get_docstring(node) or ""
        doc_line = doc.splitlines()[0].strip() if doc else ""
        decorators = [ast_unparse(d) for d in node.decorator_list]
        fn_type = "method" if self.stack else "function"
        self.functions.append(
            FunctionInfo(
                file=self.file_path,
                qualname=qualname,
                is_async=isinstance(node, ast.AsyncFunctionDef),
                lineno=node.lineno,
                end_lineno=getattr(node, "end_lineno", node.lineno),
                signature=get_signature(node),
                doc=doc_line[:200],
                decorators=decorators,
                type=fn_type,
            )
        )
        self._extract_api(node, decorators)

    def _extract_api(self, node: ast.FunctionDef | ast.AsyncFunctionDef, decorators: list[str]) -> None:
        for deco in node.decorator_list:
            if not isinstance(deco, ast.Call):
                continue
            func = deco.func
            method_name = None
            if isinstance(func, ast.Attribute):
                method_name = func.attr.lower()
            if method_name not in HTTP_METHODS:
                continue
            path = ""
            if deco.args:
                arg0 = deco.args[0]
                if isinstance(arg0, ast.Constant) and isinstance(arg0.value, str):
                    path = arg0.value
                else:
                    path = ast_unparse(arg0)
            if not path:
                path = "<dynamic>"
            self.apis.append(
                ApiInfo(
                    file=self.file_path,
                    lineno=node.lineno,
                    method=method_name.upper(),
                    path=path,
                    handler=node.name,
                    decorator=ast_unparse(deco),
                )
            )

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._record_function(node)
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._record_function(node)
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()


def parse_python_file(root: Path, rel_path: str) -> tuple[list[FunctionInfo], list[ClassInfo], list[ApiInfo], str]:
    path = root / rel_path
    text = safe_read_text(path)
    module_doc_line = ""
    try:
        tree = ast.parse(text)
        module_doc = ast.get_docstring(tree) or ""
        if module_doc:
            module_doc_line = module_doc.splitlines()[0].strip()[:200]
        analyzer = PythonAnalyzer(rel_path)
        analyzer.visit(tree)
        class_name_set = {c.name for c in analyzer.classes}
        class_method_counter: dict[str, int] = {name: 0 for name in class_name_set}
        for fn in analyzer.functions:
            if fn.type == "method":
                parent = ".".join(fn.qualname.split(".")[:-1])
                if parent in class_method_counter:
                    class_method_counter[parent] += 1
        for c in analyzer.classes:
            c.method_count = class_method_counter.get(c.name, 0)
        return analyzer.functions, analyzer.classes, analyzer.apis, module_doc_line
    except Exception:
        return [], [], [], module_doc_line


def extract_ts_functions(text: str) -> list[str]:
    patterns = [
        r"export\s+async\s+function\s+([A-Za-z_]\w*)\s*\(",
        r"export\s+function\s+([A-Za-z_]\w*)\s*\(",
        r"async\s+function\s+([A-Za-z_]\w*)\s*\(",
        r"function\s+([A-Za-z_]\w*)\s*\(",
        r"export\s+const\s+([A-Za-z_]\w*)\s*=\s*async\s*\(",
        r"export\s+const\s+([A-Za-z_]\w*)\s*=\s*\(",
        r"const\s+([A-Za-z_]\w*)\s*=\s*async\s*\(",
        r"const\s+([A-Za-z_]\w*)\s*=\s*\(",
    ]
    names: list[str] = []
    for p in patterns:
        names.extend(re.findall(p, text))
    # keep order, unique
    seen: set[str] = set()
    ordered: list[str] = []
    for n in names:
        if n not in seen:
            seen.add(n)
            ordered.append(n)
    return ordered


def file_stats(path: Path, content: str | None) -> tuple[int, int]:
    size = path.stat().st_size
    lines = content.count("\n") + 1 if content is not None and content != "" else 0
    return size, lines


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build_docs(root: Path) -> None:
    tracked = get_git_tracked_files(root)
    timestamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    python_functions: list[FunctionInfo] = []
    python_classes: list[ClassInfo] = []
    apis: list[ApiInfo] = []

    per_file_module_doc: dict[str, str] = {}
    per_file_ts_funcs: dict[str, list[str]] = {}
    file_rows: list[dict[str, object]] = []
    dir_counter: dict[str, int] = {}
    ext_counter: dict[str, int] = {}

    for rel in tracked:
        p = root / rel
        if not p.exists():
            continue
        ext = p.suffix.lower() or "<none>"
        ext_counter[ext] = ext_counter.get(ext, 0) + 1
        top = rel.split("/", 1)[0] if "/" in rel else "."
        dir_counter[top] = dir_counter.get(top, 0) + 1

        content = safe_read_text(p) if is_probably_text(p) else None
        size, lines = file_stats(p, content)
        role = infer_file_role(rel, content or "")

        row = {
            "path": rel,
            "ext": ext,
            "size": size,
            "lines": lines,
            "role": role,
            "type": "text" if content is not None else "binary",
            "summary": "",
        }

        if content is not None:
            if ext == ".md":
                h = first_markdown_heading(content)
                row["summary"] = h or first_nonempty_line(content)
            elif ext == ".py":
                funcs, classes, endpoint_items, module_doc = parse_python_file(root, rel)
                python_functions.extend(funcs)
                python_classes.extend(classes)
                apis.extend(endpoint_items)
                per_file_module_doc[rel] = module_doc
                row["summary"] = module_doc or "Python模块（无模块级docstring）"
            elif ext in {".ts", ".tsx", ".js", ".jsx"}:
                tsf = extract_ts_functions(content)
                per_file_ts_funcs[rel] = tsf
                row["summary"] = f"前端/插件脚本，提取到 {len(tsf)} 个函数候选"
            elif ext in {".yml", ".yaml", ".json", ".toml", ".ini", ".cfg", ".conf"}:
                row["summary"] = first_nonempty_line(content)
            else:
                row["summary"] = first_nonempty_line(content)
        else:
            row["summary"] = "二进制或资源文件"

        file_rows.append(row)

    # sort structures
    file_rows.sort(key=lambda x: str(x["path"]))
    python_functions.sort(key=lambda x: (x.file, x.lineno, x.qualname))
    python_classes.sort(key=lambda x: (x.file, x.lineno, x.name))
    apis.sort(key=lambda x: (x.path, x.method, x.file, x.lineno))

    # write API doc
    api_lines = [
        "# API 接口分析",
        "",
        f"- 生成时间: {timestamp}",
        f"- 静态提取接口数量: {len(apis)}",
        "",
        "> 说明：基于 Python AST 静态提取 `@app.get/post/...` 与 `@router.get/post/...` 装饰器。",
        "",
        "| Method | Path | Handler | File | Line | Decorator |",
        "|---|---|---|---|---:|---|",
    ]
    for a in apis:
        api_lines.append(
            f"| `{a.method}` | `{a.path}` | `{a.handler}` | `{a.file}` | {a.lineno} | `{a.decorator}` |"
        )
    write_text(root / "docs" / "analysis" / "API_INTERFACE_ANALYSIS.md", "\n".join(api_lines) + "\n")

    # write Python function catalog
    file_to_funcs: dict[str, list[FunctionInfo]] = {}
    file_to_classes: dict[str, list[ClassInfo]] = {}
    for fn in python_functions:
        file_to_funcs.setdefault(fn.file, []).append(fn)
    for cls in python_classes:
        file_to_classes.setdefault(cls.file, []).append(cls)

    fn_lines = [
        "# Python 函数与类目录",
        "",
        f"- 生成时间: {timestamp}",
        f"- Python 文件数: {len({f.file for f in python_functions} | {c.file for c in python_classes})}",
        f"- 函数/方法总数: {len(python_functions)}",
        f"- 类总数: {len(python_classes)}",
        "",
        "> 说明：该目录覆盖仓库内所有被 git 跟踪的 `.py` 文件（含测试与独立发布器子模块）。",
        "",
    ]

    for py_file in sorted(set(list(file_to_funcs.keys()) + list(file_to_classes.keys()))):
        funcs = file_to_funcs.get(py_file, [])
        classes = file_to_classes.get(py_file, [])
        mod_doc = per_file_module_doc.get(py_file, "")
        fn_lines.append(f"## `{py_file}`")
        fn_lines.append("")
        fn_lines.append(f"- 模块说明: {mod_doc or '无模块级docstring'}")
        fn_lines.append(f"- 类数量: {len(classes)}")
        fn_lines.append(f"- 函数/方法数量: {len(funcs)}")
        fn_lines.append("")
        if classes:
            fn_lines.append("### 类")
            fn_lines.append("")
            for c in classes:
                bases = ", ".join(c.bases) if c.bases else "-"
                doc = c.doc or "-"
                fn_lines.append(
                    f"- `{c.name}` (L{c.lineno}-L{c.end_lineno}) | 基类: `{bases}` | 方法数: {c.method_count} | 说明: {doc}"
                )
            fn_lines.append("")
        if funcs:
            fn_lines.append("### 函数/方法")
            fn_lines.append("")
            for f in funcs:
                deco = ", ".join(f"`{d}`" for d in f.decorators[:6]) if f.decorators else "-"
                kind = "async" if f.is_async else "sync"
                doc = f.doc or "-"
                fn_lines.append(
                    f"- `{f.qualname}{f.signature}` ({kind}, L{f.lineno}-L{f.end_lineno}) | 装饰器: {deco} | 说明: {doc}"
                )
            fn_lines.append("")
    write_text(root / "docs" / "analysis" / "PYTHON_FUNCTION_CATALOG.md", "\n".join(fn_lines) + "\n")

    # write file analysis
    fa_lines = [
        "# 文件级分析",
        "",
        f"- 生成时间: {timestamp}",
        f"- Git 跟踪文件总数: {len(file_rows)}",
        "",
        "> 说明：该清单逐项覆盖所有 git 跟踪文件。文本文件提供摘要，二进制文件标识为资源文件。",
        "",
        "| Path | Type | Role | Ext | Size(bytes) | Lines | Summary |",
        "|---|---|---|---|---:|---:|---|",
    ]
    for r in file_rows:
        path = str(r["path"]).replace("|", "\\|")
        role = str(r["role"]).replace("|", "\\|")
        summary = str(r["summary"]).replace("|", "\\|")
        fa_lines.append(
            f"| `{path}` | {r['type']} | {role} | `{r['ext']}` | {r['size']} | {r['lines']} | {summary} |"
        )
    write_text(root / "docs" / "analysis" / "FILE_ANALYSIS.md", "\n".join(fa_lines) + "\n")

    # summary doc
    top_dirs = sorted(dir_counter.items(), key=lambda x: (-x[1], x[0]))
    exts = sorted(ext_counter.items(), key=lambda x: (-x[1], x[0]))
    largest = sorted(file_rows, key=lambda x: int(x["size"]), reverse=True)[:20]
    api_by_file: dict[str, int] = {}
    for a in apis:
        api_by_file[a.file] = api_by_file.get(a.file, 0) + 1
    top_api_files = sorted(api_by_file.items(), key=lambda x: (-x[1], x[0]))[:20]

    py_file_count = len({f.file for f in python_functions} | {c.file for c in python_classes})
    top_py_by_funcs: dict[str, int] = {}
    for f in python_functions:
        top_py_by_funcs[f.file] = top_py_by_funcs.get(f.file, 0) + 1

    summary_lines = [
        "# 项目深度分析总览",
        "",
        f"- 生成时间: {timestamp}",
        f"- Git 跟踪文件总数: {len(file_rows)}",
        f"- Python 文件数: {py_file_count}",
        f"- Python 类总数: {len(python_classes)}",
        f"- Python 函数/方法总数: {len(python_functions)}",
        f"- 静态提取 API 接口总数: {len(apis)}",
        "",
        "## 架构层次（按目录）",
        "",
    ]
    for d, n in top_dirs:
        summary_lines.append(f"- `{d}`: {n} files")
    summary_lines.extend(["", "## 文件类型分布", ""])
    for ext, n in exts:
        summary_lines.append(f"- `{ext}`: {n}")

    summary_lines.extend(["", "## 体积最大的文件（Top 20）", ""])
    for r in largest:
        summary_lines.append(f"- `{r['path']}`: {r['size']} bytes ({r['role']})")

    summary_lines.extend(["", "## API 集中模块（Top 20）", ""])
    for f, n in top_api_files:
        summary_lines.append(f"- `{f}`: {n} endpoints")

    summary_lines.extend(["", "## 函数最密集模块（Top 20）", ""])
    for f, n in sorted(top_py_by_funcs.items(), key=lambda x: (-x[1], x[0]))[:20]:
        summary_lines.append(f"- `{f}`: {n} functions/methods")

    summary_lines.extend(
        [
            "",
            "## 关键模块说明",
            "",
            "- `Start.py`: 启动入口，负责环境检查、Cookie 任务调度、API 服务线程启动。",
            "- `reply_server.py`: FastAPI 主服务，集中定义多数 HTTP 接口与页面路由。",
            "- `db_manager.py`: 数据库访问层，包含大量 schema/migration/CRUD 与统计逻辑。",
            "- `XianyuAutoAsync.py`: 闲鱼消息处理与自动回复主流程执行器。",
            "- `product_publisher.py`: 商品发布核心流程（登录、填充、上传、发布）实现。",
            "- `bridge_api.py`: Bridge 层 API 聚合，提供跨进程/外部调用的桥接接口。",
            "- `standalone_publisher/` 与 `xianyu-standalone-publisher/`: 抽离后的独立发布能力封装。",
            "",
            "## 文档导航",
            "",
            "- [API 接口分析](./API_INTERFACE_ANALYSIS.md)",
            "- [Python 函数与类目录](./PYTHON_FUNCTION_CATALOG.md)",
            "- [文件级分析](./FILE_ANALYSIS.md)",
            "",
        ]
    )
    write_text(root / "docs" / "analysis" / "PROJECT_ANALYSIS_SUMMARY.md", "\n".join(summary_lines) + "\n")

    # index doc
    index_lines = [
        "# 项目分析文档索引",
        "",
        f"- 生成时间: {timestamp}",
        "",
        "本索引对应“每个接口、每个函数、每个文件”的自动化分析产物：",
        "",
        "1. [项目总览](./PROJECT_ANALYSIS_SUMMARY.md)",
        "2. [API 接口分析](./API_INTERFACE_ANALYSIS.md)",
        "3. [Python 函数与类目录](./PYTHON_FUNCTION_CATALOG.md)",
        "4. [文件级分析](./FILE_ANALYSIS.md)",
        "",
        "如代码变更，执行以下命令可重新生成：",
        "",
        "```bash",
        "python tools/generate_project_analysis.py",
        "```",
        "",
    ]
    write_text(root / "docs" / "analysis" / "ANALYSIS_INDEX.md", "\n".join(index_lines) + "\n")

    # optional machine-readable dump
    machine = {
        "generated_at": timestamp,
        "files": file_rows,
        "api_count": len(apis),
        "function_count": len(python_functions),
        "class_count": len(python_classes),
    }
    write_text(root / "docs" / "analysis" / "analysis_meta.json", json.dumps(machine, ensure_ascii=False, indent=2))


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    build_docs(root)
    print("Analysis docs generated under docs/analysis/")


if __name__ == "__main__":
    main()
