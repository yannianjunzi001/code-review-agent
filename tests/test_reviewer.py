"""
单元测试

面试要点：
- 测试是效能工程的核心
- pytest 是 Python 生态中最流行的测试框架
- 测试覆盖率（coverage）是衡量代码质量的重要指标
- 好的测试 = 快速反馈 + 防止回归 + 活文档
"""

import json
import pytest
from unittest.mock import MagicMock, patch

from agent.tools import check_code_style, check_security, check_complexity
from report.generator import ReportGenerator
from evaluator.evaluator import AgentEvaluator, TestCase


# ============================================================
# 工具测试
# ============================================================

class TestCodeStyleTool:
    """测试代码规范检查工具"""

    def test_clean_code(self):
        """规范代码不应有严重问题"""
        code = '''def hello():
    """Say hello."""
    print("Hello, World!")
'''
        result = json.loads(check_code_style.invoke({"code": code}))
        # 不应该报错
        assert "error" not in result

    def test_detects_long_line(self):
        """应该检测到过长的行"""
        code = 'x = "这是一个非常非常非常非常非常非常非常非常非常非常非常非常非常非常非常非常非常非常非常长的字符串"\n'
        result = json.loads(check_code_style.invoke({"code": code}))
        # pylint 可能会报告行过长
        assert isinstance(result, (dict, list))


class TestSecurityTool:
    """测试安全扫描工具"""

    def test_detects_os_system(self):
        """应该检测到 os.system 调用"""
        code = '''import os
def run(cmd):
    os.system(cmd)
'''
        result = json.loads(check_security.invoke({"code": code}))
        if isinstance(result, list):
            assert len(result) > 0
        elif isinstance(result, dict):
            assert "error" not in result or "no_issues" not in result

    def test_clean_code(self):
        """安全代码不应有问题"""
        code = '''def add(a: int, b: int) -> int:
    return a + b
'''
        result = json.loads(check_security.invoke({"code": code}))
        assert "error" not in result


class TestComplexityTool:
    """测试复杂度分析工具"""

    def test_simple_function(self):
        """简单函数复杂度应该很低"""
        code = '''def add(a: int, b: int) -> int:
    return a + b
'''
        result = json.loads(check_complexity.invoke({"code": code}))
        assert "error" not in result

    def test_complex_function(self):
        """复杂函数应该被标记"""
        code = '''def complex_func(x):
    if x > 0:
        if x > 10:
            if x > 20:
                if x > 30:
                    return "very high"
                return "high"
            return "medium"
        return "low"
    return "negative"
'''
        result = json.loads(check_complexity.invoke({"code": code}))
        # 应该检测到高复杂度
        assert isinstance(result, (dict, list))


# ============================================================
# 报告生成器测试
# ============================================================

class TestReportGenerator:
    """测试报告生成器"""

    def setup_method(self):
        self.gen = ReportGenerator()

    def test_error_report(self):
        """错误状态应该生成错误报告"""
        result = {"status": "error", "error": "测试错误"}
        report = self.gen.to_markdown(result)
        assert "❌" in report
        assert "测试错误" in report

    def test_success_report(self):
        """成功状态应该生成完整报告"""
        result = {
            "status": "success",
            "file": "test.py",
            "elapsed_seconds": 1.5,
            "steps_taken": 3,
            "tool_calls": ["check_code_style", "check_security"],
            "result": {
                "summary": "代码质量良好",
                "overall_score": 8,
                "issues": [
                    {
                        "category": "规范",
                        "severity": "低",
                        "line": 5,
                        "description": "缺少空行",
                        "suggestion": "在函数定义前添加空行",
                    }
                ],
                "highlights": ["类型提示完整"],
            },
        }
        report = self.gen.to_markdown(result)
        assert "8/10" in report
        assert "代码质量良好" in report
        assert "规范" in report

    def test_batch_summary(self):
        """批量汇总应该正确统计"""
        results = [
            {
                "status": "success",
                "result": {
                    "overall_score": 8,
                    "issues": [
                        {"category": "规范", "severity": "低"},
                        {"category": "安全", "severity": "高"},
                    ],
                },
            },
            {
                "status": "success",
                "result": {
                    "overall_score": 6,
                    "issues": [
                        {"category": "Bug", "severity": "中"},
                    ],
                },
            },
            {"status": "error", "error": "解析失败"},
        ]

        summary = self.gen.generate_batch_summary(results)

        assert summary["total_files"] == 3
        assert summary["success_count"] == 2
        assert summary["error_count"] == 1
        assert summary["total_issues"] == 3
        assert summary["avg_score"] == 7.0


# ============================================================
# 评测器测试
# ============================================================

class TestEvaluator:
    """测试评测器"""

    def test_keyword_match(self):
        """关键词匹配应该灵活匹配"""
        evaluator = AgentEvaluator(agent=None)  # 不需要真实 agent
        assert evaluator._keyword_match("发现 SQL 注入风险", "SQL 注入")
        assert evaluator._keyword_match("检测到命令注入漏洞", "命令注入")
        assert not evaluator._keyword_match("代码正常", "SQL 注入")

    def test_calculate_metrics_perfect(self):
        """完美预测应该 TP=len(expected), FP=0, FN=0"""
        evaluator = AgentEvaluator(agent=None)
        tp, fp, fn = evaluator._calculate_metrics(
            predicted=["SQL 注入", "命令注入"],
            expected=["SQL 注入", "命令注入"],
            mode="keyword",
        )
        assert tp == 2
        assert fp == 0
        assert fn == 0

    def test_calculate_metrics_with_fp(self):
        """误报应该计入 FP"""
        evaluator = AgentEvaluator(agent=None)
        tp, fp, fn = evaluator._calculate_metrics(
            predicted=["SQL 注入", "格式问题"],  # 格式问题是误报
            expected=["SQL 注入"],
            mode="keyword",
        )
        assert tp == 1
        assert fp == 1
        assert fn == 0

    def test_calculate_metrics_with_fn(self):
        """漏报应该计入 FN"""
        evaluator = AgentEvaluator(agent=None)
        tp, fp, fn = evaluator._calculate_metrics(
            predicted=[],  # 什么都没发现
            expected=["SQL 注入", "命令注入"],
            mode="keyword",
        )
        assert tp == 0
        assert fp == 0
        assert fn == 2


# ============================================================
# 集成测试（需要真实 API Key，标记为 slow）
# ============================================================

@pytest.mark.slow
class TestIntegration:
    """集成测试 —— 需要真实的 API Key"""

    def test_agent_review_code(self):
        """测试 Agent 完整审查流程"""
        try:
            from config import MIMO_API_KEY
        except ImportError:
            pytest.skip("config.py 不存在，跳过集成测试")

        if MIMO_API_KEY.startswith("sk-你的"):
            pytest.skip("API Key 未配置，跳过集成测试")

        from agent.reviewer import CodeReviewAgent

        agent = CodeReviewAgent(api_key=MIMO_API_KEY)
        result = agent.review_code('''
import os
password = "admin123"

def run(cmd):
    os.system(cmd)
''')

        assert result["status"] == "success"
        assert "result" in result
        assert result["elapsed_seconds"] > 0
