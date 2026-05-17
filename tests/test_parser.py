"""
Tests for code parser module
"""

import unittest
from codeindex_pro.parser import (
    PythonParser,
    JavaScriptParser,
    get_parser,
    SymbolType,
)


class TestPythonParser(unittest.TestCase):
    """Test Python code parser"""

    def test_parse_simple_function(self):
        """Test parsing a simple function"""
        code = '''
def hello_world():
    """Say hello to the world."""
    print("Hello, World!")
'''
        parser = PythonParser("test.py", code)
        result = parser.parse()

        self.assertEqual(result.language, "python")
        self.assertEqual(len(result.symbols), 1)

        func = result.symbols[0]
        self.assertEqual(func.name, "hello_world")
        self.assertEqual(func.symbol_type, SymbolType.FUNCTION)
        self.assertEqual(func.docstring, "Say hello to the world.")

    def test_parse_class(self):
        """Test parsing a class with methods"""
        code = '''
class Calculator:
    """A simple calculator class."""

    def add(self, a: int, b: int) -> int:
        """Add two numbers."""
        return a + b

    def subtract(self, a, b):
        return a - b
'''
        parser = PythonParser("test.py", code)
        result = parser.parse()

        self.assertEqual(len(result.symbols), 1)

        cls = result.symbols[0]
        self.assertEqual(cls.name, "Calculator")
        self.assertEqual(cls.symbol_type, SymbolType.CLASS)
        self.assertEqual(cls.docstring, "A simple calculator class.")

    def test_parse_imports(self):
        """Test parsing import statements"""
        code = '''
import os
import sys
from collections import defaultdict
from typing import List, Dict
'''
        parser = PythonParser("test.py", code)
        result = parser.parse()

        self.assertIn("os", result.imports)
        self.assertIn("sys", result.imports)
        self.assertIn("collections.defaultdict", result.imports)
        self.assertIn("typing.List", result.imports)


class TestJavaScriptParser(unittest.TestCase):
    """Test JavaScript code parser"""

    def test_parse_function(self):
        """Test parsing a JavaScript function"""
        code = '''
function greet(name) {
    return `Hello, ${name}!`;
}

const add = (a, b) => a + b;
'''
        parser = JavaScriptParser("test.js", code)
        result = parser.parse()

        self.assertEqual(result.language, "javascript")
        self.assertTrue(len(result.symbols) >= 2)

    def test_parse_class(self):
        """Test parsing a JavaScript class"""
        code = '''
class Person {
    constructor(name) {
        this.name = name;
    }

    greet() {
        return `Hello, I'm ${this.name}`;
    }
}
'''
        parser = JavaScriptParser("test.js", code)
        result = parser.parse()

        class_symbols = [s for s in result.symbols if s.symbol_type == SymbolType.CLASS]
        self.assertEqual(len(class_symbols), 1)
        self.assertEqual(class_symbols[0].name, "Person")

    def test_parse_imports(self):
        """Test parsing ES6 imports"""
        code = '''
import React from 'react';
import { useState, useEffect } from 'react';
import * as utils from './utils';
const fs = require('fs');
'''
        parser = JavaScriptParser("test.js", code)
        result = parser.parse()

        self.assertIn("react", result.imports)
        self.assertIn("./utils", result.imports)
        self.assertIn("fs", result.imports)


class TestGetParser(unittest.TestCase):
    """Test parser selection"""

    def test_python_file(self):
        """Test selecting Python parser"""
        parser = get_parser("test.py", "")
        self.assertIsInstance(parser, PythonParser)

    def test_javascript_file(self):
        """Test selecting JavaScript parser"""
        parser = get_parser("test.js", "")
        self.assertIsInstance(parser, JavaScriptParser)

    def test_typescript_file(self):
        """Test selecting TypeScript parser"""
        parser = get_parser("test.ts", "")
        self.assertIsInstance(parser, JavaScriptParser)


if __name__ == "__main__":
    unittest.main()