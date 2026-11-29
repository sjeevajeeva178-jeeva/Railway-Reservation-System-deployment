from collections import deque


class Queue:
    """FIFO queue wrapper used for waitlist processing."""
    def __init__(self):
        self._items = deque()

    def enqueue(self, item):
        self._items.append(item)

    def dequeue(self):
        return self._items.popleft() if self._items else None

    def __len__(self):
        return len(self._items)

    def is_empty(self):
        return not self._items

    def to_list(self):
        return list(self._items)


class Stack:
    """LIFO stack for recent action history (in-memory demo history)."""
    def __init__(self, limit=15):
        self._items = []
        self.limit = limit

    def push(self, item):
        self._items.append(item)
        if len(self._items) > self.limit:
            self._items.pop(0)

    def pop(self):
        return self._items.pop() if self._items else None

    def items(self):
        return list(reversed(self._items))


class RailwayGraph:
    """Adjacency-list graph with breadth-first search (BFS)."""
    def __init__(self, adjacency=None):
        self.adjacency = adjacency or {}

    def _normalize(self, name):
        if not name:
            return ""
        name = name.split("(")[0].strip()
        for key in self.adjacency:
            if key.lower() == name.lower():
                return key
        return name

    def bfs(self, start, goal):
        s_norm = self._normalize(start)
        g_norm = self._normalize(goal)
        if s_norm not in self.adjacency or g_norm not in self.adjacency:
            return []
        queue = deque([(s_norm, [s_norm])])
        visited = {s_norm}
        while queue:
            node, path = queue.popleft()
            if node == g_norm:
                return path
            for neighbor in self.adjacency.get(node, []):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))
        return []

