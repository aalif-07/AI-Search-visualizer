"""
AI Search Algorithm Visualizer — Tree Edition
==============================================
Python/Flask backend. All algorithm logic lives here.
Each algorithm builds a SEARCH TREE and returns:
  - tree_nodes[]: every node created (id, label, parent_id, cost, h, depth)
  - tree_edges[]:  edges (from_id → to_id)
  - steps[]:       animation frames

Run:
    pip install flask flask-cors
    python app.py
Then open index.html in your browser.
"""

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import heapq, math, random, time

app = Flask(__name__, static_folder=".")
CORS(app)

# ─────────────────────────────────────────────
#  TREE NODE
# ─────────────────────────────────────────────

class TreeNode:
    """One node in the SEARCH TREE (distinct from problem graph node)."""
    _counter = 0

    def __init__(self, label, parent_id=None, cost=0.0, h=0.0, depth=0):
        TreeNode._counter += 1
        self.id        = TreeNode._counter
        self.label     = label
        self.parent_id = parent_id
        self.cost      = cost          # g(n)
        self.h         = h             # h(n)
        self.f         = cost + h      # f(n)
        self.depth     = depth

    def to_dict(self):
        return {"id": self.id, "label": self.label,
                "parent_id": self.parent_id,
                "cost": round(self.cost, 2),
                "h":    round(self.h,    2),
                "f":    round(self.f,    2),
                "depth": self.depth}


class Step:
    """One animation frame sent to the frontend."""
    def __init__(self, action, node_id, frontier_ids=None,
                 visited_ids=None, path_ids=None, message=""):
        self.action       = action   # expand|add_frontier|solution|fail
        self.node_id      = node_id
        self.frontier_ids = frontier_ids or []
        self.visited_ids  = visited_ids  or []
        self.path_ids     = path_ids     or []
        self.message      = message

    def to_dict(self):
        return {"action": self.action, "node_id": self.node_id,
                "frontier_ids": self.frontier_ids,
                "visited_ids":  self.visited_ids,
                "path_ids":     self.path_ids,
                "message":      self.message}


# ─────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────

def build_graph(raw_nodes, raw_edges):
    adj   = {n["id"]: [] for n in raw_nodes}
    h_map = {n["id"]: float(n.get("h", 0)) for n in raw_nodes}
    for e in raw_edges:
        adj[e["from"]].append((e["to"],   float(e.get("cost", 1))))
        if not e.get("directed", False):
            adj[e["to"]].append((e["from"], float(e.get("cost", 1))))
    return adj, h_map


def trace_path(node_id, nodes_by_id):
    path, cur = [], node_id
    while cur is not None:
        path.append(cur)
        cur = nodes_by_id[cur].parent_id
    path.reverse()
    return path


def pack(all_nodes, all_edges, steps, found, goal_id, nodes_by_id, server_time=0):
    meta = {
        "found":         found,
        "nodes_created": len(all_nodes),
        "path":          trace_path(goal_id, nodes_by_id) if found and goal_id else [],
        "path_cost":     round(nodes_by_id[goal_id].cost, 2) if found and goal_id else None,
        "path_depth":    nodes_by_id[goal_id].depth        if found and goal_id else None,
        "server_time":   server_time,
    }
    return ([n.to_dict() for n in all_nodes],
            all_edges,
            [s.to_dict() for s in steps],
            meta)


# ─────────────────────────────────────────────
#  BFS
# ─────────────────────────────────────────────

def bfs(adj, h_map, start, goal):
    root = TreeNode(start, h=h_map.get(start, 0))
    nodes_by_id = {root.id: root}
    all_nodes, all_edges, steps = [root], [], []
    visited, queue = set(), [root]
    visited.add(start)
    visited_ids = []
    found, goal_id = False, None

    while queue:
        node = queue.pop(0)
        visited_ids.append(node.id)
        steps.append(Step("expand", node.id,
                          frontier_ids=[n.id for n in queue],
                          visited_ids=list(visited_ids),
                          message=f"BFS expand '{node.label}' depth={node.depth}"))
        if node.label == goal:
            path = trace_path(node.id, nodes_by_id)
            steps.append(Step("solution", node.id, path_ids=path,
                               visited_ids=list(visited_ids),
                               message=f"✓ Goal '{goal}' found! depth={node.depth}"))
            found, goal_id = True, node.id
            break
        for child_label, cost in adj.get(node.label, []):
            if child_label not in visited:
                visited.add(child_label)
                child = TreeNode(child_label, parent_id=node.id,
                                 cost=node.cost+cost, h=h_map.get(child_label, 0),
                                 depth=node.depth+1)
                all_nodes.append(child); nodes_by_id[child.id] = child
                all_edges.append({"from": node.id, "to": child.id})
                queue.append(child)
                steps.append(Step("add_frontier", child.id,
                                  frontier_ids=[n.id for n in queue],
                                  visited_ids=list(visited_ids),
                                  message=f"Enqueue '{child_label}'"))
    if not found:
        steps.append(Step("fail", -1, visited_ids=list(visited_ids), message="No path found."))
    return pack(all_nodes, all_edges, steps, found, goal_id, nodes_by_id)


# ─────────────────────────────────────────────
#  DFS
# ─────────────────────────────────────────────

def dfs(adj, h_map, start, goal):
    root = TreeNode(start, h=h_map.get(start, 0))
    nodes_by_id = {root.id: root}
    all_nodes, all_edges, steps = [root], [], []
    visited, stack = set(), [root]
    visited_ids = []
    found, goal_id = False, None

    while stack:
        node = stack.pop()
        if node.label in visited:
            continue
        visited.add(node.label)
        visited_ids.append(node.id)
        steps.append(Step("expand", node.id,
                          frontier_ids=[n.id for n in stack],
                          visited_ids=list(visited_ids),
                          message=f"DFS expand '{node.label}' depth={node.depth}"))
        if node.label == goal:
            path = trace_path(node.id, nodes_by_id)
            steps.append(Step("solution", node.id, path_ids=path,
                               visited_ids=list(visited_ids),
                               message=f"✓ Goal '{goal}' found! depth={node.depth}"))
            found, goal_id = True, node.id
            break
        for child_label, cost in reversed(adj.get(node.label, [])):
            if child_label not in visited:
                child = TreeNode(child_label, parent_id=node.id,
                                 cost=node.cost+cost, h=h_map.get(child_label, 0),
                                 depth=node.depth+1)
                all_nodes.append(child); nodes_by_id[child.id] = child
                all_edges.append({"from": node.id, "to": child.id})
                stack.append(child)
                steps.append(Step("add_frontier", child.id,
                                  frontier_ids=[n.id for n in stack],
                                  visited_ids=list(visited_ids),
                                  message=f"Push '{child_label}' to stack"))
    if not found:
        steps.append(Step("fail", -1, visited_ids=list(visited_ids), message="No path found."))
    return pack(all_nodes, all_edges, steps, found, goal_id, nodes_by_id)


# ─────────────────────────────────────────────
#  DLS
# ─────────────────────────────────────────────

def dls(adj, h_map, start, goal, limit=5):
    root = TreeNode(start, h=h_map.get(start, 0))
    nodes_by_id = {root.id: root}
    all_nodes, all_edges, steps = [root], [], []
    found, goal_id = False, None
    visited_on_path = []   # path stack for backtracking display

    def _recurse(node):
        nonlocal found, goal_id
        visited_on_path.append(node.id)
        steps.append(Step("expand", node.id,
                          visited_ids=list(visited_on_path),
                          message=f"DLS expand '{node.label}' depth={node.depth}/{limit}"))
        if node.label == goal:
            path = trace_path(node.id, nodes_by_id)
            steps.append(Step("solution", node.id, path_ids=path,
                               visited_ids=list(visited_on_path),
                               message=f"✓ Goal '{goal}' at depth {node.depth}!"))
            found, goal_id = True, node.id
            return
        if node.depth >= limit:
            steps.append(Step("expand", node.id, visited_ids=list(visited_on_path),
                               message=f"Depth limit {limit} hit at '{node.label}'"))
            visited_on_path.pop()
            return
        path_labels = {nodes_by_id[i].label for i in visited_on_path}
        for child_label, cost in adj.get(node.label, []):
            if child_label not in path_labels:
                child = TreeNode(child_label, parent_id=node.id,
                                 cost=node.cost+cost, h=h_map.get(child_label, 0),
                                 depth=node.depth+1)
                all_nodes.append(child); nodes_by_id[child.id] = child
                all_edges.append({"from": node.id, "to": child.id})
                _recurse(child)
                if found: return
        visited_on_path.pop()

    _recurse(root)
    if not found:
        steps.append(Step("fail", -1, message=f"No path within depth {limit}."))
    return pack(all_nodes, all_edges, steps, found, goal_id, nodes_by_id)


# ─────────────────────────────────────────────
#  IDDFS
# ─────────────────────────────────────────────

def iddfs(adj, h_map, start, goal, max_depth=12):
    all_nodes, all_edges, all_steps = [], [], []
    found, goal_id = False, None
    nodes_by_id = {}

    for limit in range(max_depth + 1):
        TreeNode._counter = 0
        all_nodes.clear(); all_edges.clear(); nodes_by_id.clear()

        root = TreeNode(start, h=h_map.get(start, 0))
        all_nodes.append(root); nodes_by_id[root.id] = root
        iter_steps = []
        iter_steps.append(Step("expand", root.id, message=f"── IDDFS limit={limit} ──"))
        on_path = []

        def _rec(node):
            nonlocal found, goal_id
            on_path.append(node.id)
            iter_steps.append(Step("expand", node.id,
                                   visited_ids=list(on_path),
                                   message=f"Expand '{node.label}' depth={node.depth} limit={limit}"))
            if node.label == goal:
                path = trace_path(node.id, nodes_by_id)
                iter_steps.append(Step("solution", node.id, path_ids=path,
                                        visited_ids=list(on_path),
                                        message=f"✓ Goal '{goal}' found at depth {node.depth}!"))
                found, goal_id = True, node.id
                return
            if node.depth >= limit:
                on_path.pop(); return
            path_labels = {nodes_by_id[i].label for i in on_path}
            for cl, cost in adj.get(node.label, []):
                if cl not in path_labels:
                    child = TreeNode(cl, parent_id=node.id,
                                     cost=node.cost+cost, h=h_map.get(cl, 0),
                                     depth=node.depth+1)
                    all_nodes.append(child); nodes_by_id[child.id] = child
                    all_edges.append({"from": node.id, "to": child.id})
                    _rec(child)
                    if found: return
            on_path.pop()

        _rec(root)
        all_steps.extend(iter_steps)
        if found: break
        if len(all_steps) > 2000: break  # safety cap

    if not found:
        all_steps.append(Step("fail", -1, message="No path within max depth."))
    return pack(all_nodes, all_edges, all_steps, found, goal_id, nodes_by_id)


# ─────────────────────────────────────────────
#  UCS
# ─────────────────────────────────────────────

def ucs(adj, h_map, start, goal):
    root = TreeNode(start, h=h_map.get(start, 0))
    nodes_by_id = {root.id: root}
    all_nodes, all_edges, steps = [root], [], []
    visited, visited_ids = set(), []
    found, goal_id, ctr = False, None, 0
    pq = [(0.0, ctr, root)]

    while pq:
        g, _, node = heapq.heappop(pq)
        if node.label in visited: continue
        visited.add(node.label); visited_ids.append(node.id)
        steps.append(Step("expand", node.id,
                          frontier_ids=[n.id for (_, _, n) in pq],
                          visited_ids=list(visited_ids),
                          message=f"UCS expand '{node.label}' g={g:.2f}"))
        if node.label == goal:
            path = trace_path(node.id, nodes_by_id)
            steps.append(Step("solution", node.id, path_ids=path,
                               visited_ids=list(visited_ids),
                               message=f"✓ Goal '{goal}'! cost={g:.2f}"))
            found, goal_id = True, node.id; break
        for cl, cost in adj.get(node.label, []):
            if cl not in visited:
                new_g = node.cost + cost
                child = TreeNode(cl, parent_id=node.id,
                                 cost=new_g, h=h_map.get(cl, 0), depth=node.depth+1)
                all_nodes.append(child); nodes_by_id[child.id] = child
                all_edges.append({"from": node.id, "to": child.id})
                ctr += 1; heapq.heappush(pq, (new_g, ctr, child))
                steps.append(Step("add_frontier", child.id,
                                  frontier_ids=[n.id for (_, _, n) in pq],
                                  visited_ids=list(visited_ids),
                                  message=f"Enqueue '{cl}' g={new_g:.2f}"))
    if not found:
        steps.append(Step("fail", -1, visited_ids=list(visited_ids), message="No path found."))
    return pack(all_nodes, all_edges, steps, found, goal_id, nodes_by_id)


# ─────────────────────────────────────────────
#  GREEDY BEST-FIRST
# ─────────────────────────────────────────────

def greedy(adj, h_map, start, goal):
    root = TreeNode(start, h=h_map.get(start, 0))
    nodes_by_id = {root.id: root}
    all_nodes, all_edges, steps = [root], [], []
    visited, visited_ids = set(), []
    found, goal_id, ctr = False, None, 0
    pq = [(root.h, ctr, root)]

    while pq:
        h_val, _, node = heapq.heappop(pq)
        if node.label in visited: continue
        visited.add(node.label); visited_ids.append(node.id)
        steps.append(Step("expand", node.id,
                          frontier_ids=[n.id for (_, _, n) in pq],
                          visited_ids=list(visited_ids),
                          message=f"Greedy expand '{node.label}' h={h_val:.2f}"))
        if node.label == goal:
            path = trace_path(node.id, nodes_by_id)
            steps.append(Step("solution", node.id, path_ids=path,
                               visited_ids=list(visited_ids),
                               message=f"✓ Goal '{goal}' found!"))
            found, goal_id = True, node.id; break
        for cl, cost in adj.get(node.label, []):
            if cl not in visited:
                child = TreeNode(cl, parent_id=node.id,
                                 cost=node.cost+cost, h=h_map.get(cl, 0), depth=node.depth+1)
                all_nodes.append(child); nodes_by_id[child.id] = child
                all_edges.append({"from": node.id, "to": child.id})
                ctr += 1; heapq.heappush(pq, (child.h, ctr, child))
                steps.append(Step("add_frontier", child.id,
                                  frontier_ids=[n.id for (_, _, n) in pq],
                                  visited_ids=list(visited_ids),
                                  message=f"Enqueue '{cl}' h={child.h:.2f}"))
    if not found:
        steps.append(Step("fail", -1, visited_ids=list(visited_ids), message="No path found."))
    return pack(all_nodes, all_edges, steps, found, goal_id, nodes_by_id)


# ─────────────────────────────────────────────
#  A*
# ─────────────────────────────────────────────

def astar(adj, h_map, start, goal):
    root = TreeNode(start, h=h_map.get(start, 0))
    nodes_by_id = {root.id: root}
    all_nodes, all_edges, steps = [root], [], []
    visited, visited_ids = set(), []
    found, goal_id, ctr = False, None, 0
    pq = [(root.f, ctr, root)]

    while pq:
        f_val, _, node = heapq.heappop(pq)
        if node.label in visited: continue
        visited.add(node.label); visited_ids.append(node.id)
        steps.append(Step("expand", node.id,
                          frontier_ids=[n.id for (_, _, n) in pq],
                          visited_ids=list(visited_ids),
                          message=f"A* expand '{node.label}' f={f_val:.2f} (g={node.cost:.2f}+h={node.h:.2f})"))
        if node.label == goal:
            path = trace_path(node.id, nodes_by_id)
            steps.append(Step("solution", node.id, path_ids=path,
                               visited_ids=list(visited_ids),
                               message=f"✓ Goal '{goal}'! f={f_val:.2f}"))
            found, goal_id = True, node.id; break
        for cl, cost in adj.get(node.label, []):
            if cl not in visited:
                new_g = node.cost + cost
                child = TreeNode(cl, parent_id=node.id,
                                 cost=new_g, h=h_map.get(cl, 0), depth=node.depth+1)
                all_nodes.append(child); nodes_by_id[child.id] = child
                all_edges.append({"from": node.id, "to": child.id})
                ctr += 1; heapq.heappush(pq, (child.f, ctr, child))
                steps.append(Step("add_frontier", child.id,
                                  frontier_ids=[n.id for (_, _, n) in pq],
                                  visited_ids=list(visited_ids),
                                  message=f"Enqueue '{cl}' f={child.f:.2f}"))
    if not found:
        steps.append(Step("fail", -1, visited_ids=list(visited_ids), message="No path found."))
    return pack(all_nodes, all_edges, steps, found, goal_id, nodes_by_id)


# ─────────────────────────────────────────────
#  HILL CLIMBING
# ─────────────────────────────────────────────

def hill_climbing(adj, h_map, start, goal):
    all_nodes, all_edges, steps = [], [], []
    nodes_by_id = {}
    visited_global = set()
    visited_ids = []
    found, goal_id = False, None

    def attempt(start_lbl, restart_n):
        nonlocal found, goal_id
        root = TreeNode(start_lbl, h=h_map.get(start_lbl, 0))
        all_nodes.append(root); nodes_by_id[root.id] = root
        if restart_n:
            steps.append(Step("expand", root.id, message=f"── Restart #{restart_n} from '{start_lbl}' ──"))
        node = root
        local_path = set()
        while True:
            if node.label in local_path: break
            local_path.add(node.label); visited_global.add(node.label)
            visited_ids.append(node.id)
            steps.append(Step("expand", node.id, visited_ids=list(visited_ids),
                               message=f"Hill: at '{node.label}' h={node.h:.2f}"))
            if node.label == goal:
                path = trace_path(node.id, nodes_by_id)
                steps.append(Step("solution", node.id, path_ids=path,
                                   visited_ids=list(visited_ids),
                                   message=f"✓ Goal '{goal}' found!"))
                found, goal_id = True, node.id; return
            nbrs = [(cl, c) for cl, c in adj.get(node.label, []) if cl not in local_path]
            if not nbrs:
                steps.append(Step("expand", node.id, visited_ids=list(visited_ids),
                                   message=f"Local optimum at '{node.label}'!"))
                break
            best_lbl, best_c = min(nbrs, key=lambda x: h_map.get(x[0], 0))
            child = TreeNode(best_lbl, parent_id=node.id,
                             cost=node.cost+best_c, h=h_map.get(best_lbl, 0),
                             depth=node.depth+1)
            all_nodes.append(child); nodes_by_id[child.id] = child
            all_edges.append({"from": node.id, "to": child.id})
            steps.append(Step("add_frontier", child.id, visited_ids=list(visited_ids),
                               message=f"Move to best neighbor '{best_lbl}' h={child.h:.2f}"))
            node = child

    attempt(start, 0)
    for r in range(1, 5):
        if found: break
        cands = [n for n in adj if n not in visited_global]
        if not cands: break
        attempt(random.choice(cands), r)

    if not found:
        steps.append(Step("fail", -1, visited_ids=list(visited_ids), message="Stuck. No path."))
    return pack(all_nodes, all_edges, steps, found, goal_id, nodes_by_id)


# ─────────────────────────────────────────────
#  BEAM SEARCH
# ─────────────────────────────────────────────

def beam_search(adj, h_map, start, goal, width=3):
    root = TreeNode(start, h=h_map.get(start, 0))
    nodes_by_id = {root.id: root}
    all_nodes, all_edges, steps = [root], [], []
    visited, visited_ids = {start}, [root.id]
    found, goal_id = False, None
    beam = [root]
    steps.append(Step("expand", root.id, frontier_ids=[root.id],
                      visited_ids=list(visited_ids),
                      message=f"Beam Search width={width}. Init: ['{start}']"))
    while beam and not found:
        next_level = []
        for node in beam:
            steps.append(Step("expand", node.id,
                              frontier_ids=[n.id for n in beam],
                              visited_ids=list(visited_ids),
                              message=f"Beam expand '{node.label}' h={node.h:.2f}"))
            if node.label == goal:
                path = trace_path(node.id, nodes_by_id)
                steps.append(Step("solution", node.id, path_ids=path,
                                   visited_ids=list(visited_ids),
                                   message=f"✓ Goal '{goal}' found!"))
                found, goal_id = True, node.id; break
            for cl, cost in adj.get(node.label, []):
                if cl not in visited:
                    child = TreeNode(cl, parent_id=node.id,
                                     cost=node.cost+cost, h=h_map.get(cl, 0),
                                     depth=node.depth+1)
                    all_nodes.append(child); nodes_by_id[child.id] = child
                    all_edges.append({"from": node.id, "to": child.id})
                    next_level.append(child)
        if found: break
        next_level.sort(key=lambda n: n.h)
        beam = next_level[:width]
        for n in beam:
            if n.label not in visited:
                visited.add(n.label); visited_ids.append(n.id)
        if beam:
            steps.append(Step("add_frontier", beam[0].id,
                              frontier_ids=[n.id for n in beam],
                              visited_ids=list(visited_ids),
                              message=f"Pruned to top-{width}: {[n.label for n in beam]}"))
    if not found:
        steps.append(Step("fail", -1, visited_ids=list(visited_ids), message="No path in beam."))
    return pack(all_nodes, all_edges, steps, found, goal_id, nodes_by_id)


# ─────────────────────────────────────────────
#  PRESET GRAPHS
# ─────────────────────────────────────────────

PRESETS = {
    "simple": {
        "name": "Simple Textbook Tree",
        "nodes": [
            {"id":"A","h":6},{"id":"B","h":4},{"id":"C","h":4},
            {"id":"D","h":2},{"id":"E","h":3},{"id":"F","h":2},
            {"id":"G","h":1},{"id":"H","h":0}
        ],
        "edges": [
            {"from":"A","to":"B","cost":1,"directed":True},
            {"from":"A","to":"C","cost":2,"directed":True},
            {"from":"B","to":"D","cost":1,"directed":True},
            {"from":"B","to":"E","cost":3,"directed":True},
            {"from":"C","to":"F","cost":1,"directed":True},
            {"from":"C","to":"G","cost":4,"directed":True},
            {"from":"D","to":"H","cost":2,"directed":True},
            {"from":"E","to":"H","cost":1,"directed":True},
            {"from":"F","to":"H","cost":3,"directed":True},
        ],
        "start":"A","goal":"H"
    },
    "romania": {
        "name": "Romania Map (Classic AI)",
        "nodes": [
            {"id":"Arad","h":366},{"id":"Zerind","h":374},{"id":"Oradea","h":380},
            {"id":"Sibiu","h":253},{"id":"Fagaras","h":176},{"id":"Timisoara","h":329},
            {"id":"Lugoj","h":244},{"id":"Mehadia","h":241},{"id":"Drobeta","h":242},
            {"id":"Craiova","h":160},{"id":"Pitesti","h":98},{"id":"Rimnicu","h":193},
            {"id":"Bucharest","h":0},{"id":"Giurgiu","h":77},{"id":"Urziceni","h":80},
        ],
        "edges": [
            {"from":"Arad","to":"Zerind","cost":75,"directed":True},
            {"from":"Arad","to":"Sibiu","cost":140,"directed":True},
            {"from":"Arad","to":"Timisoara","cost":118,"directed":True},
            {"from":"Zerind","to":"Oradea","cost":71,"directed":True},
            {"from":"Oradea","to":"Sibiu","cost":151,"directed":True},
            {"from":"Sibiu","to":"Fagaras","cost":99,"directed":True},
            {"from":"Sibiu","to":"Rimnicu","cost":80,"directed":True},
            {"from":"Timisoara","to":"Lugoj","cost":111,"directed":True},
            {"from":"Lugoj","to":"Mehadia","cost":70,"directed":True},
            {"from":"Mehadia","to":"Drobeta","cost":75,"directed":True},
            {"from":"Drobeta","to":"Craiova","cost":120,"directed":True},
            {"from":"Craiova","to":"Pitesti","cost":138,"directed":True},
            {"from":"Craiova","to":"Rimnicu","cost":146,"directed":True},
            {"from":"Rimnicu","to":"Pitesti","cost":97,"directed":True},
            {"from":"Fagaras","to":"Bucharest","cost":211,"directed":True},
            {"from":"Pitesti","to":"Bucharest","cost":101,"directed":True},
            {"from":"Bucharest","to":"Giurgiu","cost":90,"directed":True},
            {"from":"Bucharest","to":"Urziceni","cost":85,"directed":True},
        ],
        "start":"Arad","goal":"Bucharest"
    },
    "maze": {
        "name": "Maze Graph",
        "nodes": [
            {"id":"S","h":7},{"id":"1","h":5},{"id":"2","h":6},
            {"id":"3","h":3},{"id":"4","h":4},{"id":"5","h":2},
            {"id":"6","h":3},{"id":"G","h":0}
        ],
        "edges": [
            {"from":"S","to":"1","cost":1,"directed":True},
            {"from":"S","to":"2","cost":2,"directed":True},
            {"from":"1","to":"3","cost":2,"directed":True},
            {"from":"2","to":"3","cost":1,"directed":True},
            {"from":"2","to":"4","cost":3,"directed":True},
            {"from":"3","to":"5","cost":1,"directed":True},
            {"from":"4","to":"6","cost":2,"directed":True},
            {"from":"5","to":"G","cost":2,"directed":True},
            {"from":"6","to":"G","cost":1,"directed":True},
            {"from":"1","to":"4","cost":4,"directed":True},
        ],
        "start":"S","goal":"G"
    }
}


def gen_random(n=8, branching=2):
    import string
    labels = list(string.ascii_uppercase[:min(n, 26)])
    nodes  = [{"id": l, "h": max(0, (len(labels)-1-i)+random.randint(-1,2))}
              for i, l in enumerate(labels)]
    nodes[-1]["h"] = 0
    edges, seen = [], set()
    for i in range(len(labels)-1):
        nc = random.randint(1, min(branching, len(labels)-i-1))
        for t in random.sample(labels[i+1:], nc):
            if (labels[i], t) not in seen:
                seen.add((labels[i], t))
                edges.append({"from": labels[i], "to": t,
                               "cost": random.randint(1,5), "directed": True})
    return {"name": f"Random ({n} nodes)", "nodes": nodes, "edges": edges,
            "start": labels[0], "goal": labels[-1]}


# ─────────────────────────────────────────────
#  ROUTES
# ─────────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory(".", "index.html")

@app.route("/api/presets")
def get_presets():
    return jsonify({k: {"name": v["name"], "start": v["start"], "goal": v["goal"]}
                    for k, v in PRESETS.items()})

@app.route("/api/preset/<name>")
def get_preset(name):
    if name not in PRESETS:
        return jsonify({"error": "Not found"}), 404
    return jsonify(PRESETS[name])

@app.route("/api/random", methods=["POST"])
def random_route():
    d = request.get_json() or {}
    return jsonify(gen_random(
        max(4, min(int(d.get("nodes", 8)), 20)),
        max(1, min(int(d.get("branching", 2)), 4))
    ))

@app.route("/api/run", methods=["POST"])
def run_route():
    d          = request.get_json()
    algo       = d.get("algorithm", "bfs")
    raw_nodes  = d.get("nodes", [])
    raw_edges  = d.get("edges", [])
    start      = d.get("start", "")
    goal       = d.get("goal",  "")
    dls_limit  = int(d.get("dls_limit",  5))
    beam_width = int(d.get("beam_width", 3))

    if not start or not goal:
        return jsonify({"error": "start and goal required"}), 400

    adj, h_map = build_graph(raw_nodes, raw_edges)
    if start not in adj: return jsonify({"error": f"Start '{start}' not in graph"}), 400
    if goal  not in adj: return jsonify({"error": f"Goal '{goal}' not in graph"}),  400

    t0 = time.time()
    try:
        TreeNode._counter = 0
        dispatch = {"bfs":bfs,"dfs":dfs,"dls":dls,"iddfs":iddfs,
                    "ucs":ucs,"greedy":greedy,"astar":astar,
                    "hill":hill_climbing,"beam":beam_search}
        if algo not in dispatch:
            return jsonify({"error": f"Unknown algorithm: {algo}"}), 400
        if algo == "dls":
            nodes, edges, steps, meta = dls(adj, h_map, start, goal, dls_limit)
        elif algo == "beam":
            nodes, edges, steps, meta = beam_search(adj, h_map, start, goal, beam_width)
        else:
            nodes, edges, steps, meta = dispatch[algo](adj, h_map, start, goal)
    except RecursionError:
        return jsonify({"error": "Recursion limit hit. Use a smaller graph."}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    meta["server_time"] = round(time.time() - t0, 4)
    return jsonify({"tree_nodes": nodes, "tree_edges": edges,
                    "steps": steps, "meta": meta})


if __name__ == "__main__":
    print("\n" + "="*50)
    print("  AI Search Visualizer — Tree Edition")
    print("  http://localhost:5000")
    print("="*50 + "\n")
    app.run(debug=True, port=5000)
