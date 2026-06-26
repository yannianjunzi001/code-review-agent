"""
Agent 核心逻辑 —— 代码审查 Agent

面试要点：
1. Agent = LLM + 工具调用 + 记忆 + 规划
2. 这里使用 LangGraph 的 ReAct Agent 模式：
   - ReAct = Reasoning + Acting
   - Agent 先思考（Thought），再行动（Action），观察结果（Observation），循环执行
3. 与普通 LLM 对话的区别：
   - 普通对话：用户问 → LLM 答（单次推理）
   - Agent：用户给任务 → LLM 规划 → 调用工具 → 获取结果 → 继续推理 → ... → 输出最终结果
"""

import json
import time
from pathlib import Path
from typing import Optional

from langchain_anthropic import ChatAnthropic
from langgraph.prebuilt import create_react_agent

from agent.tools import ALL_TOOLS
from agent.prompts import AGENT_SYSTEM_PROMPT
from report.generator import ReportGenerator


class CodeReviewAgent:
    """
    智能代码审查 Agent

    核心架构：
    ┌──────────────────────────────────┐
    │         CodeReviewAgent          │
    │                                  │
    │  ┌────────┐    ┌──────────────┐  │
    │  │  LLM   │───→│ Agent (ReAct)│  │
    │  │ (大脑) │    │   推理引擎    │  │
    │  └────────┘    └──────┬───────┘  │
    │                       │          │
    │              ┌────────┼────────┐ │
    │              ↓        ↓        ↓ │
    │          ┌──────┐ ┌──────┐ ┌────┐│
    │          │pylint│ │bandit│ │LLM ││
    │          └──────┘ └──────┘ └────┘│
    └──────────────────────────────────┘
    """

    def __init__(
        self,
        api_key: str,
        model: str = "mimo-v2.5-pro",
        base_url: str = "https://api.xiaomimimo.com/anthropic",
        temperature: float = 0.0,
    ):
        """
        初始化 Agent

        Args:
            api_key: MiMo API 密钥（sk-xxx 或 tp-xxx）
            model: 模型名称（默认 mimo-v2.5-pro）
            base_url: MiMo API 地址（Anthropic 兼容协议）
            temperature: 温度参数，0 表示确定性输出（适合代码审查）
        """
        self.llm = ChatAnthropic(
            model=model,
            temperature=temperature,
            api_key=api_key,
            base_url=base_url,
            default_request_timeout=120,   # MiMo 推理模型可能较慢，给足超时时间
            max_tokens=4096,
        )
        self.tools = ALL_TOOLS
        self.agent = self._create_agent()
        self.report_generator = ReportGenerator()

    def _create_agent(self):
        """
        创建 ReAct Agent（基于 LangGraph）

        ReAct 模式的核心：让 LLM 像人一样"想一步做一步"
        - Thought: 我需要分析这段代码的安全性
        - Action: 调用 check_security 工具
        - Observation: 工具返回结果
        - Thought: 我还需要检查代码规范...
        - ...
        - Thought: 所有分析完成
        - Final Answer: 最终审查报告
        """
        return create_react_agent(
            model=self.llm,
            tools=self.tools,
            prompt=self._build_system_prompt(),
        )

    def _build_system_prompt(self) -> str:
        """构建系统提示词"""
        return AGENT_SYSTEM_PROMPT

    def review_code(self, code: str) -> dict:
        """
        审查单段代码

        Args:
            code: Python 代码字符串

        Returns:
            审查结果字典，包含 summary, overall_score, issues, highlights
        """
        start_time = time.time()

        try:
            result = self.agent.invoke({
                "messages": [
                    {"role": "user", "content": f"请审查以下 Python 代码：\n\n```python\n{code}\n```"}
                ]
            })

            elapsed = time.time() - start_time

            # 从 messages 中提取最终回复
            messages = result.get("messages", [])
            output = ""
            tool_calls = []

            for msg in messages:
                # 收集工具调用记录
                if hasattr(msg, "tool_calls") and msg.tool_calls:
                    for tc in msg.tool_calls:
                        tool_calls.append(tc.get("name", "unknown"))
                # 最后一条 AI 消息就是最终回答
                if hasattr(msg, "content") and hasattr(msg, "type") and msg.type == "ai":
                    content = msg.content
                    if content:
                        # Anthropic API 返回的 content 可能是 list（内容块）或 str
                        if isinstance(content, list):
                            output = "".join(
                                block.get("text", "") if isinstance(block, dict) else str(block)
                                for block in content
                            )
                        else:
                            output = str(content)

            parsed = self._parse_output(output)

            return {
                "status": "success",
                "result": parsed,
                "elapsed_seconds": round(elapsed, 2),
                "steps_taken": len(tool_calls),
                "tool_calls": tool_calls,
            }

        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "elapsed_seconds": round(time.time() - start_time, 2),
            }

    def review_file(self, file_path: str) -> dict:
        """
        审查单个文件

        Args:
            file_path: 文件路径

        Returns:
            审查结果字典
        """
        path = Path(file_path)

        if not path.exists():
            return {"status": "error", "error": f"文件不存在: {file_path}"}

        if not path.suffix == ".py":
            return {"status": "error", "error": f"不是 Python 文件: {file_path}"}

        code = path.read_text(encoding="utf-8")
        result = self.review_code(code)
        result["file"] = str(path)
        return result

    def review_directory(self, directory: str) -> dict:
        """
        批量审查目录下所有 Python 文件

        Args:
            directory: 目录路径

        Returns:
            批量审查结果
        """
        path = Path(directory)

        if not path.exists():
            return {"status": "error", "error": f"目录不存在: {directory}"}

        py_files = sorted(path.rglob("*.py"))
        py_files = [f for f in py_files if "__pycache__" not in str(f)]

        if not py_files:
            return {"status": "error", "error": f"目录中没有 Python 文件: {directory}"}

        results = []
        for file_path in py_files:
            print(f"\n{'='*50}")
            print(f"正在审查: {file_path}")
            print(f"{'='*50}")
            result = self.review_file(str(file_path))
            results.append(result)

        # 生成汇总报告
        summary = self.report_generator.generate_batch_summary(results)

        return {
            "status": "success",
            "directory": str(path),
            "total_files": len(py_files),
            "results": results,
            "summary": summary,
        }

    def _parse_output(self, output: str) -> dict:
        """
        解析 Agent 的输出为结构化数据

        Agent 的输出可能是 JSON 字符串，也可能是自由文本。
        这里做兼容处理。
        """
        # 尝试直接解析 JSON
        try:
            # 找到 JSON 块
            if "```json" in output:
                json_str = output.split("```json")[1].split("```")[0].strip()
                return json.loads(json_str)
            elif "```" in output:
                json_str = output.split("```")[1].split("```")[0].strip()
                return json.loads(json_str)
            else:
                # 尝试直接解析整个输出
                return json.loads(output)
        except (json.JSONDecodeError, IndexError):
            # 解析失败，返回原始文本
            return {
                "summary": output[:200],
                "overall_score": 0,
                "issues": [],
                "highlights": [],
                "raw_output": output,
            }

    def generate_report(self, result: dict, format: str = "markdown") -> str:
        """
        生成格式化的审查报告

        Args:
            result: review_code / review_file / review_directory 的返回值
            format: 输出格式，支持 "markdown" 和 "json"

        Returns:
            格式化的报告字符串
        """
        if format == "json":
            return json.dumps(result, ensure_ascii=False, indent=2)
        else:
            return self.report_generator.to_markdown(result)
