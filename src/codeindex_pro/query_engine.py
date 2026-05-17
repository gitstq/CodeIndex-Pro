"""
Query engine for CodeIndex-Pro
Provides intelligent code search and context retrieval
"""

import re
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from difflib import SequenceMatcher

from .knowledge_graph import KnowledgeGraph, Node


class QueryEngine:
    """
    Query engine for code knowledge graph

    Provides semantic search, fuzzy matching, and context retrieval
    for AI coding assistants.
    """

    def __init__(self, knowledge_graph: KnowledgeGraph):
        """
        Initialize query engine

        Args:
            knowledge_graph: Knowledge graph to query
        """
        self.knowledge_graph = knowledge_graph
        self._build_search_index()

    def _build_search_index(self) -> None:
        """Build inverted index for faster search"""
        self.inverted_index: Dict[str, List[str]] = {}

        for node in self.knowledge_graph.nodes.values():
            # Index by name
            words = self._tokenize(node.name)
            for word in words:
                if word not in self.inverted_index:
                    self.inverted_index[word] = []
                self.inverted_index[word].append(node.id)

            # Index by docstring
            if node.docstring:
                words = self._tokenize(node.docstring)
                for word in words:
                    if word not in self.inverted_index:
                        self.inverted_index[word] = []
                    if node.id not in self.inverted_index[word]:
                        self.inverted_index[word].append(node.id)

    def _tokenize(self, text: str) -> List[str]:
        """Tokenize text for indexing"""
        # Convert to lowercase and split on non-alphanumeric
        words = re.findall(r'[a-zA-Z0-9_]+', text.lower())

        # Also split camelCase and snake_case
        expanded = []
        for word in words:
            # Split camelCase
            parts = re.findall(r'[a-z]+|[A-Z][a-z]*', word)
            expanded.extend(parts)
            expanded.append(word)

        return list(set(expanded))

    def search(self, query: str, limit: int = 10, fuzzy: bool = True) -> List[Tuple[Node, float]]:
        """
        Search for nodes matching query

        Args:
            query: Search query
            limit: Maximum results
            fuzzy: Enable fuzzy matching

        Returns:
            List of (node, score) tuples sorted by relevance
        """
        query_lower = query.lower()
        query_words = self._tokenize(query)

        # Get candidate nodes from inverted index
        candidates = set()
        for word in query_words:
            if word in self.inverted_index:
                candidates.update(self.inverted_index[word])

        # Score candidates
        scored = []
        for node_id in candidates:
            node = self.knowledge_graph.nodes.get(node_id)
            if not node:
                continue

            score = self._calculate_relevance(node, query_lower, query_words)

            if fuzzy and score < 0.5:
                # Try fuzzy matching
                fuzzy_score = self._fuzzy_match_score(node.name, query)
                score = max(score, fuzzy_score * 0.7)

            if score > 0:
                scored.append((node, score))

        # Sort by score
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:limit]

    def _calculate_relevance(self, node: Node, query: str, query_words: List[str]) -> float:
        """Calculate relevance score for a node"""
        score = 0.0

        # Name match (highest weight)
        if query in node.name.lower():
            score += 2.0
            if node.name.lower() == query:
                score += 1.0  # Exact match

        # Word matches
        node_words = self._tokenize(node.name)
        matching_words = set(query_words) & set(node_words)
        score += len(matching_words) * 0.5

        # Docstring match
        if node.docstring and query in node.docstring.lower():
            score += 0.5

        # Signature match
        if node.signature and query in node.signature.lower():
            score += 0.3

        # Boost by importance
        score *= (1 + node.importance_score)

        # Boost by node type
        type_boosts = {
            "class": 1.2,
            "function": 1.1,
            "method": 1.05,
            "file": 1.0,
        }
        score *= type_boosts.get(node.node_type, 1.0)

        return score

    def _fuzzy_match_score(self, text: str, query: str) -> float:
        """Calculate fuzzy match score using SequenceMatcher"""
        return SequenceMatcher(None, text.lower(), query.lower()).ratio()

    def get_context(self, query: str, max_context_size: int = 4000) -> Dict[str, Any]:
        """
        Get relevant context for AI assistant

        Args:
            query: User query
            max_context_size: Maximum context size in characters

        Returns:
            Context dictionary with relevant code information
        """
        # Search for relevant nodes
        results = self.search(query, limit=20)

        context = {
            "query": query,
            "project": str(self.knowledge_graph.project_path),
            "nodes": [],
            "relationships": [],
            "files": set(),
            "total_tokens_estimate": 0,
        }

        current_size = 0

        for node, score in results:
            node_context = self._format_node_context(node, score)
            node_size = len(node_context)

            if current_size + node_size > max_context_size:
                break

            context["nodes"].append({
                "name": node.name,
                "type": node.node_type,
                "file": node.file_path,
                "signature": node.signature,
                "docstring": node.docstring,
                "relevance": round(score, 3),
            })
            context["files"].add(node.file_path)
            current_size += node_size

        # Add related relationships
        node_ids = {n.id for n, _ in results[:len(context["nodes"])]}
        for edge in self.knowledge_graph.edges:
            if edge.source in node_ids or edge.target in node_ids:
                context["relationships"].append({
                    "from": edge.source,
                    "to": edge.target,
                    "type": edge.relation_type,
                })

        context["files"] = sorted(list(context["files"]))
        context["total_tokens_estimate"] = current_size // 4  # Rough estimate

        return context

    def _format_node_context(self, node: Node, score: float) -> str:
        """Format node information for context"""
        lines = []
        lines.append(f"### {node.name} ({node.node_type})")
        lines.append(f"File: {node.file_path}:{node.line_start}")

        if node.signature:
            lines.append(f"```\n{node.signature}\n```")

        if node.docstring:
            lines.append(f"Documentation: {node.docstring[:200]}...")

        lines.append("")
        return "\n".join(lines)

    def find_symbol(self, name: str) -> Optional[Node]:
        """
        Find a symbol by exact name

        Args:
            name: Symbol name

        Returns:
            Node if found, None otherwise
        """
        nodes = self.knowledge_graph.find_nodes_by_name(name)
        if nodes:
            # Return most important match
            return max(nodes, key=lambda n: n.importance_score)
        return None

    def get_file_symbols(self, file_path: str) -> List[Node]:
        """
        Get all symbols defined in a file

        Args:
            file_path: File path

        Returns:
            List of symbol nodes
        """
        symbols = []
        file_node_id = self.knowledge_graph.file_nodes.get(file_path)

        if file_node_id:
            for neighbor, edge in self.knowledge_graph.get_neighbors(file_node_id, "contains"):
                symbols.append(neighbor)

        return sorted(symbols, key=lambda n: n.line_start)

    def get_call_graph(self, symbol_name: str, max_depth: int = 3) -> Dict:
        """
        Get call graph for a symbol

        Args:
            symbol_name: Starting symbol name
            max_depth: Maximum traversal depth

        Returns:
            Call graph dictionary
        """
        start_node = self.find_symbol(symbol_name)
        if not start_node:
            return {"error": f"Symbol '{symbol_name}' not found"}

        graph = {
            "root": start_node.name,
            "calls": [],
            "called_by": [],
        }

        # Find outgoing calls
        visited = set()
        queue = [(start_node.id, 0)]

        while queue:
            node_id, depth = queue.pop(0)
            if node_id in visited or depth > max_depth:
                continue
            visited.add(node_id)

            for neighbor, edge in self.knowledge_graph.get_neighbors(node_id, "calls"):
                graph["calls"].append({
                    "from": self.knowledge_graph.nodes[node_id].name,
                    "to": neighbor.name,
                    "depth": depth,
                })
                queue.append((neighbor.id, depth + 1))

        return graph

    def suggest_related(self, file_path: str, limit: int = 5) -> List[str]:
        """
        Suggest related files for a given file

        Args:
            file_path: File path
            limit: Maximum suggestions

        Returns:
            List of related file paths
        """
        return self.knowledge_graph.get_related_files(file_path, max_depth=2)[:limit]

    def query(self, query_str: str, format: str = "json") -> str:
        """
        Execute a query and return formatted results

        Args:
            query_str: Query string
            format: Output format (json, markdown, plain)

        Returns:
            Formatted query results
        """
        context = self.get_context(query_str)

        if format == "json":
            return json.dumps(context, indent=2, ensure_ascii=False)

        elif format == "markdown":
            lines = [
                f"# Query Results: {query_str}",
                "",
                f"**Project:** {context['project']}",
                f"**Files:** {len(context['files'])}",
                "",
                "## Relevant Symbols",
                "",
            ]

            for node in context["nodes"]:
                lines.append(f"### {node['name']} ({node['type']})")
                lines.append(f"- **File:** `{node['file']}`")
                lines.append(f"- **Relevance:** {node['relevance']}")
                if node['signature']:
                    lines.append(f"- **Signature:** `{node['signature']}`")
                if node['docstring']:
                    lines.append(f"- **Doc:** {node['docstring'][:100]}...")
                lines.append("")

            return "\n".join(lines)

        else:  # plain
            lines = [f"Query: {query_str}", ""]
            for node in context["nodes"][:5]:
                lines.append(f"- {node['name']} ({node['type']}) in {node['file']}")
            return "\n".join(lines)