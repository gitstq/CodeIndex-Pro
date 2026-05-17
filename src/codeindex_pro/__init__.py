"""
CodeIndex-Pro: Lightweight AI Coding Assistant Code Pre-Indexing Engine
轻量级AI编码助手代码预索引引擎

A zero-dependency Python implementation for building pre-indexed code knowledge graphs
that help AI coding assistants (Claude Code, Cursor, Windsurf, Copilot, etc.) reduce
token consumption and tool call frequency.

Author: CodeIndex-Pro Team
Version: 1.0.0
License: MIT
"""

__version__ = "1.0.0"
__author__ = "CodeIndex-Pro Team"
__license__ = "MIT"

from .indexer import CodeIndexer
from .knowledge_graph import KnowledgeGraph
from .query_engine import QueryEngine
from .config import Config

__all__ = [
    "CodeIndexer",
    "KnowledgeGraph",
    "QueryEngine",
    "Config",
]