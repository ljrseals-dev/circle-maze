"""
circular_maze.py — Polar / circular maze with BFS shortest-path solver.

Supports arbitrary sector counts per ring and correct angular-overlap
neighbor relationships between rings.
"""

from __future__ import annotations
from collections import deque
from typing import List, Tuple, Dict, Optional, Set
import math


class CircularMaze:
    """
    Circular (polar) maze represented as concentric rings.

    ring 0 is the innermost ring.
    Each ring r has `sectors[r]` cells numbered 0 .. sectors[r]-1.

    Walls:
      - cw_walls[r][s]  = True  → wall between sector s and (s+1) % sectors[r]
      - out_walls[r][s] = True  → wall between sector s of ring r and the outer ring
    """

    def __init__(
        self,
        sectors: List[int],
        cw_walls: List[List[bool]],
        out_walls: List[List[bool]],
    ):
        self.R = len(sectors)
        self.sectors = sectors
        self.cw_walls = cw_walls
        self.out_walls = out_walls
        self.theta = [2 * math.pi / s for s in sectors]

    # ------------------------------------------------------------------
    # Neighbour generation (angularly correct)
    # ------------------------------------------------------------------
    def neighbors(self, r: int, s: int) -> List[Tuple[int, int]]:
        """Return list of reachable (ring, sector) from (r, s)."""
        result: List[Tuple[int, int]] = []
        n = self.sectors[r]

        # Clockwise / counter-clockwise inside the same ring
        if not self.cw_walls[r][s]:
            result.append((r, (s + 1) % n))
        if not self.cw_walls[r][(s - 1) % n]:
            result.append((r, (s - 1) % n))

        # Inward
        if r > 0:
            for inner_s in self._overlapping_sectors(r, s, r - 1):
                if not self.out_walls[r - 1][inner_s]:
                    result.append((r - 1, inner_s))

        # Outward
        if r < self.R - 1:
            if not self.out_walls[r][s]:
                for outer_s in self._overlapping_sectors(r, s, r + 1):
                    result.append((r + 1, outer_s))

        return result

    def _overlapping_sectors(self, r_from: int, s: int, r_to: int) -> List[int]:
        """Return sector indices in ring r_to that angularly overlap sector s of ring r_from."""
        n_to = self.sectors[r_to]
        start = s * self.theta[r_from]
        end = (s + 1) * self.theta[r_from]

        result = []
        for t in range(n_to):
            t_start = t * self.theta[r_to]
            t_end = (t + 1) * self.theta[r_to]
            if max(start, t_start) < min(end, t_end) - 1e-12:
                result.append(t)
        return result

    # ------------------------------------------------------------------
    # Shortest path (BFS)
    # ------------------------------------------------------------------
    def shortest_path(
        self, start: Tuple[int, int], goal: Tuple[int, int]
    ) -> Optional[List[Tuple[int, int]]]:
        """
        Return the shortest path from start to goal as a list of (ring, sector),
        or None if unreachable.
        """
        if start == goal:
            return [start]

        queue = deque([start])
        parent: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {start: None}
        visited: Set[Tuple[int, int]] = {start}

        while queue:
            cur = queue.popleft()
            for nxt in self.neighbors(*cur):
                if nxt not in visited:
                    visited.add(nxt)
                    parent[nxt] = cur
                    if nxt == goal:
                        path = []
                        node = goal
                        while node is not None:
                            path.append(node)
                            node = parent[node]
                        path.reverse()
                        return path
                    queue.append(nxt)

        return None


# ----------------------------------------------------------------------
# Quick self-test
# ----------------------------------------------------------------------
if __name__ == "__main__":
    sectors = [1, 6, 12]
    cw_walls = [
        [False],
        [False] * 6,
        [False] * 12,
    ]
    out_walls = [
        [False],
        [True, False, True, False, True, False],
    ]

    maze = CircularMaze(sectors, cw_walls, out_walls)
    path = maze.shortest_path((2, 0), (0, 0))
    print("Path:", path)
