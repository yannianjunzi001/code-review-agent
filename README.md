# 🤖 智能代码审查 Agent（Code Review Agent）

基于 LangChain 框架的 AI Agent，能够自主分析 Python 代码，从多个维度进行审查并输出结构化报告。

## ✨ 核心特性

- **多维度审查**：代码规范、安全风险、性能问题、潜在 Bug
- **自主工具调度**：Agent 自主决定调用哪些工具、按什么顺序执行
- **结构化报告**：输出 JSON/Markdown 格式的审查报告
- **批量审查**：支持对整个目录的 `.py` 文件进行批量审查
- **自动化评测**：内置评测模块，用精确率/召回率量化审查质量
- **CI 集成**：GitHub Actions 自动运行测试和代码检查

## 🏗️ 项目架构

```
用户输入代码
    ↓
┌─────────────────────────────────┐
│         Agent（大脑）            │
│   理解任务 → 拆解步骤 → 决策     │
└─────────┬───────────────────────┘
          ↓
┌─────────────────────────────────┐
│         工具调度层               │
│  ┌──────┐ ┌──────┐ ┌──────┐    │
│  │pylint│ │bandit│ │radon │    │
│  │规范  │ │安全  │ │复杂度│    │
│  └──────┘ └──────┘ └──────┘    │
│  ┌──────┐ ┌──────────────┐     │
│  │ LLM  │ │ 文件读取工具  │     │
│  │语义  │ │ 获取代码内容  │     │
│  └──────┘ └──────────────┘     │
└─────────┬───────────────────────┘
          ↓
┌─────────────────────────────────┐
│       结果汇总 + 报告生成        │
│     JSON / Markdown 输出         │
└─────────────────────────────────┘
```

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

复制配置模板：
```bash
cp config.example.py config.py
```

编辑 `config.py`，填入你的 MiMo API Key：

```python
# 按量付费
MIMO_API_KEY = "sk-你的key"              # 替换为你的 API Key
MIMO_BASE_URL = "https://api.xiaomimimo.com/anthropic"
MIMO_MODEL = "mimo-v2.5-pro"

# 或者 Token Plan（订阅制）
# MIMO_API_KEY = "tp-你的key"
# MIMO_BASE_URL = "https://token-plan-cn.xiaomimimo.com/anthropic"
```

> API Key 获取：前往 [api.xiaomimimo.com](https://api.xiaomimimo.com) 创建

### 3. 运行审查

```bash
# 审查单个文件
python main.py --file example.py

# 审查整个目录
python main.py --dir ./src

# 输出 JSON 格式
python main.py --file example.py --format json

# 输出 Markdown 格式
python main.py --file example.py --format markdown
```

### 4. 运行测试

```bash
pytest tests/ -v
```

## 📁 项目结构

```
code-review-agent/
├── main.py                # 入口文件
├── config.py              # 配置文件（API Key 等）
├── config.example.py      # 配置模板
├── requirements.txt       # Python 依赖
├── README.md              # 项目说明
├── agent/
│   ├── __init__.py
│   ├── reviewer.py        # Agent 核心逻辑
│   ├── tools.py           # 工具定义（代码分析、文件读取）
│   └── prompts.py         # Prompt 模板
├── report/
│   ├── __init__.py
│   └── generator.py       # 报告生成器
├── evaluator/
│   ├── __init__.py
│   └── evaluator.py       # 评测模块
├── tests/
│   ├── __init__.py
│   └── test_reviewer.py   # 单元测试
└── .github/
    └── workflows/
        └── test.yml       # GitHub Actions CI
```

## 🔧 技术栈

- **Python 3.10+**
- **LangChain**：Agent 框架
- **小米 MiMo API**：大语言模型（Anthropic 兼容协议）
- **pylint**：代码规范检查
- **bandit**：安全扫描
- **radon**：代码复杂度分析
- **pytest**：单元测试
- **GitHub Actions**：CI/CD

## 📊 评测指标

| 指标 | 说明 |
|------|------|
| Precision（精确率） | 报告的问题中，真正是问题的比例 |
| Recall（召回率） | 所有真正的问题中，被发现的比例 |
| F1 Score | 精确率和召回率的调和平均 |
| Avg Latency | 平均审查耗时 |

## 🎯 Agent vs 普通 LLM 对话

| 特性 | 普通 LLM 对话 | Agent |
|------|---------------|-------|
| 输入 | 用户提问 | 用户给代码 |
| 处理 | 单次推理 | 自主规划 → 多步执行 |
| 工具 | 无 | 调用 pylint/bandit/radon/LLM |
| 输出 | 自由文本 | 结构化审查报告 |
| 错误处理 | 无 | 检测工具异常，自动降级 |

## 📝 面试话术

> "我独立开发了一个智能代码审查 Agent。它使用 LangChain 框架，接入大语言模型，能够自动对 Python 代码进行多维度审查。
>
> Agent 接收代码后，会自主分析需要检查哪些维度，然后依次调用 pylint 检查规范、bandit 扫描安全风险、radon 分析复杂度，最后用 LLM 进行语义层面的深度审查。所有结果汇总后生成结构化报告。
>
> 开发过程中的关键收获：
> 1. Prompt 工程——通过优化角色定义和输出格式要求，审查质量显著提升
> 2. 工具设计——让 Agent 主动获取信息，而不是被动接收
> 3. 评测体系——用精确率、召回率量化 Agent 质量，建立了 CI 流水线"

## License

MIT
