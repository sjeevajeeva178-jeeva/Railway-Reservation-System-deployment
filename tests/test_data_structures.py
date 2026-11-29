import unittest
from data_structures import Queue, Stack, RailwayGraph


class DataStructureTests(unittest.TestCase):
    def test_queue_fifo(self):
        q = Queue()
        q.enqueue("first")
        q.enqueue("second")
        self.assertEqual(q.dequeue(), "first")
        self.assertEqual(q.dequeue(), "second")
        self.assertIsNone(q.dequeue())

    def test_stack_lifo(self):
        s = Stack()
        s.push("one")
        s.push("two")
        self.assertEqual(s.pop(), "two")
        self.assertEqual(s.pop(), "one")

    def test_bfs_path(self):
        graph = RailwayGraph({"A": ["B"], "B": ["A", "C"], "C": ["B"]})
        self.assertEqual(graph.bfs("A", "C"), ["A", "B", "C"])
        self.assertEqual(graph.bfs("A", "X"), [])


if __name__ == "__main__":
    unittest.main()
