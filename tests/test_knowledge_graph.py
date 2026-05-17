"""
Tests for knowledge graph module
"""

import unittest
import tempfile
import os
from codeindex_pro.knowledge_graph import (
    KnowledgeGraph,
    Node,
    Edge,
)


class TestKnowledgeGraph(unittest.TestCase):
    """Test knowledge graph functionality"""

    def setUp(self):
        """Set up test graph"""
        self.graph = KnowledgeGraph("/test/project")

        # Add test nodes
        self.file_node = Node(
            id="file:test.py",
            name="test.py",
            node_type="file",
            file_path="test.py",
            line_start=1,
            line_end=50,
        )
        self.graph.add_node(self.file_node)

        self.class_node = Node(
            id="class:test.py:Calculator",
            name="Calculator",
            node_type="class",
            file_path="test.py",
            line_start=5,
            line_end=30,
            docstring="A calculator class",
        )
        self.graph.add_node(self.class_node)

        self.func_node = Node(
            id="function:test.py:add",
            name="add",
            node_type="function",
            file_path="test.py",
            line_start=10,
            line_end=15,
            signature="def add(a, b)",
        )
        self.graph.add_node(self.func_node)

        # Add edges
        self.graph.add_edge(Edge(
            source="file:test.py",
            target="class:test.py:Calculator",
            relation_type="contains",
        ))
        self.graph.add_edge(Edge(
            source="class:test.py:Calculator",
            target="function:test.py:add",
            relation_type="contains",
        ))

    def test_add_node(self):
        """Test adding nodes"""
        self.assertEqual(len(self.graph.nodes), 3)
        self.assertIn("file:test.py", self.graph.nodes)

    def test_find_nodes_by_name(self):
        """Test finding nodes by name"""
        nodes = self.graph.find_nodes_by_name("Calculator")
        self.assertEqual(len(nodes), 1)
        self.assertEqual(nodes[0].node_type, "class")

    def test_find_nodes_by_type(self):
        """Test finding nodes by type"""
        files = self.graph.find_nodes_by_type("file")
        self.assertEqual(len(files), 1)

        functions = self.graph.find_nodes_by_type("function")
        self.assertEqual(len(functions), 1)

    def test_get_neighbors(self):
        """Test getting neighbor nodes"""
        neighbors = self.graph.get_neighbors("file:test.py", "contains")
        self.assertEqual(len(neighbors), 1)
        self.assertEqual(neighbors[0][0].name, "Calculator")

    def test_calculate_importance_scores(self):
        """Test importance score calculation"""
        self.graph.calculate_importance_scores()

        # All nodes should have scores
        for node in self.graph.nodes.values():
            self.assertGreaterEqual(node.importance_score, 0)
            self.assertLessEqual(node.importance_score, 1)

    def test_get_context_for_query(self):
        """Test getting context for query"""
        self.graph.calculate_importance_scores()
        context = self.graph.get_context_for_query("calculator")

        self.assertIn("nodes", context)
        self.assertIn("files", context)
        self.assertTrue(len(context["nodes"]) > 0)

    def test_save_and_load(self):
        """Test saving and loading graph"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            temp_path = f.name

        try:
            self.graph.save(temp_path)
            self.assertTrue(os.path.exists(temp_path))

            loaded = KnowledgeGraph.load(temp_path)
            self.assertEqual(len(loaded.nodes), 3)
            self.assertEqual(len(loaded.edges), 2)
        finally:
            os.unlink(temp_path)

    def test_generate_mermaid(self):
        """Test Mermaid diagram generation"""
        mermaid = self.graph.generate_mermaid()

        self.assertIn("graph TD", mermaid)
        self.assertIn("file:test.py", mermaid)
        self.assertIn("class:test.py:Calculator", mermaid)


class TestNode(unittest.TestCase):
    """Test Node dataclass"""

    def test_to_dict(self):
        """Test converting node to dictionary"""
        node = Node(
            id="test:1",
            name="Test",
            node_type="function",
            file_path="test.py",
        )

        d = node.to_dict()
        self.assertEqual(d["id"], "test:1")
        self.assertEqual(d["name"], "Test")
        self.assertEqual(d["type"], "function")


class TestEdge(unittest.TestCase):
    """Test Edge dataclass"""

    def test_to_dict(self):
        """Test converting edge to dictionary"""
        edge = Edge(
            source="a",
            target="b",
            relation_type="imports",
            weight=0.5,
        )

        d = edge.to_dict()
        self.assertEqual(d["source"], "a")
        self.assertEqual(d["target"], "b")
        self.assertEqual(d["relation_type"], "imports")
        self.assertEqual(d["weight"], 0.5)


if __name__ == "__main__":
    unittest.main()