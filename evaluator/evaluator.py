"""
Agent 评测模块

面试要点：
- 算法评测是效能工程的核心能力之一
- 评测指标：精确率（Precision）、召回率（Recall）、F1 分数
- 评测方法：准备标注数据（ground truth），对比 Agent 输出
- 这个模块可以写进简历，展示你懂评测方法论
"""

import json
import time
from typing import Optional
from dataclasses import dataclass, field


@dataclass
class TestCase:
    """评测用例"""
    code: str                               # 输入代码
    expected_issues: list[str]              # 期望发现的问题描述
    expected_categories: list[str] = field(default_factory=list)  # 期望的问题类别
    description: str = ""                   # 用例描述


@dataclass
class EvalResult:
    """单个用例的评测结果"""
    test_case: TestCase
    predicted_issues: list[str]             # Agent 实际发现的问题
    true_positives: int = 0                 # 正确发现的问题数
    false_positives: int = 0                # 误报数
    false_negatives: int = 0                # 漏报数
    latency: float = 0.0                    # 审查耗时


class AgentEvaluator:
    """
    Agent 评测器

    评测流程：
    1. 准备标注数据（人工标注哪些代码有问题、有什么问题）
    2. 运行 Agent 审查
    3. 对比 Agent 输出和标注数据
    4. 计算精确率、召回率、F1

    指标含义：
    - Precision（精确率）= TP / (TP + FP)  → Agent 报告的问题中，有多少是真的问题
    - Recall（召回率）= TP / (TP + FN)     → 所有真正的问题中，Agent 发现了多少
    - F1 = 2 * P * R / (P + R)             → P 和 R 的调和平均，综合指标
    """

    def __init__(self, agent):
        """
        Args:
            agent: CodeReviewAgent 实例
        """
        self.agent = agent
        self.results: list[EvalResult] = []

    def evaluate(self, test_cases: list[TestCase], match_mode: str = "keyword") -> dict:
        """
        运行评测

        Args:
            test_cases: 评测用例列表
            match_mode: 匹配模式
                - "keyword": 关键词匹配（简单但不够精确）
                - "exact": 精确匹配（严格）

        Returns:
            评测结果汇总
        """
        self.results = []

        for i, case in enumerate(test_cases):
            print(f"\n[{i+1}/{len(test_cases)}] 评测用例: {case.description or '未命名'}")

            start_time = time.time()
            result = self.agent.review_code(case.code)
            latency = time.time() - start_time

            # 提取 Agent 发现的问题
            predicted = []
            if result.get("status") == "success":
                issues = result.get("result", {}).get("issues", [])
                predicted = [issue.get("description", "") for issue in issues]

            # 计算 TP, FP, FN
            tp, fp, fn = self._calculate_metrics(
                predicted, case.expected_issues, match_mode
            )

            eval_result = EvalResult(
                test_case=case,
                predicted_issues=predicted,
                true_positives=tp,
                false_positives=fp,
                false_negatives=fn,
                latency=round(latency, 2),
            )
            self.results.append(eval_result)

            print(f"  预测: {len(predicted)} 个问题 | 期望: {len(case.expected_issues)} 个问题")
            print(f"  TP={tp}, FP={fp}, FN={fn}")

        return self._generate_report()

    def _calculate_metrics(
        self, predicted: list[str], expected: list[str], mode: str
    ) -> tuple[int, int, int]:
        """
        计算 TP, FP, FN

        Args:
            predicted: Agent 发现的问题列表
            expected: 期望发现的问题列表
            mode: 匹配模式

        Returns:
            (true_positives, false_positives, false_negatives)
        """
        matched_expected = set()
        tp = 0

        for pred in predicted:
            found = False
            for j, exp in enumerate(expected):
                if j in matched_expected:
                    continue

                if mode == "keyword":
                    # 关键词匹配：预测中包含期望的关键词
                    if self._keyword_match(pred, exp):
                        matched_expected.add(j)
                        tp += 1
                        found = True
                        break
                else:
                    # 精确匹配
                    if pred.strip().lower() == exp.strip().lower():
                        matched_expected.add(j)
                        tp += 1
                        found = True
                        break

        fp = len(predicted) - tp    # 误报
        fn = len(expected) - tp     # 漏报

        return tp, fp, fn

    def _keyword_match(self, predicted: str, expected: str) -> bool:
        """
        关键词匹配

        将期望文本拆分为关键词，检查预测中是否包含足够多的关键词。
        这种方式更灵活，能容忍 Agent 输出的不同表述。
        """
        # 提取关键词（去掉常见停用词）
        stop_words = {"的", "了", "是", "在", "有", "和", "与", "或", "不", "要", "会", "能"}

        expected_words = set(
            w for w in expected.replace("，", " ").replace("。", " ").split() if w not in stop_words
        )
        predicted_text = predicted.lower()

        if not expected_words:
            return False

        # 至少匹配 50% 的关键词
        matches = sum(1 for w in expected_words if w.lower() in predicted_text)
        return matches / len(expected_words) >= 0.5

    def _generate_report(self) -> dict:
        """生成评测报告"""
        if not self.results:
            return {"error": "没有评测结果"}

        total_tp = sum(r.true_positives for r in self.results)
        total_fp = sum(r.false_positives for r in self.results)
        total_fn = sum(r.false_negatives for r in self.results)

        precision = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0
        recall = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

        avg_latency = sum(r.latency for r in self.results) / len(self.results)

        return {
            "total_cases": len(self.results),
            "total_tp": total_tp,
            "total_fp": total_fp,
            "total_fn": total_fn,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
            "avg_latency_seconds": round(avg_latency, 2),
            "details": [
                {
                    "description": r.test_case.description,
                    "expected_count": len(r.test_case.expected_issues),
                    "predicted_count": len(r.predicted_issues),
                    "tp": r.true_positives,
                    "fp": r.false_positives,
                    "fn": r.false_negatives,
                    "latency": r.latency,
                }
                for r in self.results
            ],
        }

    def print_report(self):
        """打印评测报告到控制台"""
        report = self._generate_report()

        print("\n" + "=" * 60)
        print("📊 Agent 评测报告")
        print("=" * 60)
        print(f"评测用例数: {report['total_cases']}")
        print(f"正确发现 (TP): {report['total_tp']}")
        print(f"误报 (FP): {report['total_fp']}")
        print(f"漏报 (FN): {report['total_fn']}")
        print("-" * 60)
        print(f"精确率 (Precision): {report['precision']:.2%}")
        print(f"召回率 (Recall):    {report['recall']:.2%}")
        print(f"F1 分数:            {report['f1_score']:.2%}")
        print(f"平均耗时:            {report['avg_latency_seconds']}s")
        print("=" * 60)

        return report
