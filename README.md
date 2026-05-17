# 🚀 CodeIndex-Pro

<div align="center">

**Lightweight AI Coding Assistant Code Pre-Indexing Engine**

**轻量级AI编码助手代码预索引引擎**

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-None-brightgreen)](pyproject.toml)
[![Code Style](https://img.shields.io/badge/Code%20Style-Black-black)](https://github.com/psf/black)

[English](#english) | [简体中文](#简体中文) | [繁體中文](#繁體中文)

</div>

---

<a name="english"></a>
## 🇺🇸 English

### 🎉 Project Introduction

**CodeIndex-Pro** is a lightweight, zero-dependency Python implementation that builds pre-indexed code knowledge graphs for AI coding assistants (Claude Code, Cursor, Windsurf, Copilot, etc.). It helps reduce token consumption and tool call frequency by providing intelligent code context retrieval.

**Key Differentiators:**
- 🐍 **Pure Python**: Zero external dependencies, Python 3.8+
- 🤖 **Multi-Assistant Support**: Claude Code, Cursor, Windsurf, Copilot, Codex, and more
- ⚡ **Incremental Indexing**: Only re-index changed files
- 🧠 **Knowledge Graph**: PageRank-based importance scoring
- 🔍 **Smart Search**: Semantic search with fuzzy matching
- 📊 **Visual Export**: Mermaid diagram generation

### ✨ Core Features

| Feature | Description |
|---------|-------------|
| 🔄 **Incremental Indexing** | Track file changes with hash-based detection |
| 🌐 **Multi-Language Support** | Python, JavaScript, TypeScript (extensible) |
| 📈 **Importance Scoring** | PageRank algorithm for symbol relevance |
| 🔎 **Semantic Search** | TF-IDF + fuzzy matching for code discovery |
| 🎯 **Context Generation** | AI assistant-optimized context output |
| 📤 **Export Formats** | JSON, Mermaid, Graphviz DOT |

### 🚀 Quick Start

#### Installation

```bash
# Install from source
pip install -e .

# Or install with development dependencies
pip install -e ".[dev]"
```

#### Basic Usage

```bash
# Initialize configuration
codeindex init

# Index your project
codeindex index /path/to/project

# Search for code
codeindex query "authentication function"

# Get AI assistant context
codeindex assistant "how does the auth work?" --assistant claude-code

# View statistics
codeindex stats

# Export knowledge graph
codeindex export --format mermaid --output graph.mmd
```

#### Python API

```python
from codeindex_pro import CodeIndexer, Config

# Create indexer
config = Config()
indexer = CodeIndexer("/path/to/project", config)

# Build index
graph = indexer.index()

# Query
from codeindex_pro import QueryEngine
engine = QueryEngine(graph)
results = engine.search("user authentication")

# Get context for AI assistant
context = engine.get_context("how to implement login")
print(context)
```

### 📖 Detailed Usage

#### Configuration

Create `.codeindex.json` in your project root:

```json
{
  "exclude_patterns": ["node_modules", "__pycache__", ".git"],
  "include_patterns": ["*.py", "*.js", "*.ts"],
  "max_file_size_mb": 5,
  "parallel_workers": 4,
  "enable_incremental_indexing": true
}
```

#### Indexing Options

```bash
# Full reindex (not incremental)
codeindex index --full

# Custom workers
codeindex index -w 8

# Index current directory
codeindex index
```

#### Query Options

```bash
# JSON output
codeindex query "function" --format json

# Plain text
codeindex query "class" --format plain

# Limit results
codeindex query "api" --limit 5
```

### 💡 Design Philosophy

**Why CodeIndex-Pro?**

Modern AI coding assistants often struggle with:
- **Token Limits**: Large codebases exceed context windows
- **Tool Call Overhead**: Frequent file reads slow down responses
- **Context Loss**: Important code relationships are missed

CodeIndex-Pro solves these by:
1. **Pre-indexing**: Build knowledge graph once, query many times
2. **Smart Context**: Only return relevant symbols and relationships
3. **Importance Ranking**: Prioritize critical code paths
4. **Zero Dependencies**: No external services or heavy libraries

### 📦 Architecture

```
┌─────────────────┐
│   Source Code   │
└────────┬────────┘
         │
    ┌────▼────┐
    │  Parser │ ──► Python, JS, TS...
    └────┬────┘
         │
    ┌────▼──────┐
    │  Indexer  │ ──► Parallel processing
    └────┬──────┘
         │
┌────────▼──────────┐
│  Knowledge Graph  │ ──► Nodes + Edges + Scores
└────────┬──────────┘
         │
    ┌────▼─────┐
    │  Query   │ ──► Search + Context
    └────┬─────┘
         │
┌────────▼──────────┐
│  AI Assistants    │ ──► Claude, Cursor, etc.
└───────────────────┘
```

### 🤝 Contributing

Contributions are welcome! Please read our [Contributing Guide](CONTRIBUTING.md) for details.

```bash
# Run tests
make test

# Run with coverage
make test-cov

# Lint code
make lint

# Format code
make format
```

### 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

---

<a name="简体中文"></a>
## 🇨🇳 简体中文

### 🎉 项目介绍

**CodeIndex-Pro** 是一个轻量级、零依赖的 Python 实现，为 AI 编码助手（Claude Code、Cursor、Windsurf、Copilot 等）构建预索引的代码知识图谱。它通过提供智能代码上下文检索，帮助减少 token 消耗和工具调用频率。

**核心差异化优势：**
- 🐍 **纯 Python**：零外部依赖，支持 Python 3.8+
- 🤖 **多助手支持**：Claude Code、Cursor、Windsurf、Copilot、Codex 等
- ⚡ **增量索引**：仅重新索引变更的文件
- 🧠 **知识图谱**：基于 PageRank 的重要性评分
- 🔍 **智能搜索**：语义搜索 + 模糊匹配
- 📊 **可视化导出**：生成 Mermaid 图表

### ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🔄 **增量索引** | 基于哈希的变更文件检测 |
| 🌐 **多语言支持** | Python、JavaScript、TypeScript（可扩展） |
| 📈 **重要性评分** | PageRank 算法计算符号相关性 |
| 🔎 **语义搜索** | TF-IDF + 模糊匹配实现代码发现 |
| 🎯 **上下文生成** | 针对 AI 助手优化的上下文输出 |
| 📤 **导出格式** | JSON、Mermaid、Graphviz DOT |

### 🚀 快速开始

#### 安装

```bash
# 从源码安装
pip install -e .

# 或安装开发依赖
pip install -e ".[dev]"
```

#### 基本用法

```bash
# 初始化配置
codeindex init

# 索引项目
codeindex index /path/to/project

# 搜索代码
codeindex query "authentication function"

# 获取 AI 助手上下文
codeindex assistant "how does the auth work?" --assistant claude-code

# 查看统计信息
codeindex stats

# 导出知识图谱
codeindex export --format mermaid --output graph.mmd
```

#### Python API

```python
from codeindex_pro import CodeIndexer, Config

# 创建索引器
config = Config()
indexer = CodeIndexer("/path/to/project", config)

# 构建索引
graph = indexer.index()

# 查询
from codeindex_pro import QueryEngine
engine = QueryEngine(graph)
results = engine.search("user authentication")

# 获取 AI 助手上下文
context = engine.get_context("how to implement login")
print(context)
```

### 📖 详细使用指南

#### 配置

在项目根目录创建 `.codeindex.json`：

```json
{
  "exclude_patterns": ["node_modules", "__pycache__", ".git"],
  "include_patterns": ["*.py", "*.js", "*.ts"],
  "max_file_size_mb": 5,
  "parallel_workers": 4,
  "enable_incremental_indexing": true
}
```

#### 索引选项

```bash
# 完整重新索引（非增量）
codeindex index --full

# 自定义工作线程数
codeindex index -w 8

# 索引当前目录
codeindex index
```

#### 查询选项

```bash
# JSON 输出
codeindex query "function" --format json

# 纯文本输出
codeindex query "class" --format plain

# 限制结果数量
codeindex query "api" --limit 5
```

### 💡 设计理念

**为什么选择 CodeIndex-Pro？**

现代 AI 编码助手经常面临以下问题：
- **Token 限制**：大型代码库超出上下文窗口
- **工具调用开销**：频繁的文件读取降低响应速度
- **上下文丢失**：重要的代码关系被遗漏

CodeIndex-Pro 通过以下方式解决这些问题：
1. **预索引**：一次构建知识图谱，多次查询
2. **智能上下文**：仅返回相关的符号和关系
3. **重要性排序**：优先处理关键代码路径
4. **零依赖**：无需外部服务或重量级库

### 📦 架构

```
┌─────────────────┐
│   源代码         │
└────────┬────────┘
         │
    ┌────▼────┐
    │  解析器  │ ──► Python、JS、TS...
    └────┬────┘
         │
    ┌────▼──────┐
    │  索引器   │ ──► 并行处理
    └────┬──────┘
         │
┌────────▼──────────┐
│   知识图谱         │ ──► 节点 + 边 + 评分
└────────┬──────────┘
         │
    ┌────▼─────┐
    │   查询   │ ──► 搜索 + 上下文
    └────┬─────┘
         │
┌────────▼──────────┐
│   AI 助手         │ ──► Claude、Cursor 等
└───────────────────┘
```

### 🤝 贡献指南

欢迎贡献！请阅读我们的 [贡献指南](CONTRIBUTING.md) 了解详情。

```bash
# 运行测试
make test

# 运行测试并生成覆盖率报告
make test-cov

# 代码检查
make lint

# 代码格式化
make format
```

### 📄 开源协议

MIT 许可证 - 详见 [LICENSE](LICENSE) 文件。

---

<a name="繁體中文"></a>
## 🇹