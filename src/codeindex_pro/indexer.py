"""
Code indexing engine for CodeIndex-Pro
"""

import os
import json
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Set, Iterator
from concurrent.futures import ThreadPoolExecutor, as_completed
import fnmatch

from .config import Config
from .parser import get_parser, FileAnalysis
from .knowledge_graph import KnowledgeGraph, Node, Edge


class FileHasher:
    """File hashing for incremental indexing"""

    @staticmethod
    def compute_hash(file_path: str) -> str:
        """Compute hash of file content"""
        try:
            with open(file_path, 'rb') as f:
                return hashlib.md5(f.read()).hexdigest()
        except (IOError, OSError):
            return ""

    @staticmethod
    def compute_hash_content(content: str) -> str:
        """Compute hash of content string"""
        return hashlib.md5(content.encode('utf-8')).hexdigest()


class CodeIndexer:
    """
    Main code indexing engine

    Scans project files, parses code, and builds knowledge graph.
    """

    def __init__(self, project_path: str, config: Optional[Config] = None):
        """
        Initialize indexer

        Args:
            project_path: Root path of the project to index
            config: Configuration object (uses default if None)
        """
        self.project_path = Path(project_path).resolve()
        self.config = config or Config()
        self.knowledge_graph = KnowledgeGraph(str(self.project_path))
        self.file_hashes: Dict[str, str] = {}
        self.indexed_files: Set[str] = set()

    def index(self, incremental: bool = True) -> KnowledgeGraph:
        """
        Index the project

        Args:
            incremental: If True, only index changed files

        Returns:
            KnowledgeGraph instance
        """
        print(f"🔍 Indexing project: {self.project_path}")

        # Load existing index if incremental
        if incremental:
            self._load_existing_index()

        # Find all files to index
        files_to_index = self._collect_files()
        print(f"📁 Found {len(files_to_index)} files to index")

        if incremental and self.file_hashes:
            files_to_index = self._filter_changed_files(files_to_index)
            print(f"📝 {len(files_to_index)} files changed since last index")

        # Index files in parallel
        self._index_files_parallel(files_to_index)

        # Build relationships
        self._build_relationships()

        # Calculate importance scores
        print("📊 Calculating importance scores...")
        self.knowledge_graph.calculate_importance_scores()

        # Save index
        self._save_index()

        print(f"✅ Indexing complete!")
        print(f"   - Nodes: {len(self.knowledge_graph.nodes)}")
        print(f"   - Edges: {len(self.knowledge_graph.edges)}")
        print(f"   - Files: {len(self.knowledge_graph.file_nodes)}")

        return self.knowledge_graph

    def _collect_files(self) -> List[str]:
        """Collect all files to index"""
        files = []

        for root, dirs, filenames in os.walk(self.project_path):
            # Filter out excluded directories
            dirs[:] = [d for d in dirs if not self._should_exclude_dir(d)]

            for filename in filenames:
                file_path = os.path.join(root, filename)
                rel_path = os.path.relpath(file_path, self.project_path)

                if self.config.should_include_file(rel_path):
                    # Check file size
                    try:
                        size = os.path.getsize(file_path)
                        if size <= self.config.get_file_max_size():
                            files.append(file_path)
                    except OSError:
                        pass

        return files

    def _should_exclude_dir(self, dirname: str) -> bool:
        """Check if directory should be excluded"""
        exclude_patterns = self.config.get("exclude_patterns", [])
        for pattern in exclude_patterns:
            if fnmatch.fnmatch(dirname, pattern):
                return True
        return False

    def _filter_changed_files(self, files: List[str]) -> List[str]:
        """Filter to only changed files"""
        changed = []
        for file_path in files:
            current_hash = FileHasher.compute_hash(file_path)
            rel_path = os.path.relpath(file_path, self.project_path)

            if self.file_hashes.get(rel_path) != current_hash:
                changed.append(file_path)

        return changed

    def _index_files_parallel(self, files: List[str]) -> None:
        """Index files in parallel"""
        workers = self.config.get("parallel_workers", 4)
        batch_size = self.config.get("batch_size", 100)

        total = len(files)
        completed = 0

        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {executor.submit(self._index_file, f): f for f in files}

            for future in as_completed(futures):
                file_path = futures[future]
                try:
                    future.result()
                    completed += 1
                    if completed % batch_size == 0 or completed == total:
                        print(f"   Progress: {completed}/{total} files indexed")
                except Exception as e:
                    print(f"   ⚠️ Error indexing {file_path}: {e}")

    def _index_file(self, file_path: str) -> None:
        """Index a single file"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        except (IOError, OSError):
            return

        # Parse file
        parser = get_parser(file_path, content)
        analysis = parser.parse()

        # Add file node
        rel_path = os.path.relpath(file_path, self.project_path)
        file_node_id = self._add_file_node(rel_path, analysis)

        # Add symbol nodes
        for symbol in analysis.symbols:
            self._add_symbol_node(symbol, file_node_id)

        # Update hash
        self.file_hashes[rel_path] = FileHasher.compute_hash_content(content)
        self.indexed_files.add(rel_path)

    def _add_file_node(self, rel_path: str, analysis: FileAnalysis) -> str:
        """Add a file node to the knowledge graph"""
        node_id = f"file:{rel_path}"

        node = Node(
            id=node_id,
            name=Path(rel_path).name,
            node_type="file",
            file_path=rel_path,
            line_start=1,
            line_end=analysis.lines_of_code,
            metadata={
                "language": analysis.language,
                "lines_of_code": analysis.lines_of_code,
                "complexity_score": analysis.complexity_score,
                "imports": analysis.imports,
                "exports": analysis.exports,
            },
        )

        self.knowledge_graph.add_node(node)
        return node_id

    def _add_symbol_node(self, symbol, file_node_id: str) -> None:
        """Add a symbol node to the knowledge graph"""
        node_id = f"{symbol.symbol_type.value}:{symbol.file_path}:{symbol.name}"

        node = Node(
            id=node_id,
            name=symbol.name,
            node_type=symbol.symbol_type.value,
            file_path=symbol.file_path,
            line_start=symbol.line_start,
            line_end=symbol.line_end,
            docstring=symbol.docstring,
            signature=symbol.signature,
            metadata=symbol.metadata,
        )

        self.knowledge_graph.add_node(node)

        # Add containment edge from file to symbol
        edge = Edge(
            source=file_node_id,
            target=node_id,
            relation_type="contains",
        )
        self.knowledge_graph.add_edge(edge)

        # Add parent relationship if exists
        if symbol.parent:
            parent_id = f"class:{symbol.file_path}:{symbol.parent}"
            if parent_id in self.knowledge_graph.nodes:
                edge = Edge(
                    source=parent_id,
                    target=node_id,
                    relation_type="contains",
                )
                self.knowledge_graph.add_edge(edge)

    def _build_relationships(self) -> None:
        """Build import/call relationships between files"""
        print("🔗 Building relationships...")

        # Build file import relationships
        for node in self.knowledge_graph.nodes.values():
            if node.node_type == "file":
                imports = node.metadata.get("imports", [])
                for import_path in imports:
                    # Try to resolve import to a file
                    resolved = self._resolve_import(import_path, node.file_path)
                    if resolved and resolved in self.knowledge_graph.file_nodes:
                        target_id = self.knowledge_graph.file_nodes[resolved]
                        edge = Edge(
                            source=node.id,
                            target=target_id,
                            relation_type="imports",
                        )
                        self.knowledge_graph.add_edge(edge)

    def _resolve_import(self, import_path: str, current_file: str) -> Optional[str]:
        """
        Resolve an import path to a file path

        Args:
            import_path: Import statement path
            current_file: Current file path

        Returns:
            Resolved relative path or None
        """
        # Handle relative imports
        if import_path.startswith('.'):
            current_dir = Path(current_file).parent
            parts = import_path.split('/')
            resolved = current_dir

            for part in parts:
                if part == '.':
                    continue
                elif part == '..':
                    resolved = resolved.parent
                else:
                    resolved = resolved / part

            # Try different extensions
            for ext in ['.py', '.js', '.ts', '/__init__.py', '/index.js', '/index.ts']:
                candidate = str(resolved) + ext
                if candidate in self.knowledge_graph.file_nodes:
                    return candidate

        # Handle package imports (simplified)
        parts = import_path.split('.')
        candidate_paths = [
            '/'.join(parts) + '.py',
            '/'.join(parts) + '.js',
            '/'.join(parts) + '.ts',
        ]

        for candidate in candidate_paths:
            if candidate in self.knowledge_graph.file_nodes:
                return candidate

        return None

    def _load_existing_index(self) -> None:
        """Load existing index for incremental updates"""
        index_dir = self.config.get_index_dir(self.project_path)
        hash_file = index_dir / "file_hashes.json"

        if hash_file.exists():
            try:
                with open(hash_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.file_hashes = data.get("hashes", {})
                    self.indexed_files = set(data.get("files", []))

                # Load existing knowledge graph
                graph_file = index_dir / "knowledge_graph.json"
                if graph_file.exists():
                    self.knowledge_graph = KnowledgeGraph.load(str(graph_file))

                print(f"📂 Loaded existing index: {len(self.indexed_files)} files")
            except (json.JSONDecodeError, IOError):
                pass

    def _save_index(self) -> None:
        """Save index to disk"""
        index_dir = self.config.get_index_dir(self.project_path)
        index_dir.mkdir(parents=True, exist_ok=True)

        # Save knowledge graph
        graph_file = index_dir / "knowledge_graph.json"
        self.knowledge_graph.save(str(graph_file))

        # Save file hashes
        hash_file = index_dir / "file_hashes.json"
        with open(hash_file, 'w', encoding='utf-8') as f:
            json.dump({
                "hashes": self.file_hashes,
                "files": list(self.indexed_files),
            }, f, indent=2)

        # Save Mermaid diagram
        mermaid_file = index_dir / "graph.mmd"
        with open(mermaid_file, 'w', encoding='utf-8') as f:
            f.write(self.knowledge_graph.generate_mermaid())

        print(f"💾 Index saved to: {index_dir}")

    def get_stats(self) -> Dict:
        """Get indexing statistics"""
        return {
            "total_files": len(self.indexed_files),
            "total_nodes": len(self.knowledge_graph.nodes),
            "total_edges": len(self.knowledge_graph.edges),
            "file_types": self._get_file_type_distribution(),
        }

    def _get_file_type_distribution(self) -> Dict[str, int]:
        """Get distribution of file types"""
        distribution = {}
        for node in self.knowledge_graph.nodes.values():
            if node.node_type == "file":
                lang = node.metadata.get("language", "unknown")
                distribution[lang] = distribution.get(lang, 0) + 1
        return distribution