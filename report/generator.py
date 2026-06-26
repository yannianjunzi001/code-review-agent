"""
报告生成器

将 Agent 的审查结果转换为人类可读的格式（Markdown / JSON）
"""

import json
from datetime import datetime
from typing import Optional


class ReportGenerator:
    """代码审查报告生成器"""

    def to_markdown(self, result: dict) -> str:
        """
        将审查结果转换为 Markdown 格式

        Args:
            result: Agent 的审查结果

        Returns:
            Markdown 格式的报告
        """
        if result.get("status") == "error":
            return f"# ❌ 审查失败\n\n错误信息：{result.get('error', '未知错误')}"

        review = result.get("result", {})
        lines = []

        # 标题
        lines.append("# 📋 代码审查报告")
        lines.append("")

        # 元信息
        file_info = result.get("file", "未知文件")
        elapsed = result.get("elapsed_seconds", 0)
        steps = result.get("steps_taken", 0)
        tool_calls = result.get("tool_calls", [])

        lines.append(f"| 项目 | 值 |")
        lines.append(f"|------|-----|")
        lines.append(f"| 审查文件 | `{file_info}` |")
        lines.append(f"| 审查耗时 | {elapsed}s |")
        lines.append(f"| 推理步数 | {steps} |")
        lines.append(f"| 调用工具 | {', '.join(tool_calls) if tool_calls else '无'} |")
        lines.append("")

        # 总结
        summary = review.get("summary", "无总结")
        score = review.get("overall_score", "N/A")
        lines.append(f"## 📊 总体评分：{score}/10")
        lines.append("")
        lines.append(f"> {summary}")
        lines.append("")

        # 问题列表
        issues = review.get("issues", [])
        if issues:
            lines.append(f"## 🔍 发现 {len(issues)} 个问题")
            lines.append("")
            lines.append("| # | 类别 | 严重度 | 行号 | 问题描述 | 修改建议 |")
            lines.append("|---|------|--------|------|----------|----------|")

            for i, issue in enumerate(issues, 1):
                category = issue.get("category", "未知")
                severity = issue.get("severity", "未知")
                line_num = issue.get("line", "-")
                desc = issue.get("description", "无描述")
                suggestion = issue.get("suggestion", "无建议")

                severity_icon = {"高": "🔴", "中": "🟡", "低": "🟢"}.get(severity, "⚪")

                lines.append(
                    f"| {i} | {category} | {severity_icon} {severity} | {line_num} | {desc} | {suggestion} |"
                )
            lines.append("")
        else:
            lines.append("## ✅ 未发现问题")
            lines.append("")

        # 亮点
        highlights = review.get("highlights", [])
        if highlights:
            lines.append("## ✨ 代码亮点")
            lines.append("")
            for h in highlights:
                lines.append(f"- {h}")
            lines.append("")

        # 页脚
        lines.append("---")
        lines.append(f"*报告生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")

        return "\n".join(lines)

    def generate_batch_summary(self, results: list) -> dict:
        """
        生成批量审查的汇总统计

        Args:
            results: 多个文件审查结果的列表

        Returns:
            汇总统计字典
        """
        total_files = len(results)
        success_count = sum(1 for r in results if r.get("status") == "success")
        error_count = total_files - success_count

        all_issues = []
        total_score = 0
        scored_count = 0

        for r in results:
            if r.get("status") == "success":
                review = r.get("result", {})
                issues = review.get("issues", [])
                all_issues.extend(issues)

                score = review.get("overall_score")
                if isinstance(score, (int, float)):
                    total_score += score
                    scored_count += 1

        # 按类别统计
        category_count = {}
        severity_count = {"高": 0, "中": 0, "低": 0}

        for issue in all_issues:
            cat = issue.get("category", "未知")
            sev = issue.get("severity", "未知")
            category_count[cat] = category_count.get(cat, 0) + 1
            if sev in severity_count:
                severity_count[sev] += 1

        return {
            "total_files": total_files,
            "success_count": success_count,
            "error_count": error_count,
            "total_issues": len(all_issues),
            "avg_score": round(total_score / scored_count, 1) if scored_count else 0,
            "issues_by_category": category_count,
            "issues_by_severity": severity_count,
        }

    def batch_to_markdown(self, batch_result: dict) -> str:
        """
        将批量审查结果转换为 Markdown 格式

        Args:
            batch_result: review_directory 的返回值

        Returns:
            Markdown 格式的汇总报告
        """
        lines = []
        lines.append("# 📋 批量代码审查报告")
        lines.append("")

        summary = batch_result.get("summary", {})
        directory = batch_result.get("directory", "未知目录")

        lines.append(f"**审查目录**：`{directory}`")
        lines.append(f"**审查时间**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")

        # 汇总统计
        lines.append("## 📊 汇总统计")
        lines.append("")
        lines.append(f"| 指标 | 值 |")
        lines.append(f"|------|-----|")
        lines.append(f"| 审查文件数 | {summary.get('total_files', 0)} |")
        lines.append(f"| 成功 | {summary.get('success_count', 0)} |")
        lines.append(f"| 失败 | {summary.get('error_count', 0)} |")
        lines.append(f"| 问题总数 | {summary.get('total_issues', 0)} |")
        lines.append(f"| 平均评分 | {summary.get('avg_score', 0)}/10 |")
        lines.append("")

        # 按类别统计
        cat_stats = summary.get("issues_by_category", {})
        if cat_stats:
            lines.append("### 问题分类")
            lines.append("")
            for cat, count in sorted(cat_stats.items(), key=lambda x: -x[1]):
                lines.append(f"- **{cat}**：{count} 个")
            lines.append("")

        # 按严重度统计
        sev_stats = summary.get("issues_by_severity", {})
        if sev_stats:
            lines.append("### 严重度分布")
            lines.append("")
            for sev, icon in [("高", "🔴"), ("中", "🟡"), ("低", "🟢")]:
                count = sev_stats.get(sev, 0)
                lines.append(f"- {icon} **{sev}**：{count} 个")
            lines.append("")

        # 各文件详情
        results = batch_result.get("results", [])
        if results:
            lines.append("## 📁 各文件审查结果")
            lines.append("")
            for r in results:
                file_path = r.get("file", "未知")
                status = r.get("status", "未知")
                if status == "success":
                    review = r.get("result", {})
                    score = review.get("overall_score", "N/A")
                    issue_count = len(review.get("issues", []))
                    lines.append(f"- `{file_path}` — 评分 {score}/10，{issue_count} 个问题")
                else:
                    error = r.get("error", "未知错误")
                    lines.append(f"- `{file_path}` — ❌ {error}")
            lines.append("")

        return "\n".join(lines)
