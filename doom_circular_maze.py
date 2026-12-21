"""
doom_circular_maze.py — Doom-style first-person raycaster for CircularMaze.

Requires: pip install pygame
Controls : WASD / Arrow keys to move & turn
"""

from __future__ import annotations
import math
import sys
import pygame
from circular_maze import CircularMaze


# ----------------------------------------------------------------------
# 1. Convert Polar Maze -> 2D Cartesian Wall Segments
# ----------------------------------------------------------------------
def build_wall_segments(
    maze: CircularMaze, ring_thickness: float = 100.0, arc_subdivisions: int = 8
):
    """
    Converts cw_walls (radial) and out_walls (circular arcs) into 2D line segments.
    Returns list of ((x1, y1), (x2, y2), wall_type)
    """
    segments = []

    for r in range(maze.R):
        r_inner = r * ring_thickness
        r_outer = (r + 1) * ring_thickness
        n = maze.sectors[r]
        d_theta = 2 * math.pi / n

        # A. Radial walls (cw_walls)
        for s in range(n):
            if maze.cw_walls[r][s]:
                angle = (s + 1) * d_theta
                p1 = (r_inner * math.cos(angle), r_inner * math.sin(angle))
                p2 = (r_outer * math.cos(angle), r_outer * math.sin(angle))
                segments.append((p1, p2, "radial"))

        # B. Concentric curved walls (out_walls) approximated as line segments
        if r < maze.R - 1:
            for s in range(n):
                if maze.out_walls[r][s]:
                    a_start = s * d_theta
                    for k in range(arc_subdivisions):
                        a1 = a_start + (k / arc_subdivisions) * d_theta
                        a2 = a_start + ((k + 1) / arc_subdivisions) * d_theta
                        p1 = (r_outer * math.cos(a1), r_outer * math.sin(a1))
                        p2 = (r_outer * math.cos(a2), r_outer * math.sin(a2))
                        segments.append((p1, p2, "arc"))

    # C. Solid outer boundary of the entire maze
    outer_r = maze.R * ring_thickness
    total_segs = 48
    for i in range(total_segs):
        a1 = (i / total_segs) * 2 * math.pi
        a2 = ((i + 1) / total_segs) * 2 * math.pi
        p1 = (outer_r * math.cos(a1), outer_r * math.sin(a1))
        p2 = (outer_r * math.cos(a2), outer_r * math.sin(a2))
        segments.append((p1, p2, "outer"))

    return segments


# ----------------------------------------------------------------------
# 2. Ray-Segment Intersection Math
# ----------------------------------------------------------------------
def cast_ray(ox, oy, dx, dy, segments):
    """Returns (min_distance, wall_type) of the closest wall hit."""
    closest_t = float("inf")
    hit_type = None

    for (x1, y1), (x2, y2), wtype in segments:
        sx, sy = x2 - x1, y2 - y1
        denom = dx * sy - dy * sx
        if abs(denom) < 1e-8:
            continue  # Parallel

        t = ((x1 - ox) * sy - (y1 - oy) * sx) / denom
        u = ((x1 - ox) * dy - (y1 - oy) * dx) / denom

        if t > 0 and 0 <= u <= 1:
            if t < closest_t:
                closest_t = t
                hit_type = wtype

    return closest_t, hit_type


def cell_to_world(r, s, maze: CircularMaze, ring_thickness=100.0):
    """Get center (x, y) of a maze cell."""
    if r == 0 and maze.sectors[0] == 1:
        return 0.0, 0.0
    radius = (r + 0.5) * ring_thickness
    angle = (s + 0.5) * (2 * math.pi / maze.sectors[r])
    return radius * math.cos(angle), radius * math.sin(angle)


def world_to_cell(x, y, maze: CircularMaze, ring_thickness=100.0):
    """Convert (x, y) back to (ring, sector)."""
    dist = math.hypot(x, y)
    r = min(int(dist / ring_thickness), maze.R - 1)
    angle = math.atan2(y, x) % (2 * math.pi)
    s = int(angle / (2 * math.pi / maze.sectors[r])) % maze.sectors[r]
    return r, s


# ----------------------------------------------------------------------
# 3. Main Game Loop (Doom-Style Renderer + Minimap)
# ----------------------------------------------------------------------
def main():
    pygame.init()
    WIDTH, HEIGHT = 960, 600
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Circular Maze - Doom Raycaster")
    clock = pygame.time.Clock()

    # Create a slightly more interesting 4-ring maze
    sectors = [1, 6, 12, 12]
    cw_walls = [
        [False],
        [True, False, True, False, False, True],
        [False, True, False, True, False, False, True, False, True, False, False, True],
        [False, False, True, False, True, False, False, True, False, True, False, False],
    ]
    out_walls = [
        [False],
        [True, False, True, False, True, False],
        [False, True, True, False, True, False, True, True, False, True, False, True],
    ]
    maze = CircularMaze(sectors, cw_walls, out_walls)
    RING_THICKNESS = 100.0
    segments = build_wall_segments(maze, RING_THICKNESS)

    # Start player in outer ring, goal at center (0, 0)
    px, py = cell_to_world(3, 0, maze, RING_THICKNESS)
    pa = math.pi  # Facing inward toward center
    goal = (0, 0)

    FOV = math.pi / 3
    NUM_RAYS = 160
    STRIP_W = WIDTH // NUM_RAYS
    MOVE_SPEED = 140.0
    ROT_SPEED = 2.2
    PLAYER_RADIUS = 12.0

    # Wall colors (Doom-style shaded tones)
    COLORS = {
        "radial": (180, 60, 60),  # Brick red
        "arc": (120, 120, 140),  # Steel grey
        "outer": (80, 80, 100),  # Dark perimeter
    }

    while True:
        dt = clock.tick(60) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        # Input handling
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            pa -= ROT_SPEED * dt
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            pa += ROT_SPEED * dt

        move_dir = 0
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            move_dir = 1
        elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
            move_dir = -1

        if move_dir != 0:
            dx = math.cos(pa) * move_dir
            dy = math.sin(pa) * move_dir
            # Simple collision detection using raycast forward/backward
            hit_dist, _ = cast_ray(px, py, dx, dy, segments)
            step = MOVE_SPEED * dt
            if hit_dist > step + PLAYER_RADIUS:
                px += dx * step
                py += dy * step

        # --- RENDER 3D VIEW ---
        # Ceiling & Floor
        screen.fill((25, 25, 30), (0, 0, WIDTH, HEIGHT // 2))
        screen.fill((55, 50, 45), (0, HEIGHT // 2, WIDTH, HEIGHT // 2))

        for i in range(NUM_RAYS):
            ray_angle = (pa - FOV / 2) + (i / NUM_RAYS) * FOV
            rdx, rdy = math.cos(ray_angle), math.sin(ray_angle)
            dist, wtype = cast_ray(px, py, rdx, rdy, segments)

            # Fix fisheye effect
            dist *= math.cos(ray_angle - pa)
            if dist <= 0.1:
                dist = 0.1

            wall_h = min(HEIGHT * 2, int((RING_THICKNESS * 0.85 * HEIGHT) / dist))
            y_top = (HEIGHT - wall_h) // 2

            # Distance fog / shading
            base = COLORS.get(wtype, (150, 150, 150))
            shade = max(0.15, 1.0 - (dist / (RING_THICKNESS * maze.R * 1.1)))
            color = (int(base[0] * shade), int(base[1] * shade), int(base[2] * shade))

            pygame.draw.rect(screen, color, (i * STRIP_W, y_top, STRIP_W + 1, wall_h))

        # --- RENDER MINIMAP (Top-Left) ---
        map_cx, map_cy = 110, 110
        map_scale = 0.22
        pygame.draw.circle(
            screen,
            (15, 15, 20),
            (map_cx, map_cy),
            int(maze.R * RING_THICKNESS * map_scale) + 8,
        )

        # Draw shortest path using BFS
        cur_cell = world_to_cell(px, py, maze, RING_THICKNESS)
        path = maze.shortest_path(cur_cell, goal)
        if path and len(path) > 1:
            pts = []
            for r, s in path:
                wx, wy = cell_to_world(r, s, maze, RING_THICKNESS)
                pts.append((map_cx + wx * map_scale, map_cy + wy * map_scale))
            pygame.draw.lines(screen, (50, 220, 80), False, pts, 2)

        # Draw walls on minimap
        for (x1, y1), (x2, y2), _ in segments:
            p1 = (map_cx + x1 * map_scale, map_cy + y1 * map_scale)
            p2 = (map_cx + x2 * map_scale, map_cy + y2 * map_scale)
            pygame.draw.line(screen, (200, 200, 210), p1, p2, 1)

        # Draw player dot & facing direction
        p_mx = map_cx + px * map_scale
        p_my = map_cy + py * map_scale
        pygame.draw.circle(screen, (255, 200, 0), (int(p_mx), int(p_my)), 4)
        pygame.draw.line(
            screen,
            (255, 200, 0),
            (p_mx, p_my),
            (p_mx + math.cos(pa) * 12, p_my + math.sin(pa) * 12),
            2,
        )

        pygame.display.flip()


if __name__ == "__main__":
    main()
