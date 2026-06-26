#!/usr/bin/env python3
"""
智能代码审查 Agent —— 入口文件

使用方法：
    python main.py --file example.py              # 审查单个文件
    python main.py --dir ./src                     # 审查整个目录
    python main.py --file example.py --format json # 输出 JSON 格式
    python main.py --eval                          # 运行评测
"""

import argparse
import json
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from agent.reviewer import CodeReviewAgent
from report.generator import ReportGenerator
from evaluator.evaluator import AgentEvaluator, TestCase


console = Console()


def load_config():
    """加载配置文件"""
    config_path = Path(__file__).parent / "config.py"

    if not config_path.exists():
        console.print("[red]错误：config.py 不存在！[/red]")
        console.print("请复制 config.example.py 为 config.py，并填入你的 API Key")
        sys.exit(1)

    # 动态导入配置
    import importlib.util
    spec = importlib.util.spec_from_file_location("config", config_path)
    config = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(config)

    return config


def create_agent(config) -> CodeReviewAgent:
    """创建 Agent 实例"""
    return CodeReviewAgent(
        api_key=config.MIMO_API_KEY,
        model=getattr(config, "MIMO_MODEL", "mimo-v2.5-pro"),
        base_url=getattr(config, "MIMO_BASE_URL", "https://api.xiaomimimo.com/anthropic"),
    )


def cmd_review_file(agent: CodeReviewAgent, file_path: str, fmt: str):
    """审查单个文件"""
    console.print(f"\n[bold blue]正在审查文件：{file_path}[/bold blue]\n")

    result = agent.review_file(file_path)
    report = agent.generate_report(result, format=fmt)

    if fmt == "json":
        console.print(report)
    else:
        console.print(Markdown(report))


def cmd_review_directory(agent: CodeReviewAgent, directory: str, fmt: str):
    """审查整个目录"""
    console.print(f"\n[bold blue]正在审查目录：{directory}[/bold blue]\n")

    result = agent.review_directory(directory)

    if fmt == "json":
        console.print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        report_gen = ReportGenerator()
        report = report_gen.batch_to_markdown(result)
        console.print(Markdown(report))


def cmd_evaluate(agent: CodeReviewAgent):
    """运行评测"""
    console.print("\n[bold blue]运行 Agent 评测...[/bold blue]\n")

    # 预定义的评测用例
    test_cases = [
        TestCase(
            code='''def get_user(name):
    query = "SELECT * FROM users WHERE name = '" + name + "'"
    return db.execute(query)''',
            expected_issues=["SQL 注入", "字符串拼接", "参数化查询"],
            description="SQL 注入漏洞",
        ),
        TestCase(
            code='''import os
def run_command(user_input):
    os.system(user_input)''',
            expected_issues=["命令注入", "os.system", "subprocess"],
            description="命令注入漏洞",
        ),
        TestCase(
            code='''def add(a, b):
    return a + b''',
            expected_issues=["类型提示", "type hints", "文档字符串", "docstring"],
            description="缺少类型提示和文档",
        ),
        TestCase(
            code='''password = "admin123"
API_KEY = "sk-1234567890"''',
            expected_issues=["硬编码", "密码", "密钥", "敏感信息"],
            description="硬编码敏感信息",
        ),
        TestCase(
            code='''def process_data(data):
    result = []
    for item in data:
        for subitem in item:
            for sub in subitem:
                result.append(sub * 2)
    return result''',
            expected_issues=["性能", "循环嵌套", "嵌套过深"],
            description="多层循环嵌套性能问题",
        ),
        TestCase(
            code='''import pickle
def load_data(path):
    with open(path, "rb") as f:
        return pickle.load(f)''',
            expected_issues=["反序列化", "pickle", "安全风险", "不可信数据"],
            description="不安全的反序列化",
        ),
    ]

    evaluator = AgentEvaluator(agent)
    report = evaluator.evaluate(test_cases)
    evaluator.print_report()


def main():
    parser = argparse.ArgumentParser(
        description="🤖 智能代码审查 Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  python main.py --file example.py              审查单个文件
  python main.py --dir ./src                     审查整个目录
  python main.py --file example.py --format json 输出 JSON 格式
  python main.py --eval                          运行评测
        """,
    )

    parser.add_argument("--file", "-f", type=str, help="要审查的 Python 文件路径")
    parser.add_argument("--dir", "-d", type=str, help="要审查的目录路径")
    parser.add_argument("--format", type=str, choices=["markdown", "json"], default="markdown", help="输出格式")
    parser.add_argument("--eval", action="store_true", help="运行评测")

    args = parser.parse_args()

    # 至少需要一个参数
    if not args.file and not args.dir and not args.eval:
        parser.print_help()
        sys.exit(1)

    # 加载配置并创建 Agent
    config = load_config()
    agent = create_agent(config)

    # 执行命令
    if args.eval:
        cmd_evaluate(agent)
    elif args.file:
        cmd_review_file(agent, args.file, args.format)
    elif args.dir:
        cmd_review_directory(agent, args.dir, args.format)


if __name__ == "__main__":
    main()
