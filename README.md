# AI Search Algorithm Visualizer
## Python Flask Backend + HTML/JS Frontend

---

## Project Structure

```
ai-search-visualizer/
├── app.py            ← Python backend (Flask)
├── index.html        ← Frontend (open in browser)
├── requirements.txt
└── README.md
```

---

## 1. Install Dependencies

```bash
pip install flask flask-cors
# or:
pip install -r requirements.txt
```

Requires **Python 3.8+**.

---

## 2. Run the Backend

```bash
python app.py
```

You should see:
```
=======================================================
  AI Search Algorithm Visualizer — Python Backend
=======================================================
  Server running at: http://localhost:5000
=======================================================
```

---

## 3. Open the Frontend

Open `index.html` in your browser. The green dot in the top-right confirms the backend is connected.

> **Note:** You must keep `python app.py` running while using the app.

---

## Algorithms Implemented in Python

### Uninformed (Blind) Search
| Algorithm | Complete | Optimal | Time | Space |
|-----------|----------|---------|------|-------|
| BFS | Yes | Yes* | O(b^d) | O(b^d) |
| DFS | No | No | O(b^m) | O(bm) |
| DLS | No | No | O(b^l) | O(bl) |
| IDDFS | Yes | Yes* | O(b^d) | O(bd) |
| UCS | Yes | Yes | O(b^(1+C/ε)) | O(b^(1+C/ε)) |

### Informed (Heuristic) Search
| Algorithm | Complete | Optimal | Heuristic |
|-----------|----------|---------|-----------|
| Greedy Best-First | No | No | h(n) |
| A* | Yes | Yes | g(n)+h(n) |
| Hill Climbing | No | No | h(n) + restarts |
| Beam Search | No | No | h(n), width W |

---

## API Endpoints

### `POST /api/run`
Run a search algorithm. Returns animation frames.

**Request body:**
```json
{
  "algorithm": "astar",
  "grid": [[0,0,1,...], ...],
  "start": [5, 2],
  "goal": [5, 22],
  "diagonal": false,
  "heuristic": "manhattan",
  "dls_limit": 10,
  "beam_width": 3
}
```

**Response:**
```json
{
  "frames": [
    {"visited": [[5,2]], "frontier": [], "path": [], "done": false, "found": false},
    ...
  ],
  "total_frames": 142,
  "server_time": 0.0021,
  "algorithm": "astar"
}
```

### `POST /api/maze`
Generate a maze using Recursive Backtracker.

**Request:** `{"rows": 25, "cols": 25}`

**Response:** `{"grid": [...], "start": [1,1], "goal": [23,23], "rows": 25, "cols": 25}`

---

## Features

- **9 algorithms** implemented cleanly in Python
- **Step-by-step animation** with adjustable speed
- **Manual stepping** (frame-by-frame)
- **Maze generator** (Recursive Backtracker, server-side)
- **3 heuristics**: Manhattan, Euclidean, Chebyshev
- **Diagonal movement** toggle
- **Adjustable grid size** (10×10 to 45×45)
- **Live stats**: nodes expanded, frontier size, path cost, server computation time
- **Algorithm complexity** card per algorithm
- **Algorithm log** with real-time events
