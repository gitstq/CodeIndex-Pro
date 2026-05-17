"""
Code parsing module for CodeIndex-Pro
Supports multiple programming languages
"""

import re
import ast
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum


class SymbolType(Enum):
    """Types of code symbols"""
    MODULE = "module"
    CLASS = "class"
    FUNCTION = "function"
    METHOD = "method"
    VARIABLE = "variable"
    CONSTANT = "constant"
    IMPORT = "import"
    DECORATOR = "decorator"
    PROPERTY = "property"
    ENUM = "enum"
    INTERFACE = "interface"
    TYPE_ALIAS = "type_alias"


@dataclass
class CodeSymbol:
    """Represents a code symbol"""
    name: str
    symbol_type: SymbolType
    line_start: int
    line_end: int
    file_path: str
    docstring: Optional[str] = None
    signature: Optional[str] = None
    parent: Optional[str] = None
    children: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            "name": self.name,
            "type": self.symbol_type.value,
            "line_start": self.line_start,
            "line_end": self.line_end,
            "file_path": self.file_path,
            "docstring": self.docstring,
            "signature": self.signature,
            "parent": self.parent,
            "children": self.children,
            "dependencies": self.dependencies,
            "metadata": self.metadata,
        }


@dataclass
class FileAnalysis:
    """Analysis result for a single file"""
    file_path: str
    language: str
    symbols: List[CodeSymbol] = field(default_factory=list)
    imports: List[str] = field(default_factory=list)
    exports: List[str] = field(default_factory=list)
    complexity_score: float = 0.0
    lines_of_code: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            "file_path": self.file_path,
            "language": self.language,
            "symbols": [s.to_dict() for s in self.symbols],
            "imports": self.imports,
            "exports": self.exports,
            "complexity_score": self.complexity_score,
            "lines_of_code": self.lines_of_code,
            "metadata": self.metadata,
        }


class BaseParser:
    """Base class for code parsers"""

    LANGUAGE = "unknown"
    EXTENSIONS = []

    def __init__(self, file_path: str, content: str):
        self.file_path = file_path
        self.content = content
        self.lines = content.split('\n')

    def parse(self) -> FileAnalysis:
        """Parse the file and return analysis"""
        raise NotImplementedError

    def _extract_docstring(self, start_line: int, end_line: int) -> Optional[str]:
        """Extract docstring from a block of code"""
        # Simple heuristic: look for string literals at the beginning
        if start_line < len(self.lines):
            line = self.lines[start_line].strip()
            if line.startswith('"""') or line.startswith("'''"):
                # Multi-line docstring
                if line.count('"""') == 2 or line.count("'''") == 2:
                    return line.strip('"\'')
                # Find closing
                for i in range(start_line, min(end_line, len(self.lines))):
                    if '"""' in self.lines[i] or "'''" in self.lines[i]:
                        return '\n'.join(self.lines[start_line:i+1]).strip('"\'')
        return None


class PythonParser(BaseParser):
    """Parser for Python files"""

    LANGUAGE = "python"
    EXTENSIONS = ['.py', '.pyw', '.pyi']

    def parse(self) -> FileAnalysis:
        """Parse Python file using AST"""
        analysis = FileAnalysis(
            file_path=self.file_path,
            language=self.LANGUAGE,
            lines_of_code=len(self.lines),
        )

        try:
            tree = ast.parse(self.content)
        except SyntaxError:
            return analysis

        # Calculate complexity
        analysis.complexity_score = self._calculate_complexity(tree)

        # Extract imports
        analysis.imports = self._extract_imports(tree)

        # Extract symbols
        for node in ast.iter_child_nodes(tree):
            symbol = self._process_node(node, None)
            if symbol:
                analysis.symbols.append(symbol)

        return analysis

    def _calculate_complexity(self, tree: ast.AST) -> float:
        """Calculate cyclomatic complexity"""
        complexity = 1
        for node in ast.walk(tree):
            if isinstance(node, (ast.If, ast.While, ast.For, ast.ExceptHandler,
                               ast.With, ast.Assert, ast.comprehension)):
                complexity += 1
            elif isinstance(node, ast.BoolOp):
                complexity += len(node.values) - 1
        return complexity

    def _extract_imports(self, tree: ast.AST) -> List[str]:
        """Extract import statements"""
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                for alias in node.names:
                    imports.append(f"{module}.{alias.name}" if module else alias.name)
        return imports

    def _process_node(self, node: ast.AST, parent: Optional[str]) -> Optional[CodeSymbol]:
        """Process an AST node and create a CodeSymbol"""
        if isinstance(node, ast.ClassDef):
            symbol = CodeSymbol(
                name=node.name,
                symbol_type=SymbolType.CLASS,
                line_start=node.lineno,
                line_end=getattr(node, 'end_lineno', node.lineno),
                file_path=self.file_path,
                docstring=ast.get_docstring(node),
                parent=parent,
            )

            # Process class body
            for child in node.body:
                child_symbol = self._process_node(child, node.name)
                if child_symbol:
                    symbol.children.append(child_symbol.name)
                    # Store method separately
                    if child_symbol.symbol_type == SymbolType.FUNCTION:
                        child_symbol.symbol_type = SymbolType.METHOD

            return symbol

        elif isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
            # Build signature
            args = []
            for arg in node.args.args:
                arg_str = arg.arg
                if arg.annotation:
                    arg_str += f": {ast.unparse(arg.annotation)}"
                args.append(arg_str)

            signature = f"{node.name}({', '.join(args)})"
            if node.returns:
                signature += f" -> {ast.unparse(node.returns)}"

            return CodeSymbol(
                name=node.name,
                symbol_type=SymbolType.FUNCTION,
                line_start=node.lineno,
                line_end=getattr(node, 'end_lineno', node.lineno),
                file_path=self.file_path,
                docstring=ast.get_docstring(node),
                signature=signature,
                parent=parent,
            )

        elif isinstance(node, ast.Assign):
            # Check for constants (ALL_CAPS)
            for target in node.targets:
                if isinstance(target, ast.Name):
                    if target.id.isupper():
                        return CodeSymbol(
                            name=target.id,
                            symbol_type=SymbolType.CONSTANT,
                            line_start=node.lineno,
                            line_end=getattr(node, 'end_lineno', node.lineno),
                            file_path=self.file_path,
                            parent=parent,
                        )
                    else:
                        return CodeSymbol(
                            name=target.id,
                            symbol_type=SymbolType.VARIABLE,
                            line_start=node.lineno,
                            line_end=getattr(node, 'end_lineno', node.lineno),
                            file_path=self.file_path,
                            parent=parent,
                        )

        return None


class JavaScriptParser(BaseParser):
    """Parser for JavaScript/TypeScript files"""

    LANGUAGE = "javascript"
    EXTENSIONS = ['.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs']

    # Regex patterns for JS/TS parsing
    PATTERNS = {
        'import': re.compile(r"import\s+(?:(\{[^}]+\})|(\*\s+as\s+\w+)|(\w+))\s+from\s+['\"]([^'\"]+)['\"]"),
        'require': re.compile(r"require\(['\"]([^'\"]+)['\"]\)"),
        'function': re.compile(r"(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(([^)]*)\)"),
        'arrow_function': re.compile(r"(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\(([^)]*)\)\s*=>"),
        'class': re.compile(r"(?:export\s+)?class\s+(\w+)(?:\s+extends\s+(\w+))?"),
        'method': re.compile(r"(?:async\s+)?(\w+)\s*\(([^)]*)\)\s*\{"),
        'export': re.compile(r"export\s+(?:\{([^}]+)\}|(default)\s+(?:class|function|const|let|var)?\s*(\w+)?)"),
    }

    def parse(self) -> FileAnalysis:
        """Parse JavaScript/TypeScript file using regex"""
        analysis = FileAnalysis(
            file_path=self.file_path,
            language=self.LANGUAGE,
            lines_of_code=len(self.lines),
        )

        current_class = None
        brace_depth = 0

        for i, line in enumerate(self.lines, 1):
            # Track brace depth for scope
            brace_depth += line.count('{') - line.count('}')

            # Imports
            import_match = self.PATTERNS['import'].search(line)
            if import_match:
                analysis.imports.append(import_match.group(4))

            require_match = self.PATTERNS['require'].search(line)
            if require_match:
                analysis.imports.append(require_match.group(1))

            # Class
            class_match = self.PATTERNS['class'].search(line)
            if class_match:
                current_class = class_match.group(1)
                symbol = CodeSymbol(
                    name=current_class,
                    symbol_type=SymbolType.CLASS,
                    line_start=i,
                    line_end=i,  # Will be updated
                    file_path=self.file_path,
                    signature=f"class {current_class}" + (f" extends {class_match.group(2)}" if class_match.group(2) else ""),
                )
                analysis.symbols.append(symbol)

            # Function
            func_match = self.PATTERNS['function'].search(line)
            if func_match:
                func_name = func_match.group(1)
                symbol = CodeSymbol(
                    name=func_name,
                    symbol_type=SymbolType.METHOD if current_class and brace_depth > 0 else SymbolType.FUNCTION,
                    line_start=i,
                    line_end=i,
                    file_path=self.file_path,
                    signature=f"function {func_name}({func_match.group(2)})",
                    parent=current_class if brace_depth > 0 else None,
                )
                analysis.symbols.append(symbol)

            # Arrow function
            arrow_match = self.PATTERNS['arrow_function'].search(line)
            if arrow_match:
                func_name = arrow_match.group(1)
                symbol = CodeSymbol(
                    name=func_name,
                    symbol_type=SymbolType.FUNCTION,
                    line_start=i,
                    line_end=i,
                    file_path=self.file_path,
                    signature=f"{func_name} = ({arrow_match.group(2)}) =>",
                )
                analysis.symbols.append(symbol)

            # Exports
            export_match = self.PATTERNS['export'].search(line)
            if export_match:
                if export_match.group(1):  # Named exports
                    exports = [e.strip().split()[0] for e in export_match.group(1).split(',')]
                    analysis.exports.extend(exports)
                elif export_match.group(2):  # Default export
                    analysis.exports.append('default')

        # Estimate complexity
        analysis.complexity_score = self._estimate_complexity()

        return analysis

    def _estimate_complexity(self) -> float:
        """Estimate code complexity"""
        complexity = 1
        for line in self.lines:
            complexity += len(re.findall(r'\b(if|else|for|while|switch|case|catch|&&|\|\|)\b', line))
        return complexity


class GenericParser(BaseParser):
    """Generic parser for unsupported languages"""

    LANGUAGE = "generic"
    EXTENSIONS = []

    def parse(self) -> FileAnalysis:
        """Basic parsing for any file"""
        return FileAnalysis(
            file_path=self.file_path,
            language=self._detect_language(),
            lines_of_code=len(self.lines),
        )

    def _detect_language(self) -> str:
        """Detect language from file extension"""
        ext = Path(self.file_path).suffix.lower()
        language_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.jsx': 'javascript',
            '.tsx': 'typescript',
            '.java': 'java',
            '.go': 'go',
            '.rs': 'rust',
            '.c': 'c',
            '.cpp': 'cpp',
            '.h': 'c',
            '.hpp': 'cpp',
            '.rb': 'ruby',
            '.php': 'php',
            '.swift': 'swift',
            '.kt': 'kotlin',
            '.scala': 'scala',
            '.html': 'html',
            '.css': 'css',
            '.scss': 'scss',
            '.json': 'json',
            '.yaml': 'yaml',
            '.yml': 'yaml',
            '.md': 'markdown',
            '.sql': 'sql',
            '.sh': 'shell',
            '.bash': 'shell',
        }
        return language_map.get(ext, 'unknown')


# Parser registry
PARSERS = {
    'python': PythonParser,
    'javascript': JavaScriptParser,
}


def get_parser(file_path: str, content: str) -> BaseParser:
    """
    Get appropriate parser for a file

    Args:
        file_path: Path to the file
        content: File content

    Returns:
        Parser instance
    """
    ext = Path(file_path).suffix.lower()

    for parser_class in PARSERS.values():
        if ext in parser_class.EXTENSIONS:
            return parser_class(file_path, content)

    return GenericParser(file_path, content)