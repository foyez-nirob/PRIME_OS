# PRIME OS — Interactive Operating System Simulator
## Software Requirements Specification (SRS)

**Document Version:** 1.0.0  
**Status:** Approved Specification  
**Project Name:** PRIME OS  
**Project Title:** Interactive Operating System Simulator  
**Scope:** Educational Desktop Operating System Simulator (Not a real kernel or host OS replacement)  

---

## 1. Project Overview and Purpose

### 1.1 Purpose
**PRIME OS** is a desktop-based educational operating system simulator designed to help students, educators, and software engineers understand core operating system concepts through dynamic, visual, and interactive simulations. 

### 1.2 Nature of the System
PRIME OS is **an educational simulator running in user space**, not a real bare-metal operating system. It emulates fundamental OS mechanisms, algorithms, data structures, and state transitions within a desktop GUI environment.
- It does **not** manage actual computer hardware.
- It does **not** modify host files or system settings.
- All hardware metrics, processes, page frames, disk tracks, and files exist exclusively within the simulator's in-memory models.

### 1.3 Target Audience
- Computer Science undergraduate and graduate students learning operating systems.
- Instructors demonstrating scheduling, memory management, concurrency, and storage in lectures.
- Developers seeking intuitive visual comprehension of low-level algorithms.

---

## 2. Approved Technology Stack

The project strictly utilizes the following technology stack:

- **Programming Language:** Python 3 (3.10+)
- **Desktop Graphical Interface:** PySide6 (Qt for Python)
- **Visualizations and Charting:** PyQtGraph or Matplotlib (embedded via Qt canvas)
- **Styling and Theming:** Qt Style Sheets (QSS) with centralized design tokens
- **Persistence:** SQLite 3 (reserved strictly for persistent user settings, presets, or execution logs)
- **Version Control:** Git
- **Testing Framework:** pytest

> [!IMPORTANT]
> No additional libraries, external UI component packs, or heavy frameworks may be introduced without prior evaluation and explicit authorization.

---

## 3. Layered System Architecture

PRIME OS is architected into four decoupled layers to ensure algorithmic correctness, modularity, and comprehensive testability without launching the GUI.

```
┌────────────────────────────────────────────────────────────────────────┐
│                        1. Presentation Layer                           │
│  - PySide6 Application Shell, Sidebar Navigation, Central Stacked View │
│  - Module Pages, Reusable Component Library, QSS Theming Engine        │
│  - PyQtGraph / Matplotlib Canvas Embeds, Status Bar, Bottom Dock       │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Emits User Actions / Renders State
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                   2. Controller & Simulation Layer                     │
│  - Unified Simulation Controller (Play, Pause, Step Forward, Rewind)   │
│  - Tick Timer Engine & Speed Regulation                                │
│  - State History Manager (Deep-copy Snapshots / Reversible Time-Travel)│
│  - Shared Simulation State Coordinator                                 │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Dispatches Steps & Queries Logic
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                      3. Core Algorithms Layer                          │
│  - Pure Python OS Algorithms (Zero PySide6 Dependencies)               │
│  - CPU Schedulers (FCFS, SJF, RR), Memory Allocators (FF, BF, WF)      │
│  - Page Replacement (FIFO, LRU), Banker's Algorithm, Disk Schedulers   │
│  - Virtual In-Memory File System & Security Access Control Engine      │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Operates On
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        4. Data & Models Layer                          │
│  - Domain Models (PCB, MemoryBlock, PageFrame, Inode, DiskRequest)     │
│  - State Vectors & Matrices (Allocation, Max, Need, Available)         │
│  - SQLite Schema (for Optional Simulation Presets and Run History)     │
└────────────────────────────────────────────────────────────────────────┘
```

### 3.1 Proposed Directory Organization

The following directory layout reflects the architectural separation. *(Note: This is a proposed architectural blueprint; directories will be generated during implementation phases.)*

```
PRIME_OS/
├── AGENTS.md                    # Permanent agent instructions
├── PRIME_OS_SRS.md              # Official requirements & specifications
├── DEVELOPMENT_STATUS.md        # Real-time task and progress tracking
├── app/                         # Application entrypoint and Qt lifecycle
├── ui/
│   ├── pages/                   # Views for each of the 10 simulator modules
│   ├── components/              # Reusable UI widgets (cards, tables, controls)
│   └── themes/                  # QSS stylesheets and theme token definitions
├── core/
│   ├── process/                 # PCB model and lifecycle state machine
│   ├── scheduling/              # FCFS, SJF, and Round Robin algorithms
│   ├── memory/                  # Contiguous memory allocation (FF, BF, WF)
│   ├── page_replacement/       # FIFO and LRU page replacement algorithms
│   ├── deadlock/                # Banker's algorithm and safety matrices
│   ├── file_system/             # In-memory virtual hierarchical file system
│   ├── disk/                    # Disk scheduling algorithms (FCFS, SSTF, SCAN)
│   ├── security/                # Users, roles, permissions, access control
│   └── shell/                   # CLI command parser and module dispatcher
├── simulation/                  # Time-travel controller, timers, state snapshots
├── models/                      # Shared data models and state dataclasses
├── data/                        # SQLite storage and configuration presets
└── tests/                       # Automated pytest test suites
```

---

## 4. Functional Requirements & Module Specifications

PRIME OS comprises exactly ten (10) integrated functional modules.

### Module 1: System Dashboard
- **Simulated Information Display:** Displays simulated system statistics including total simulated processes, CPU utilization, virtual memory consumption, and disk status.
- **Module Summaries:** Interactive overview cards summarizing each active module's state.
- **Central Navigation:** Provides one-click sidebar/card routing to all simulator modules.
- **Strict Distinction:** All metrics must be visibly identified as *Simulated System Metrics*. The UI must never imply that it is monitoring the actual host machine's physical hardware.

### Module 2: Process Management
- **Process Control Block (PCB):** Tracks Process ID (PID), Process Name, Process State, Priority, Arrival Time, Burst Time, Program Counter, and Memory Bounds.
- **Process Creation & Termination:** Supports dynamic manual creation (specifying burst time and priority) and process killing/termination.
- **Process State Machine:** Models authentic transitions between four states:
  - `New`: Process being created.
  - `Ready`: In ready queue awaiting CPU scheduling.
  - `Running`: Actively executing on simulated CPU.
  - `Terminated`: Process execution complete or killed.
- **Visualization:** Visual state transition diagram and active Process Table.

### Module 3: CPU Scheduling
- **Supported Algorithms:**
  1. **First-Come, First-Served (FCFS):** Non-preemptive ordering by arrival time.
  2. **Shortest Job First (SJF):** Non-preemptive ordering by burst time.
  3. **Round Robin (RR):** Preemptive cyclic scheduling with configurable time quantum ($q$).
- **Gantt Chart Visualization:** Interactive, color-coded Gantt chart displaying execution intervals, time slices, and idle periods.
- **Performance Metrics:** Real-time computation and display of:
  - Waiting Time ($T_w$) per process and average $\bar{T}_w$.
  - Turnaround Time ($T_{ta}$) per process and average $\bar{T}_{ta}$.
  - Response Time ($T_r$) per process and average $\bar{T}_r$.

### Module 4: Contiguous Memory Management
- **Allocation Strategies:**
  1. **First-Fit:** Allocates the first free hole large enough.
  2. **Best-Fit:** Allocates the smallest free hole large enough.
  3. **Worst-Fit:** Allocates the largest available free hole.
- **Operations:** Allocation of memory to processes, deallocation/freeing upon completion, and coalescing of adjacent free partitions.
- **Fragmentation Tracking:**
  - Calculation and visual identification of **Internal Fragmentation** (wasted space within fixed partitions).
  - Calculation and visual identification of **External Fragmentation** (total unusable free memory scattered across blocks).
- **Visualization:** Interactive linear memory map displaying allocated process blocks, free blocks, and fragment tags.

### Module 5: Virtual Memory and Page Replacement
- **Supported Algorithms:**
  1. **FIFO (First-In, First-Out):** Replaces the oldest loaded page.
  2. **LRU (Least Recently Used):** Replaces the page unreferenced for the longest duration.
- **Page Frames:** Configurable physical frame capacity (e.g., 3 to 8 frames) and configurable reference string input (manual or randomized).
- **Hit/Fault Analytics:** Real-time tracking of Page Hits, Page Faults, Hit Ratio ($H$), and Fault Ratio ($F$).
- **Visualization:** Step-by-step matrix grid showing the chronological contents of each frame after every page reference, color-coding hits (green) and faults (red).

### Module 6: Deadlock Avoidance (Banker's Algorithm)
- **Algorithm Foundation:** Dijkstra's Banker's Algorithm for multi-resource deadlock avoidance.
- **State Matrices & Vectors:**
  - **Allocation Matrix ($A_{n \times m}$):** Resources currently held by process $P_i$.
  - **Maximum Matrix ($M_{n \times m}$):** Maximum demand of process $P_i$.
  - **Need Matrix ($N_{n \times m} = M - A$):** Remaining resources needed by process $P_i$.
  - **Available Vector ($V_m$):** Resources currently unallocated.
- **Safe Sequence Determination:** Computes whether the current state is safe; if safe, derives and animates the exact safe execution sequence (e.g., $\langle P_1, P_3, P_0, P_2, P_4 \rangle$).
- **Resource Request Handling:** Validates dynamic resource requests ($Request_i \le Need_i$ and $Request_i \le Available$), executes provisional allocation, runs the safety algorithm, and either grants or rolls back the request with detailed feedback.

### Module 7: Virtual File System (VFS)
- **In-Memory Directory Tree:** Hierarchical file system root (`/`) with subdirectories and files.
- **Core Operations:**
  - `mkdir <path>`: Create a new directory.
  - `touch <path>`: Create an empty simulated file.
  - `ls <path>`: List contents of a directory.
  - `rm <path>`: Remove a file or empty directory.
- **Strict Boundary:** **100% internal simulation.** Must never invoke host OS system calls (`os.remove`, `shutil`, etc.) or modify the user's physical filesystem.

### Module 8: Disk Scheduling
- **Supported Algorithms:**
  1. **FCFS (First-Come, First-Served):** Requests serviced strictly in request arrival order.
  2. **SSTF (Shortest Seek Time First):** Request nearest to current head position serviced next.
  3. **SCAN (Elevator Algorithm):** Head moves in one direction to the boundary servicing requests, then reverses direction.
- **Visualization:** 2D plot mapping Track Cylinder (0 to max) on the vertical axis against Seek Step on the horizontal axis, showing head trajectory.
- **Metrics:** Total Head Movement (cylinders traversed) and Average Seek Distance.

### Module 9: Protection and Security
- **Simulated Users & Roles:** Configurable users (e.g., `root`, `student`, `guest`) and group affiliations.
- **File Ownership Model:** Association of virtual files/directories with owner and group.
- **Permission Bitmasks:** Standard Unix-style Read (`r`), Write (`w`), and Execute (`x`) permissions for Owner, Group, and Others (`rwxr-xr--`).
- **Access Control:** Evaluates user permission privileges before executing simulated VFS operations (`ls`, `touch`, `rm`), issuing simulated "Permission Denied" errors when unauthorized.

### Module 10: Command-Line Shell
- **Interactive Terminal:** Embedded Qt-based terminal interface with syntax highlighting, command history, and prompt display.
- **Dispatcher Connection:** Commands map directly to the corresponding simulator modules:
  - `help`: Lists all supported commands and syntax.
  - `clear`: Clears the terminal output screen.
  - `ps`: Lists active processes from the Process Management module.
  - `run <name> <burst> [priority]`: Spawns and enqueues a new process.
  - `kill <pid>`: Terminates a running or ready process.
  - `mkdir <dir>`: Calls VFS module to create a directory.
  - `touch <file>`: Calls VFS module to create a file.
  - `ls [dir]`: Calls VFS module to display directory contents.
  - `rm <path>`: Calls VFS module to delete a file or directory.

---

## 5. Simulation Engine and Controls

All simulator modules must implement a uniform simulation lifecycle controlled by the simulation engine:

```
                  ┌──────────────────────┐
                  │      Initial State   │
                  └──────────┬───────────┘
                             │ Reset
                             ▼
      ┌────────────────► [ Ready / Paused ] ◄────────────────┐
      │                      │         ▲                      │
      │       Next Step (1x) │         │ Step Complete        │
      │                      ▼         │                      │
Previous Step         [ Executing Step ]                 Pause│
(Restore Snapshot)           │                                │
      │                      │ Automatic Play                 │
      │                      ▼                                │
      └──────────────── [ Running (Timer) ] ──────────────────┘
```

1. **Next Step:** Advances simulation logic by one discrete logical unit.
2. **Previous Step (Time-Travel Restoration):** Reverts simulation state to the exact preceding step.
   - *Technical Mandate:* Restores previous state using deep-copied state snapshots or reversible command history. It must never use approximate or re-randomized values.
3. **Reset:** Restores the module's initial baseline configuration.
4. **Automatic Play:** Runs continuous execution using a periodic QTimer.
5. **Pause / Resume:** Halts the timer without modifying state; resumes execution on trigger.
6. **Adjustable Speed:** Provides an interactive slider to adjust the tick delay between 100 ms and 2000 ms.
7. **Shared Simulation State:** Inter-module communication (e.g., Shell dispatching to Process Manager, Process Manager consuming memory blocks) flows through a shared simulation state coordinator.

---

## 6. UI Design and Theming Specifications

### 6.1 Design Philosophy
- Clean, modern, accessible desktop application with high usability.
- Avoid generic dashboard templates, gratuitous gradients, and heavy glassmorphism that degrade clarity.
- Every module must feature an authentic visualization specifically tailored to its concept (e.g., Gantt chart for CPU, memory block partition map for RAM, seek path graph for Disk).

### 6.2 Layout Specifications
- **Main Window:** Centered desktop layout with `16px` corner radius, subtle box shadow, and a `1px` subtle border.
- **Navigation Sidebar:** Fixed width of **`220px`**, background `#F1F5F9` (Light) / `#0F172A` (Dark).
- **Active Navigation Item:** Background `#4F46E5`, white icon and typography, `8px` corner radius.
- **Inactive Navigation Item:** Text color `#475569` (Light) / `#94A3B8` (Dark), transparent background, smooth hover effect.
- **Content Cards:** Background `#FFFFFF` (Light) / `#1E293B` (Dark), `12px` corner radius, `1px` border `#E2E8F0` (Light) / `#334155` (Dark).
- **Primary Action Buttons:** Background `#4F46E5`, white typography, `10px` corner radius, smooth hover transition (~150ms).
- **Typography:** Inter or Plus Jakarta Sans with fallbacks to system sans-serif.
- **Top Status Bar & Bottom Dock:** Polished visual design surfaces providing context, breadcrumbs, and simulation controls. Must never mimic real hardware probes.

### 6.3 Approved Light-Theme Palette (Exact Values)

| Role | Token Name | Hex Code |
| :--- | :--- | :--- |
| **Main Canvas** | `canvas-light` | `#F8FAFC` |
| **Elevated Cards / Windows** | `surface-light` | `#FFFFFF` |
| **Secondary Surfaces / Sidebar / Inputs** | `surface-subtle-light` | `#F1F5F9` |
| **Primary Typography** | `text-primary-light` | `#0F172A` |
| **Secondary Typography** | `text-secondary-light` | `#475569` |
| **Borders & Dividers** | `border-light` | `#E2E8F0` |
| **Primary Accent** | `accent-primary` | `#4F46E5` |
| **Hover / Pressed Accent** | `accent-hover` | `#4338CA` |
| **Progress / Focus Indicator** | `focus-indicator` | `#0EA5E9` |
| **Success State** | `state-success` | `#10B981` |
| **Warning State** | `state-warning` | `#F59E0B` |
| **Error State** | `state-error` | `#EF4444` |

### 6.4 Complementary Dark-Theme Palette

The dark theme is purposefully designed for accessible contrast and visual ergonomics, preserving the signature indigo identity rather than performing a crude color inversion.

| Role | Token Name | Hex Code | Purpose & Contrast Notes |
| :--- | :--- | :--- | :--- |
| **Main Canvas** | `canvas-dark` | `#0F172A` | Deep slate-900 background |
| **Elevated Cards / Windows** | `surface-dark` | `#1E293B` | Slate-800 elevated surfaces |
| **Secondary Surfaces / Sidebar / Inputs** | `surface-subtle-dark` | `#111827` | Slate-950/sidebar surface |
| **Primary Typography** | `text-primary-dark` | `#F8FAFC` | Slate-50 high-contrast primary text |
| **Secondary Typography** | `text-secondary-dark` | `#94A3B8` | Slate-400 readable secondary text |
| **Borders & Dividers** | `border-dark` | `#334155` | Slate-700 subtle partition borders |
| **Primary Accent** | `accent-dark` | `#6366F1` | Indigo-500 vibrant readable accent |
| **Hover / Pressed Accent** | `accent-hover-dark`| `#4F46E5` | Indigo-600 active button state |
| **Progress / Focus Indicator** | `focus-dark` | `#38BDF8` | Sky-400 high-visibility focus ring |
| **Success State** | `state-success-dark`| `#34D399` | Emerald-400 accessible success |
| **Warning State** | `state-warning-dark`| `#FBBF24` | Amber-400 high-visibility warning |
| **Error State** | `state-error-dark`  | `#F87171` | Red-400 clear alert color |

---

## 7. Non-Functional Requirements

- **Reliability & Correctness:** Algorithm calculations must match canonical operating systems theory (Silberschatz, Galvin, Gagne).
- **Maintainability:** Modular Python code with strict type hints (`typing`), thorough docstrings, and adherence to PEP 8 standards.
- **UI Responsiveness:** Simulation loops and heavy calculations must never block the Qt main GUI thread.
- **Accessibility:** Text-to-background contrast must meet or exceed WCAG 2.1 AA standards (minimum 4.5:1 for normal text).
- **Portability:** Cross-platform desktop compatibility across macOS, Linux, and Windows 10/11 through PySide6.

---

## 8. Testing and Acceptance Criteria

Every feature must fulfill the following acceptance criteria before being marked complete:

1. **Algorithm Unit Tests:** Core algorithms (FCFS, SJF, RR, Memory First/Best/Worst Fit, FIFO, LRU, Banker's, Disk FCFS/SSTF/SCAN, VFS, Access Control) must achieve high test coverage via `pytest` without invoking Qt.
2. **Edge-Case Validation:** Test behavior with zero/negative inputs, duplicate priorities, empty queues, full memory, unallocated resources, and deep path structures.
3. **Time-Travel Verification:** Validate that invoking `next_step` followed by `previous_step` returns the simulator to the exact mathematical state previously recorded.
4. **Theme Consistency:** Seamless switching between Light and Dark themes with zero visual regressions, missing text, or color collisions.
5. **System Integration:** Verify seamless communication between the Shell, Process Manager, VFS, and Security layers.
6. **Documentation & Demonstration:** Comprehensive user guide and working desktop demonstration prepared for submission.
