# AGENTS.md — Permanent Development Instructions

> **Project:** PRIME OS — Interactive Operating System Simulator  
> **Source of Truth:** [`PRIME_OS_SRS.md`](file:///Users/foyezahmmednirob/Desktop/OS_Project/PRIME_OS/PRIME_OS_SRS.md)  
> **Tracking Document:** [`DEVELOPMENT_STATUS.md`](file:///Users/foyezahmmednirob/Desktop/OS_Project/PRIME_OS/DEVELOPMENT_STATUS.md)  
> **Target Audience:** All AI Coding Agents and Human Contributors  

---

## 1. Absolute Directives and Governing Principles

Every AI coding agent operating within this repository **must** strictly adhere to the following permanent instructions:

1. **Follow `PRIME_OS_SRS.md` as the Ultimate Source of Truth**  
   All functional capabilities, architecture boundaries, user interface rules, color palettes, and algorithm behaviors are governed by `PRIME_OS_SRS.md`. No agent may deviate from the specifications defined therein.

2. **Never Silently Remove, Weaken, or Modify an Approved Requirement**  
   If an implementation challenge arises, you must not simplify, stub, skip, or weaken an approved feature. Any modification to requirements requires explicit human authorization.

3. **Strict Separation of UI and Business/Algorithm Logic**  
   Presentation code (PySide6 widgets, layouts, views) must remain completely decoupled from operating system algorithms and simulation logic. Core algorithms must be capable of running, calculating, and being tested without importing or launching PySide6.

4. **Implement Genuine Operating System Algorithms (No Fake/Hardcoded Results)**  
   Every simulation module must execute authentic algorithms (e.g., actual Banker's safety checks, genuine FCFS/SJF/Round Robin scheduling calculations, actual contiguous memory allocation and compaction, real LRU/FIFO page tracking, real disk head seek geometry). Hardcoded demonstrations, mock sleep loops, or fabricated output tables are strictly prohibited.

5. **Maintain Algorithm Independence from Presentation**  
   Core algorithm modules must receive pure data inputs (e.g., dataclasses, primitives, lists, dictionaries), compute state transitions, and return deterministic state representations. They must never directly call GUI methods or manipulate Qt widgets.

6. **Reusable UI Components and Design System Compliance**  
   All GUI screens must be composed of reusable components adhering to the design specifications defined in `PRIME_OS_SRS.md`. Do not build one-off bespoke widgets that duplicate existing component functionality.

7. **Input Validation and Robust Edge-Case Handling**  
   Validate every user input before passing it to simulation logic. Handle invalid inputs gracefully with informative UI alerts or status messages. Explicitly test and handle edge cases (e.g., zero burst times, empty queues, out-of-memory states, circular dependencies, nonexistent file paths).

8. **Comprehensive Unit Testing for All Algorithms**  
   Every algorithm and state machine must have corresponding automated unit tests written in `pytest`. Tests must verify expected outputs, mathematical correctness, edge cases, and state restoration mechanics.

9. **Zero False Claims of Completion**  
   Never mark a feature, module, or task as complete unless the underlying logic is fully implemented, integrated, and verified by passing automated unit tests. Do not claim partial work is complete.

10. **File Integrity and Architectural Conservation**  
    Do not overwrite unrelated files or introduce arbitrary refactorings outside your assigned scope. Keep directory organization consistent with the layered architecture specified in `PRIME_OS_SRS.md`.

11. **Transparent Communication and Detailed Change Summaries**  
    Whenever modifying code, clearly explain the nature of the change, identify all modified files, justify the approach taken, and state how the implementation was verified.

12. **Keep `DEVELOPMENT_STATUS.md` Updated**  
    As work progresses, synchronize `DEVELOPMENT_STATUS.md` with reality. Accurately reflect the status of tasks, modules, tests, and documentation.

13. **Prefer Simple, Maintainable Python Code Over Unnecessary Complexity**  
    Write clean, readable, idiomatic Python 3 code with clear type annotations and docstrings. Avoid over-engineering, unnecessary abstraction layers, and bloated external dependencies.

14. **Always Ask Before Making Major Architectural or Scope Changes**  
    If you anticipate a need for a major architectural refactor, an additional external dependency, or a change to the core module contract, you must request user approval before proceeding.

---

## 2. Approved Technology Stack

The technology stack for PRIME OS is strictly defined. **Do not introduce additional frameworks, GUI libraries, or heavy dependencies without clear justification and explicit user approval.**

| Component | Approved Technology | Purpose & Constraints |
| :--- | :--- | :--- |
| **Language** | **Python 3** (3.10+) | Core programming language; clean, typed, modular code. |
| **Desktop GUI** | **PySide6 (Qt for Python)** | Desktop window management, layouts, widgets, event loop. |
| **Visualizations** | **PyQtGraph** or **Matplotlib** | Interactive charts, Gantt charts, head-movement plots, memory heatmaps. |
| **Styling** | **Qt Style Sheets (QSS)** | Centralized design tokens, theme switching (Light/Dark). |
| **Persistence** | **SQLite 3** | Used **only** when persistent user settings, presets, or execution logs are required. |
| **Version Control** | **Git** | Strict repository tracking; atomic and descriptive commits. |
| **Testing** | **pytest** | Automated unit, property, and regression testing. |

---

## 3. Architectural Boundaries and Layer Rules

PRIME OS enforces a strict four-layer architecture:

```
┌─────────────────────────────────────────────────────────────┐
│                    Presentation Layer                       │
│    (PySide6 Widgets, Windows, Pages, Themes, QSS Styling)   │
└──────────────────────────────┬──────────────────────────────┘
                               │ Observes & Triggers
                               ▼
┌─────────────────────────────────────────────────────────────┐
│               Controller & Simulation Layer                 │
│  (Simulation Controller, Step Engine, State History Stack)  │
└──────────────────────────────┬──────────────────────────────┘
                               │ Invokes & Updates
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                   Core Algorithms Layer                     │
│  (Pure OS Algorithms: CPU, Memory, Disk, Banker's, VFS)     │
└──────────────────────────────┬──────────────────────────────┘
                               │ Reads & Persists
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                     Data & Models Layer                     │
│        (PCB Dataclasses, State Models, SQLite Presets)      │
└─────────────────────────────────────────────────────────────┘
```

### Layer Rules
- **Core Algorithms Layer:** Must be 100% independent of Qt. Must import nothing from `PySide6`. All algorithms must take data inputs and yield state snapshots.
- **Simulation Layer:** Coordinates step-by-step execution, automatic playback timer, and historical state snapshots (`prev_step` stack). Does not render UI directly; emits signals or exposes observables.
- **Presentation Layer:** Subscribes to simulation state updates. Updates widgets, charts, and tables based on state snapshots. Contains zero algorithm calculations.
- **Data Layer:** Defines data structures (dataclasses, enums) for PCBs, memory blocks, page tables, disk request queues, and permission matrices.

---

## 4. Simulation Engine Standards (Time-Travel & State History)

Every functional module in PRIME OS must integrate with the standardized simulation controls:

1. **Step Forward (`next_step`)**: Advance the algorithm by exactly one discrete logical step (e.g., one CPU cycle, one memory allocation request, one page reference, one disk seek operation).
2. **Step Backward (`previous_step`)**: Restore the exact previous state of the simulator.
   - *Implementation Rule:* State backward must restore authentic historical state using deepcopy snapshots or reversible event logs. It must not be a re-run from scratch with arbitrary values.
3. **Reset (`reset`)**: Revert the simulator to its initial, unexecuted baseline configuration.
4. **Play / Pause / Resume (`play`, `pause`, `resume`)**: Continuous execution driven by a configurable timer.
5. **Adjustable Speed (`set_speed`)**: Allow the user to adjust the tick interval (e.g., 100 ms to 2000 ms) without desynchronizing the GUI.

---

## 5. UI Design and Theming Rules

- **Design System Fidelity:** You must adhere strictly to the light-theme palette and complementary dark-theme palette defined in `PRIME_OS_SRS.md`.
- **Light Theme Palette:**
  - Main canvas: `#F8FAFC`
  - Elevated cards/windows: `#FFFFFF`
  - Secondary surfaces/sidebar/inputs: `#F1F5F9`
  - Primary text: `#0F172A`
  - Secondary text: `#475569`
  - Borders/dividers: `#E2E8F0`
  - Primary accent: `#4F46E5`
  - Hover/pressed accent: `#4338CA`
  - Progress/focus: `#0EA5E9`
  - Success: `#10B981`
  - Warning: `#F59E0B`
  - Error: `#EF4444`
- **Layout Constraints:**
  - Left navigation sidebar width: **220px**.
  - Window corner radius: **16px**; card corner radius: **12px**; button corner radius: **10px**; active nav item: **8px**.
  - Font family: **Inter** or **Plus Jakarta Sans** with clean fallbacks.
  - Hover/focus transitions: ~**150ms**.
- **No Decorative Deception:** The top status bar and bottom dock are visual UI design elements. Never display fake hardware graphs that imply monitoring the host computer's actual CPU, RAM, or disk. Clearly label simulated metrics as **Simulated System Metrics**.

---

## 6. Verification and Testing Checklist for Agents

Before completing any task or declaring an implementation ready:
- [ ] Run `pytest` and verify that all algorithm tests pass with 0 failures.
- [ ] Verify that new algorithm code has no dependencies on `PySide6`.
- [ ] Test edge cases (empty inputs, out-of-range values, invalid commands).
- [ ] Verify that `previous_step` accurately restores prior state.
- [ ] Verify that UI renders cleanly in both Light and Dark themes.
- [ ] Update `DEVELOPMENT_STATUS.md` with accurate checkmarks and progress notes.
- [ ] Inspect git status and review the unified diff before reporting completion.
