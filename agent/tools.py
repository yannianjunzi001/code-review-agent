"""
Agent 工具定义

面试要点：
- 工具是 Agent 的"手脚"，让 LLM 能与外部世界交互
- 每个工具需要：清晰的名称、描述、输入输出格式
- 工具设计原则：单一职责、错误处理、结果格式化
"""

import json
import os
import subprocess
import tempfile
from pathlib import Path
from langchain.tools import tool


# ============================================================
# 工具 1：代码规范检查（调用 pylint）
# ============================================================

@tool
def check_code_style(code: str) -> str:
    """检查 Python 代码的 PEP 8 规范问题。

    使用 pylint 对代码进行规范检查，返回规范问题列表。
    输入：Python 代码字符串
    输出：JSON 格式的规范问题列表
    """
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as f:
        f.write(code)
        temp_path = f.name

    try:
        result = subprocess.run(
            [
                "pylint",
                temp_path,
                "--disable=C,R",          # 只关注 Convention 和 Warning
                "--output-format=json",
                "--msg-template={line}:{column}: {msg_id} ({symbol}) {msg}",
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )

        # pylint 返回码：0=无问题，非0=有问题或出错
        if result.stdout.strip():
            try:
                issues = json.loads(result.stdout)
                return json.dumps(
                    [{"line": i.get("line", 0), "message": i.get("message", ""), "type": i.get("type", "")} for i in issues],
                    ensure_ascii=False,
                )
            except json.JSONDecodeError:
                return json.dumps({"raw_output": result.stdout[:500]})

        return json.dumps({"status": "no_issues", "message": "未发现规范问题"})

    except FileNotFoundError:
        return json.dumps({"error": "pylint 未安装，请运行: pip install pylint"})
    except subprocess.TimeoutExpired:
        return json.dumps({"error": "pylint 执行超时"})
    finally:
        os.unlink(temp_path)


# ============================================================
# 工具 2：安全扫描（调用 bandit）
# ============================================================

@tool
def check_security(code: str) -> str:
    """检查 Python 代码的安全风险。

    使用 bandit 对代码进行安全扫描，发现潜在的安全漏洞。
    输入：Python 代码字符串
    输出：JSON 格式的安全问题列表
    """
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as f:
        f.write(code)
        temp_path = f.name

    try:
        result = subprocess.run(
            ["bandit", temp_path, "-f", "json", "-q"],
            capture_output=True,
            text=True,
            timeout=30,
        )

        if result.stdout.strip():
            try:
                data = json.loads(result.stdout)
                issues = data.get("results", [])
                return json.dumps(
                    [
                        {
                            "line": i.get("line_number", 0),
                            "severity": i.get("issue_severity", ""),
                            "confidence": i.get("issue_confidence", ""),
                            "message": i.get("issue_text", ""),
                            "test_id": i.get("test_id", ""),
                        }
                        for i in issues
                    ],
                    ensure_ascii=False,
                )
            except json.JSONDecodeError:
                return json.dumps({"raw_output": result.stdout[:500]})

        return json.dumps({"status": "no_issues", "message": "未发现安全问题"})

    except FileNotFoundError:
        return json.dumps({"error": "bandit 未安装，请运行: pip install bandit"})
    except subprocess.TimeoutExpired:
        return json.dumps({"error": "bandit 执行超时"})
    finally:
        os.unlink(temp_path)


# ============================================================
# 工具 3：代码复杂度分析（调用 radon）
# ============================================================

@tool
def check_complexity(code: str) -> str:
    """分析 Python 代码的复杂度。

    使用 radon 计算代码的圈复杂度，发现过于复杂的函数。
    圈复杂度 > 10 的函数建议重构。
    输入：Python 代码字符串
    输出：JSON 格式的复杂度分析结果
    """
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as f:
        f.write(code)
        temp_path = f.name

    try:
        result = subprocess.run(
            ["radon", "cc", temp_path, "-j", "-n", "C"],  # -n C: 只显示复杂度 >= C 的
            capture_output=True,
            text=True,
            timeout=30,
        )

        if result.stdout.strip():
            try:
                data = json.loads(result.stdout)
                file_results = data.get(temp_path, [])
                return json.dumps(
                    [
                        {
                            "name": item.get("name", ""),
                            "type": item.get("type", ""),
                            "complexity": item.get("complexity", 0),
                            "rank": item.get("rank", ""),
                            "line": item.get("lineno", 0),
                        }
                        for item in file_results
                    ],
                    ensure_ascii=False,
                )
            except json.JSONDecodeError:
                return json.dumps({"raw_output": result.stdout[:500]})

        return json.dumps({"status": "no_issues", "message": "所有函数复杂度均在合理范围内"})

    except FileNotFoundError:
        return json.dumps({"error": "radon 未安装，请运行: pip install radon"})
    except subprocess.TimeoutExpired:
        return json.dumps({"error": "radon 执行超时"})
    finally:
        os.unlink(temp_path)


# ============================================================
# 工具 4：文件读取（让 Agent 能读取代码文件）
# ============================================================

@tool
def read_code_file(file_path: str) -> str:
    """读取指定路径的 Python 代码文件内容。

    输入：文件的绝对路径或相对路径
    输出：文件内容，或错误信息
    """
    path = Path(file_path)

    if not path.exists():
        return json.dumps({"error": f"文件不存在: {file_path}"})

    if not path.suffix == ".py":
        return json.dumps({"error": f"不是 Python 文件: {file_path}"})

    try:
        content = path.read_text(encoding="utf-8")
        return json.dumps({
            "file": str(path),
            "lines": len(content.splitlines()),
            "content": content,
        }, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": f"读取文件失败: {str(e)}"})


# ============================================================
# 工具 5：目录遍历（批量审查时列出所有 .py 文件）
# ============================================================

@tool
def list_python_files(directory: str) -> str:
    """列出指定目录下所有 Python 文件。

    输入：目录路径
    输出：Python 文件列表
    """
    path = Path(directory)

    if not path.exists():
        return json.dumps({"error": f"目录不存在: {directory}"})

    if not path.is_dir():
        return json.dumps({"error": f"不是目录: {directory}"})

    py_files = sorted(str(f) for f in path.rglob("*.py") if "__pycache__" not in str(f))

    return json.dumps({
        "directory": str(path),
        "count": len(py_files),
        "files": py_files,
    }, ensure_ascii=False)


# ============================================================
# 工具列表（供 Agent 注册使用）
# ============================================================

ALL_TOOLS = [
    check_code_style,
    check_security,
    check_complexity,
    read_code_file,
    list_python_files,
]
