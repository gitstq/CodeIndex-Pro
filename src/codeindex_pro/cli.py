"""
Command-line interface for CodeIndex-Pro
"""

import sys
import argparse
from pathlib import Path
from typing import Optional

from . import __version__
from .config import Config
from .indexer import CodeIndexer
from .knowledge_graph import KnowledgeGraph
from .query_engine import QueryEngine


def create_parser() -> argparse.ArgumentParser:
    """Create argument parser"""
    parser = argparse.ArgumentParser(
        prog="codeindex",
        description="CodeIndex-Pro: Lightweight AI Coding Assistant Code Pre-Indexing Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  codeindex init                    Initialize configuration
  codeindex index                   Index current directory
  codeindex index /path/to/project  Index specific project
  codeindex query "auth function"   Search for authentication functions
  codeindex stats                   Show indexing statistics
  codeindex export --format mermaid Export graph as Mermaid diagram
        """,
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    parser.add_argument(
        "--config",
        "-c",
        help="Path to configuration file",
    )

    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose output",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # init command
    init_parser = subparsers.add_parser(
        "init",
        help="Initialize configuration file",
    )
    init_parser.add_argument(
        "--global",
        action="store_true",
        dest="global_config",
        help="Create global configuration in ~/.codeindex/",
    )

    # index command
    index_parser = subparsers.add_parser(
        "index",
        help="Index a project",
    )
    index_parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Project path (default: current directory)",
    )
    index_parser.add_argument(
        "--full",
        action="store_true",
        help="Perform full reindex (not incremental)",
    )
    index_parser.add_argument(
        "--workers",
        "-w",
        type=int,
        default=4,
        help="Number of parallel workers (default: 4)",
    )

    # query command
    query_parser = subparsers.add_parser(
        "query",
        help="Query the knowledge graph",
    )
    query_parser.add_argument(
        "query",
        help="Search query",
    )
    query_parser.add_argument(
        "--path",
        "-p",
        default=".",
        help="Project path (default: current directory)",
    )
    query_parser.add_argument(
        "--format",
        "-f",
        choices=["json", "markdown", "plain"],
        default="markdown",
        help="Output format (default: markdown)",
    )
    query_parser.add_argument(
        "--limit",
        "-l",
        type=int,
        default=10,
        help="Maximum results (default: 10)",
    )

    # stats command
    stats_parser = subparsers.add_parser(
        "stats",
        help="Show indexing statistics",
    )
    stats_parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Project path (default: current directory)",
    )

    # export command
    export_parser = subparsers.add_parser(
        "export",
        help="Export knowledge graph",
    )
    export_parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Project path (default: current directory)",
    )
    export_parser.add_argument(
        "--format",
        choices=["json", "mermaid", "dot"],
        default="json",
        help="Export format (default: json)",
    )
    export_parser.add_argument(
        "--output",
        "-o",
        help="Output file path",
    )

    # assistant command
    assistant_parser = subparsers.add_parser(
        "assistant",
        help="Generate context for AI assistant",
    )
    assistant_parser.add_argument(
        "query",
        help="User query",
    )
    assistant_parser.add_argument(
        "--path",
        "-p",
        default=".",
        help="Project path (default: current directory)",
    )
    assistant_parser.add_argument(
        "--assistant",
        "-a",
        choices=["claude-code", "cursor", "windsurf", "copilot", "codex", "generic"],
        default="generic",
        help="Target AI assistant (default: generic)",
    )
    assistant_parser.add_argument(
        "--max-tokens",
        "-t",
        type=int,
        default=4000,
        help="Maximum context size in tokens (default: 4000)",
    )

    return parser


def cmd_init(args: argparse.Namespace) -> int:
    """Initialize configuration"""
    config = Config()

    if args.global_config:
        config_path = Path.home() / ".codeindex" / "config.json"
        config_path.parent.mkdir(parents=True, exist_ok=True)
    else:
        config_path = ".codeindex.json"

    config.save(str(config_path))
    print(f"✅ Configuration created: {config_path}")
    return 0


def cmd_index(args: argparse.Namespace) -> int:
    """Index a project"""
    config = Config(args.config)
    config.set("parallel_workers", args.workers)

    project_path = Path(args.path).resolve()

    if not project_path.exists():
        print(f"❌ Error: Path does not exist: {project_path}")
        return 1

    print(f"🚀 CodeIndex-Pro v{__version__}")
    print()

    indexer = CodeIndexer(str(project_path), config)
    graph = indexer.index(incremental=not args.full)

    print()
    print("📊 Index Statistics:")
    stats = indexer.get_stats()
    print(f"   - Total files: {stats['total_files']}")
    print(f"   - Total nodes: {stats['total_nodes']}")
    print(f"   - Total edges: {stats['total_edges']}")
    print()
    print("📁 File types:")
    for lang, count in sorted(stats['file_types'].items(), key=lambda x: -x[1]):
        print(f"   - {lang}: {count}")

    return 0


def cmd_query(args: argparse.Namespace) -> int:
    """Query the knowledge graph"""
    project_path = Path(args.path).resolve()
    index_dir = project_path / ".codeindex"
    graph_file = index_dir / "knowledge_graph.json"

    if not graph_file.exists():
        print(f"❌ Error: No index found. Run 'codeindex index' first.")
        return 1

    try:
        graph = KnowledgeGraph.load(str(graph_file))
        engine = QueryEngine(graph)

        results = engine.search(args.query, limit=args.limit)

        if not results:
            print(f"🔍 No results found for: '{args.query}'")
            return 0

        print(f"🔍 Results for: '{args.query}'")
        print()

        for i, (node, score) in enumerate(results, 1):
            print(f"{i}. {node.name} ({node.node_type})")
            print(f"   📄 {node.file_path}:{node.line_start}")
            if node.signature:
                print(f"   🔧 {node.signature}")
            if node.docstring:
                doc = node.docstring[:80].replace('\n', ' ')
                print(f"   📝 {doc}...")
            print(f"   ⭐ Relevance: {score:.3f}")
            print()

        return 0

    except Exception as e:
        print(f"❌ Error loading index: {e}")
        return 1


def cmd_stats(args: argparse.Namespace) -> int:
    """Show indexing statistics"""
    project_path = Path(args.path).resolve()
    index_dir = project_path / ".codeindex"
    graph_file = index_dir / "knowledge_graph.json"

    if not graph_file.exists():
        print(f"❌ Error: No index found at {project_path}")
        print("   Run 'codeindex index' to create an index.")
        return 1

    try:
        graph = KnowledgeGraph.load(str(graph_file))

        print(f"📊 Index Statistics for: {graph.project_path}")
        print()
        print(f"   Total Nodes: {len(graph.nodes)}")
        print(f"   Total Edges: {len(graph.edges)}")
        print(f"   Files Indexed: {len(graph.file_nodes)}")
        print()

        # Node types
        type_counts = {}
        for node in graph.nodes.values():
            type_counts[node.node_type] = type_counts.get(node.node_type, 0) + 1

        print("📦 Node Types:")
        for node_type, count in sorted(type_counts.items(), key=lambda x: -x[1]):
            print(f"   - {node_type}: {count}")

        print()

        # Top important nodes
        print("⭐ Top 10 Most Important Symbols:")
        important = sorted(
            [n for n in graph.nodes.values() if n.node_type != "file"],
            key=lambda n: n.importance_score,
            reverse=True,
        )[:10]

        for i, node in enumerate(important, 1):
            print(f"   {i}. {node.name} ({node.node_type}) - Score: {node.importance_score:.3f}")

        return 0

    except Exception as e:
        print(f"❌ Error loading index: {e}")
        return 1


def cmd_export(args: argparse.Namespace) -> int:
    """Export knowledge graph"""
    project_path = Path(args.path).resolve()
    index_dir = project_path / ".codeindex"
    graph_file = index_dir / "knowledge_graph.json"

    if not graph_file.exists():
        print(f"❌ Error: No index found. Run 'codeindex index' first.")
        return 1

    try:
        graph = KnowledgeGraph.load(str(graph_file))

        if args.format == "json":
            output = graph.to_dict()
            content = str(output)  # Simplified

        elif args.format == "mermaid":
            content = graph.generate_mermaid()

        else:  # dot
            content = generate_dot(graph)

        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"✅ Exported to: {args.output}")
        else:
            print(content)

        return 0

    except Exception as e:
        print(f"❌ Error: {e}")
        return 1


def cmd_assistant(args: argparse.Namespace) -> int:
    """Generate context for AI assistant"""
    project_path = Path(args.path).resolve()
    index_dir = project_path / ".codeindex"
    graph_file = index_dir / "knowledge_graph.json"

    if not graph_file.exists():
        print(f"❌ Error: No index found. Run 'codeindex index' first.")
        return 1

    try:
        graph = KnowledgeGraph.load(str(graph_file))
        engine = QueryEngine(graph)

        context = engine.get_context(args.query, max_context_size=args.max_tokens * 4)

        # Format for specific assistant
        if args.assistant == "claude-code":
            output = format_for_claude(context)
        elif args.assistant == "cursor":
            output = format_for_cursor(context)
        else:
            output = format_generic(context)

        print(output)
        return 0

    except Exception as e:
        print(f"❌ Error: {e}")
        return 1


def generate_dot(graph: KnowledgeGraph) -> str:
    """Generate Graphviz DOT format"""
    lines = ["digraph CodeIndex {"]
    lines.append("  rankdir=TB;")
    lines.append("  node [shape=box];")

    for node in graph.nodes.values():
        shape = "box"
        if node.node_type == "class":
            shape = "ellipse"
        elif node.node_type == "function":
            shape = "diamond"

        label = node.name
        lines.append(f'  "{node.id}" [label="{label}", shape={shape}];')

    for edge in graph.edges:
        lines.append(f'  "{edge.source}" -> "{edge.target}";')

    lines.append("}")
    return "\n".join(lines)


def format_for_claude(context: dict) -> str:
    """Format context for Claude Code"""
    lines = [
        "<context>",
        f"<query>{context['query']}</query>",
        "<relevant_symbols>",
    ]

    for node in context["nodes"]:
        lines.append(f"<symbol type='{node['type']}' relevance='{node['relevance']}'>")
        lines.append(f"  <name>{node['name']}</name>")
        lines.append(f"  <location>{node['file']}</location>")
        if node['signature']:
            lines.append(f"  <signature>{node['signature']}</signature>")
        if node['docstring']:
            lines.append(f"  <documentation>{node['docstring']}</documentation>")
        lines.append("</symbol>")

    lines.append("</relevant_symbols>")
    lines.append("</context>")

    return "\n".join(lines)


def format_for_cursor(context: dict) -> str:
    """Format context for Cursor"""
    lines = [
        "# Code Context",
        f"Query: {context['query']}",
        "",
        "## Relevant Files",
    ]

    for file_path in context["files"]:
        lines.append(f"- {file_path}")

    lines.append("")
    lines.append("## Relevant Symbols")

    for node in context["nodes"]:
        lines.append(f"### {node['name']}")
        lines.append(f"- Type: {node['type']}")
        lines.append(f"- File: `{node['file']}`")
        if node['signature']:
            lines.append(f"- Signature: `{node['signature']}`")
        lines.append("")

    return "\n".join(lines)


def format_generic(context: dict) -> str:
    """Generic context format"""
    return f"""# CodeIndex-Pro Context

Query: {context['query']}
Project: {context['project']}

## Relevant Symbols ({len(context['nodes'])})

""" + "\n\n".join([
    f"### {n['name']} ({n['type']})\n"
    f"- File: {n['file']}\n"
    f"- Relevance: {n['relevance']}\n"
    f"- Signature: {n['signature'] or 'N/A'}"
    for n in context['nodes']
])


def main() -> int:
    """Main entry point"""
    parser = create_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    commands = {
        "init": cmd_init,
        "index": cmd_index,
        "query": cmd_query,
        "stats": cmd_stats,
        "export": cmd_export,
        "assistant": cmd_assistant,
    }

    if args.command in commands:
        return commands[args.command](args)

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())