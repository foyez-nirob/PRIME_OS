# PRIME OS — Interactive Operating System Simulator

> **An Educational Desktop Operating System Simulator**  
> Designed for Computer Science university instruction, demonstrating fundamental operating system concepts through interactive simulations, timeline progression, and visual state inspection.

---

## 1. Project Overview

**PRIME OS** is a desktop educational simulator built with Python and PySide6. It simulates operating system mechanisms in user-space without altering or monitoring physical host computer hardware.

### Planned Modules
1. **System Dashboard:** Simulated system metrics, module summaries, and quick navigation.
2. **Process Management:** Process Control Block (PCB) state machine (`New`, `Ready`, `Running`, `Terminated`), process creation, dispatching, and termination queues.
3. **CPU Scheduling:** FCFS, Non-preemptive SJF, Round Robin with configurable time quantum, interactive Gantt chart, and waiting/turnaround metrics.
4. **Contiguous Memory Management:** First-Fit, Best-Fit, and Worst-Fit allocation strategies, deallocation, block coalescing, and internal/external fragmentation tracking.
5. **Virtual Memory & Page Replacement:** FIFO and LRU page replacement algorithms, configurable frame slots, reference string analysis, and page fault analytics.
6. **Deadlock Avoidance:** Dijkstra's Banker's Algorithm with Allocation, Maximum, Need, and Available matrices, safe sequence evaluation, and resource request granting.
7. **Virtual File System (VFS):** In-memory hierarchical directory tree supporting `mkdir`, `touch`, `ls`, and `rm` with absolute host filesystem isolation.
8. **Disk Scheduling:** FCFS, SSTF, and SCAN (Elevator) disk head trajectory optimization with total head movement metrics.
9. **Protection & Security:** Simulated user roles (`root`, `student`, `guest`), group ownership, Unix-style permissions (`rwxr-xr--`), and access control validation.
10. **Command-Line Shell:** Integrated terminal emulator executing commands mapped directly to simulation modules (`ps`, `run`, `kill`, `mkdir`, `touch`, `ls`, `rm`, `help`, `clear`).

---

## 2. Approved Technology Stack

- **Core Language:** Python 3 (3.10+)
- **Desktop Graphical Interface:** PySide6 (Qt for Python)
- **Visualizations:** PyQtGraph / Matplotlib
- **Styling & Theming:** Qt Style Sheets (QSS) with centralized light and dark design tokens
- **Persistence:** SQLite 3 (reserved strictly for user settings and simulation run history)
- **Automated Testing:** pytest
- **Version Control:** Git

---

## 3. Project Architecture

PRIME OS enforces a strict layered architecture:
- **Presentation Layer (`ui/`):** Windows, sidebar, reusable components, and QSS themes. Contains zero algorithm logic.
- **Controller & Application Layer (`app/`):** Coordinates application lifecycle, page navigation, and theme toggling.
- **Core Algorithms Layer (`core/`):** Authentic operating system algorithms with **zero** PySide6 dependencies, ensuring pure testability.
- **Simulation Layer (`simulation/`):** Timeline clock, state history stack (`HistoryManager` for time-travel), and the uniform simulation engine lifecycle.
- **Data & Models Layer (`models/`, `data/`):** Domain models (PCB, memory partitions, page frames, disk tracks).

### Directory Structure
```
PRIME_OS/
├── app/                         # Application entrypoint and Qt lifecycle
│   ├── __init__.py
│   ├── main.py
│   └── application.py
├── ui/                          # Presentation layer
│   ├── __init__.py
│   ├── qt_compat.py             # Qt import and fallback layer
│   ├── main_window.py           # Application main window and stacked navigation
│   ├── pages/                   # Module views and placeholders
│   │   ├── __init__.py
│   │   ├── dashboard_page.py    # Primary system dashboard
│   │   └── module_placeholder_page.py  # Pending module blueprint views
│   ├── components/              # Reusable UI component library
│   │   ├── __init__.py
│   │   ├── sidebar.py           # 220px fixed navigation sidebar
│   │   ├── header.py            # Top breadcrumb and theme toggle header
│   │   ├── navigation_item.py   # Sidebar item with active/hover states
│   │   └── stat_card.py         # Standard metric card
│   └── themes/                  # Centralized theming engine
│       ├── __init__.py
│       ├── theme_manager.py     # Light/Dark theme switching engine
│       ├── light.qss            # Approved Light theme stylesheet
│       └── dark.qss             # Complementary Dark theme stylesheet
├── core/                        # Core OS algorithms (GUI-independent)
│   ├── process/                 # Process lifecycle & PCB
│   ├── scheduling/              # CPU scheduling algorithms
│   ├── memory/                  # Contiguous memory management
│   ├── page_replacement/       # Virtual paging algorithms
│   ├── deadlock/                # Banker's algorithm
│   ├── file_system/             # In-memory virtual filesystem
│   ├── disk/                    # Disk head scheduling
│   ├── security/                # Access control & permissions
│   └── shell/                   # Shell parser & dispatcher
├── simulation/                  # Simulation engine & time-travel
│   ├── __init__.py
│   ├── engine.py                # BaseSimulationEngine lifecycle contract
│   ├── timeline.py              # Discrete cycle timeline manager
│   └── history.py               # HistoryManager for state restoration
├── models/                      # Shared domain dataclasses
├── tests/                       # Automated pytest test suites
│   ├── __init__.py
│   ├── test_theme_manager.py
│   ├── test_simulation_foundation.py
│   └── test_application_foundation.py
├── data/                        # Persistent settings and presets (.gitkeep)
├── resources/icons/             # Local graphical assets (.gitkeep)
├── docs/                        # Project documentation (.gitkeep)
├── requirements.txt             # Project dependencies
├── .gitignore                   # Git exclusion configuration
├── AGENTS.md                    # Permanent development guidelines
├── PRIME_OS_SRS.md              # Software requirements specification
├── DEVELOPMENT_STATUS.md        # Real-time task tracker
└── README.md                    # This document
```

---

## 4. Setup and Installation (macOS)

### Prerequisites
- macOS 12+ (Apple Silicon or Intel)
- Python 3.10 or newer (tested with Python 3.13)
- Git

### 1. Clone or Navigate to the Repository
```bash
cd /path/to/PRIME_OS
```

### 2. Create and Activate the Virtual Environment
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

---

## 5. Running the Application

Ensure the virtual environment is activated, then run from the project root:

```bash
python -m app.main
```

### Application Features:
- **Responsive Layout:** 1200x800 default desktop window with 220px fixed left sidebar.
- **Sidebar Navigation:** Switch between Dashboard and all 10 planned OS modules.
- **Theme Switching:** Toggle between Light and Dark themes via the top-right header button or theme manager.
- **Dashboard Overview:** View simulated metrics and jump directly to any module blueprint card.
- **Safe Execution:** 100% user-space simulation; zero interference with host files or processes.

---

## 6. Running Automated Tests

Run the test suite using `pytest`:

```bash
pytest -v
```

Or using Python's standard library test runner:

```bash
python3 -m unittest discover tests
```

---

## 7. Operational Modules & Demonstrations

### Module 2: Process Management
- **PCB Modeling:** Complete lifecycle states (`New`, `Ready`, `Running`, `Terminated`).
- **Interactive Controls:** Modal creation, dispatching, state filtering, and termination confirmation.

### Module 3: CPU Scheduling
- **Algorithms:** First-Come First-Served (FCFS), Non-preemptive Shortest Job First (SJF), and Round Robin (RR) with configurable time quantum $q$.
- **Visualizations:** Custom vector `GanttChartWidget` with playhead scrub indicator and live core / ready queue tracking.

### Module 4: Contiguous Memory Management
- **Allocation Strategies:**
  - **First-Fit:** Scans free memory blocks in address order and allocates from the first block large enough.
  - **Best-Fit:** Searches all free blocks and chooses the smallest candidate block that satisfies the request, minimizing immediate residual hole size.
  - **Worst-Fit:** Searches all free blocks and allocates from the largest candidate block, leaving the largest possible residual hole.
- **Fragmentation Model & Assumptions:**
  - Under dynamic variable-sized partitioning, memory blocks are split to exact requested sizes, meaning **internal fragmentation is 0 by definition**.
  - **External Fragmentation** occurs when total free memory across separated holes is sufficient for a request, but no single contiguous free block is large enough.
  - Deallocation automatically coalesces adjacent free holes into larger contiguous blocks.
- **Demonstration (SRS 7.1):**
  - Click **"Load Demonstration (SRS 7.1)"** on the Memory page: sets total capacity to 1000 units, allocates A (100 u), B (200 u), C (150 u), and deallocates B.
  - Verifies that free memory is 750 u divided into two holes (200 u and 550 u). An allocation request for 300 u triggers external fragmentation analysis.

### Module 5: Virtual Memory & Page Replacement
- **Replacement Policies:**
  - **FIFO (First-In, First-Out):** Evicts the page that entered physical memory earliest. Crucially, a page hit does **not** alter the FIFO arrival queue.
  - **LRU (Least Recently Used):** Evicts the page that has not been referenced for the longest interval. Page hits update the page's recency timestamp.
- **Interactive Visualizer:**
  - Dynamic `PageFrameWidget` displaying slot resident states, hit/fault badges, and evicted pages.
  - Full playback controls (Reset, Prev, Play/Pause, Next, Speed slider) allowing step-by-step frame inspection.
  - Side-by-side FIFO vs LRU comparison modal.
- **Demonstration (SRS 7.2):**
  - Reference sequence: `7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2` with 3 frames.
  - **FIFO Result:** Exactly 10 page faults, 3 page hits (23.1% hit ratio).
  - **LRU Result:** Exactly 9 page faults, 4 page hits (30.8% hit ratio).

### Module 6: Deadlock Avoidance (Banker's Algorithm)
- **Data Structures:** Allocation Matrix, Maximum Matrix, Need Matrix, Available Vector.
- **Safety Algorithm:** Derives valid safe sequences and flags unsafe deadlock states.
- **Resource Requests:** Validates dynamic resource requests with speculative allocation and rollback upon denial.

### Module 7: Virtual File System (VFS)
- **In-Memory Directory Tree:** Hierarchical node structure (`root`, directories, files) isolated 100% in user-space.
- **Operations:** `mkdir`, `touch`, `ls`, `cd`, `cat`, `write`, `rm`, `rmdir`, and rename with path resolution.

### Module 8: Disk Scheduling
- **Algorithms:** FCFS, SSTF, SCAN, C-SCAN, LOOK, and C-LOOK.
- **Visualization:** `DiskTrajectoryWidget` plotting 2D seek movements, total cylinder head travel, and average seek metrics.
- **Comparison:** Multi-algorithm evaluation identifying optimal scheduling policies for given workloads.

### Module 9: Protection and Security
- **Identity & Access Management:** User accounts, group memberships, and role-based access control.
- **Permissions:** 9-bit Unix permission model (Owner, Group, Others with `rwx` bits, symbolic and octal representations).
- **Authorization Engine:** Strict owner/group/others precedence evaluation, root administrative overrides, and audit logging.

### Module 10: Command-Line Shell
- **Interactive CLI:** Terminal emulator directly connected to simulated OS core modules without modifying host files or processes.
- **Command Set:**
  | Command | Syntax / Usage | Description |
  |---|---|---|
  | `help` | `help [command]` | Display command guide or detailed manual for a specific command |
  | `clear` | `clear` | Clear the terminal window buffer |
  | `history` | `history` | List previous commands in the current session |
  | `exit` | `exit` | Reset the shell session |
  | `ps` | `ps` | List simulated processes, PIDs, states, and burst times |
  | `run` | `run --name <n> --burst <b> [--arrival <a>] [--priority <p>]` | Create and submit a process to ProcessManager |
  | `kill` | `kill <pid>` | Terminate an active or ready process by PID |
  | `pwd` | `pwd` | Print current simulated working directory |
  | `ls` | `ls [path]` | List files and subdirectories in virtual directory |
  | `cd` | `cd <path>` | Change virtual working directory |
  | `mkdir` | `mkdir <path>` | Create a simulated directory |
  | `touch` | `touch <path>` | Create an empty simulated file |
  | `cat` | `cat <path>` | Display contents of a simulated file |
  | `write` | `write <path> <text>` | Write text content to a simulated file |
  | `rm` | `rm [-r] <path>` | Remove a file or directory |
  | `whoami` | `whoami` | Print username and role of active simulated user |
  | `security` | `security` | Display users, groups, and active session status |
  | `memory` | `memory` | Display memory utilization and partition statistics |
  | `disk` | `disk [fcfs\|sstf\|scan\|c-scan\|look\|c-look]` | Run disk head trajectory simulation |
  | `deadlock` | `deadlock` | Display Banker's Algorithm safety evaluation and vectors |

- **Example Session:**
  ```bash
  # Process lifecycle
  run --name web_browser --burst 8 --arrival 0 --priority 2
  ps
  kill 1

  # Virtual file system
  mkdir /projects
  cd /projects
  touch notes.txt
  write notes.txt Hello from PRIME OS Shell!
  cat notes.txt
  ls

  # System status
  whoami
  memory
  disk sstf
  deadlock
  ```

---

## 8. Development Guidelines

All contributors and AI coding agents must consult [`AGENTS.md`](file:///Users/foyezahmmednirob/Desktop/OS_Project/PRIME_OS/AGENTS.md) and adhere to [`PRIME_OS_SRS.md`](file:///Users/foyezahmmednirob/Desktop/OS_Project/PRIME_OS/PRIME_OS_SRS.md) as the absolute source of truth.
