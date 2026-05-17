"""
Knowledge graph construction and management for CodeIndex-Pro
"""

import json
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple, Any
from dataclasses import dataclass, field, asdict
from collections import defaultdict


@dataclass
class Node:
    """Knowledge graph node"""
    id: str
    name: str
    node_type: str  # file, class, function, module, etc.
    file_path: str
    line_start: int = 0
    line_end: int = 0
    docstring: Optional[str] = None
    signature: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    importance_score: float = 0.0

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.node_type,
            "file_path": self.file_path,
            "line_start": self.line_start,
            "line_end": self.line_end,
            "docstring": self.docstring,
            "signature": self.signature,
            "metadata": self.metadata,
            "importance_score": self.importance_score,
        }


@dataclass
class Edge:
    """Knowledge graph edge (relationship)"""
    source: str
    target: str
    relation_type: str  # imports, calls, inherits, contains, etc.
    weight: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        return {
            "source": self.source,
            "target": self.target,
            "relation_type": self.relation_type,
            "weight": self.weight,
            "metadata": self.metadata,
        }


class KnowledgeGraph:
    """
    Code knowledge graph for AI coding assistants

    Builds and maintains a graph representation of code structure,
    relationships, and dependencies.
    """

    def __init__(self, project_path: str):
        self.project_path = Path(project_path).resolve()
        self.nodes: Dict[str, Node] = {}
        self.edges: List[Edge] = []
        self.node_index: Dict[str, Set[str]] = defaultdict(set)  # name -> node_ids
        self.file_nodes: Dict[str, str] = {}  # file_path -> node_id

    def add_node(self, node: Node) -> str:
        """
        Add a node to the graph

        Args:
            node: Node to add

        Returns:
            Node ID
        """
        self.nodes[node.id] = node
        self.node_index[node.name].add(node.id)

        if node.node_type == "file":
            self.file_nodes[node.file_path] = node.id

        return node.id

    def add_edge(self, edge: Edge) -> None:
        """Add an edge to the graph"""
        self.edges.append(edge)

    def get_node(self, node_id: str) -> Optional[Node]:
        """Get a node by ID"""
        return self.nodes.get(node_id)

    def find_nodes_by_name(self, name: str) -> List[Node]:
        """Find nodes by name"""
        node_ids = self.node_index.get(name, set())
        return [self.nodes[nid] for nid in node_ids if nid in self.nodes]

    def find_nodes_by_type(self, node_type: str) -> List[Node]:
        """Find nodes by type"""
        return [n for n in self.nodes.values() if n.node_type == node_type]

    def get_neighbors(self, node_id: str, relation_type: Optional[str] = None) -> List[Tuple[Node, Edge]]:
        """
        Get neighboring nodes

        Args:
            node_id: Source node ID
            relation_type: Filter by relation type

        Returns:
            List of (node, edge) tuples
        """
        results = []
        for edge in self.edges:
            if edge.source == node_id:
                if relation_type is None or edge.relation_type == relation_type:
                    target = self.nodes.get(edge.target)
                    if target:
                        results.append((target, edge))
        return results

    def get_related_files(self, file_path: str, max_depth: int = 2) -> List[str]:
        """
        Get files related to a given file through imports/exports

        Args:
            file_path: Starting file path
            max_depth: Maximum traversal depth

        Returns:
            List of related file paths
        """
        related = set()
        visited = set()
        queue = [(file_path, 0)]

        while queue:
            current, depth = queue.pop(0)
            if current in visited or depth > max_depth:
                continue
            visited.add(current)

            if current != file_path:
                related.add(current)

            # Find file node
            file_node_id = self.file_nodes.get(current)
            if file_node_id:
                for neighbor, edge in self.get_neighbors(file_node_id, "imports"):
                    if neighbor.node_type == "file":
                        queue.append((neighbor.file_path, depth + 1))

        return list(related)

    def calculate_importance_scores(self) -> None:
        """
        Calculate importance scores for all nodes using PageRank-like algorithm
        """
        # Initialize scores
        scores = {nid: 1.0 for nid in self.nodes}
        damping = 0.85
        iterations = 20

        # Build adjacency list
        outgoing = defaultdict(list)
        incoming = defaultdict(list)
        for edge in self.edges:
            outgoing[edge.source].append(edge)
            incoming[edge.target].append(edge)

        # PageRank iteration
        for _ in range(iterations):
            new_scores = {}
            for nid in self.nodes:
                score = (1 - damping)
                for edge in incoming[nid]:
                    if edge.source in scores:
                        out_count = len(outgoing[edge.source])
                        if out_count > 0:
                            score += damping * scores[edge.source] / out_count
                new_scores[nid] = score
            scores = new_scores

        # Normalize and assign
        max_score = max(scores.values()) if scores else 1.0
        for nid, score in scores.items():
            self.nodes[nid].importance_score = score / max_score

    def get_context_for_query(self, query: str, max_nodes: int = 10) -> Dict:
        """
        Get relevant context for a query

        Args:
            query: Search query
            max_nodes: Maximum number of nodes to return

        Returns:
            Context dictionary with relevant nodes and relationships
        """
        # Find matching nodes
        matching_nodes = []
        query_lower = query.lower()

        for node in self.nodes.values():
            score = 0.0
            if query_lower in node.name.lower():
                score += 1.0
            if node.docstring and query_lower in node.docstring.lower():
                score += 0.5
            if node.signature and query_lower in node.signature.lower():
                score += 0.3

            # Boost by importance
            score *= (1 + node.importance_score)

            if score > 0:
                matching_nodes.append((node, score))

        # Sort by score
        matching_nodes.sort(key=lambda x: x[1], reverse=True)
        selected_nodes = matching_nodes[:max_nodes]

        # Build context
        context = {
            "nodes": [],
            "relationships": [],
            "files": set(),
        }

        selected_ids = {n.id for n, _ in selected_nodes}

        for node, score in selected_nodes:
            node_dict = node.to_dict()
            node_dict["relevance_score"] = score
            context["nodes"].append(node_dict)
            context["files"].add(node.file_path)

            # Add related edges
            for edge in self.edges:
                if edge.source in selected_ids or edge.target in selected_ids:
                    context["relationships"].append(edge.to_dict())

        context["files"] = list(context["files"])
        return context

    def to_dict(self) -> Dict:
        """Convert graph to dictionary"""
        return {
            "project_path": str(self.project_path),
            "nodes": [n.to_dict() for n in self.nodes.values()],
            "edges": [e.to_dict() for e in self.edges],
            "stats": {
                "total_nodes": len(self.nodes),
                "total_edges": len(self.edges),
                "files_indexed": len(self.file_nodes),
            },
        }

    def save(self, output_path: str) -> None:
        """
        Save knowledge graph to file

        Args:
            output_path: Path to save the graph
        """
        data = self.to_dict()
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    @classmethod
    def load(cls, input_path: str) -> "KnowledgeGraph":
        """
        Load knowledge graph from file

        Args:
            input_path: Path to load from

        Returns:
            KnowledgeGraph instance
        """
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        graph = cls(data["project_path"])

        for node_data in data["nodes"]:
            node = Node(
                id=node_data["id"],
                name=node_data["name"],
                node_type=node_data["type"],
                file_path=node_data["file_path"],
                line_start=node_data.get("line_start", 0),
                line_end=node_data.get("line_end", 0),
                docstring=node_data.get("docstring"),
                signature=node_data.get("signature"),
                metadata=node_data.get("metadata", {}),
                importance_score=node_data.get("importance_score", 0.0),
            )
            graph.add_node(node)

        for edge_data in data["edges"]:
            edge = Edge(
                source=edge_data["source"],
                target=edge_data["target"],
                relation_type=edge_data["relation_type"],
                weight=edge_data.get("weight", 1.0),
                metadata=edge_data.get("metadata", {}),
            )
            graph.add_edge(edge)

        return graph

    def generate_mermaid(self) -> str:
        """Generate Mermaid diagram representation"""
        lines = ["graph TD"]

        # Add nodes
        for node in self.nodes.values():
            if node.node_type == "file":
                lines.append(f'    {node.id}["📄 {node.name}"]')
            elif node.node_type == "class":
                lines.append(f'    {node.id}["⭕ {node.name}"]')
            elif node.node_type == "function":
                lines.append(f'    {node.id}["🔧 {node.name}"]')
            elif node.node_type == "module":
                lines.append(f'    {node.id}["📦 {node.name}"]')

        # Add edges
        for edge in self.edges:
            relation_symbol = "-->"
            if edge.relation_type == "imports":
                relation_symbol = "-.->|imports|"
            elif edge.relation_type == "inherits":
                relation_symbol = "-->|extends|"
            elif edge.relation_type == "contains":
                relation_symbol = "-->|contains|"
            elif edge.relation_type == "calls":
                relation_symbol = "-.->|calls|"

            lines.append(f"    {edge.source} {relation_symbol} {edge.target}")

        return "\n".join(lines)