# PRIME OS

PRIME OS is an interactive desktop operating system simulator built with Python 3 and PySide6. It models core operating system mechanisms in user space with step-by-step playback, custom visualizations, light/dark themes, and an integrated command-line shell.

## Key Features

- **System Dashboard:** Live telemetry overview of active processes, memory allocation, virtual memory, file system state, and security session, with direct module navigation.
- **Process Management:** Process Control Block (PCB) inspection (`New`, `Ready`, `Running`, `Terminated`) with state transition controls and lifecycle history.
- **CPU Scheduling:** FCFS, non-preemptive SJF, and Round Robin scheduling with configurable time quantum, vector Gantt chart, timeline playback, and turnaround/waiting/response metrics.
- **Contiguous Memory Management:** First-Fit, Best-Fit, and Worst-Fit allocation, free-block coalescing, fragmentation analysis, strategy comparison, and interactive partition map.
- **Virtual Memory & Page Replacement:** FIFO and LRU page replacement over configurable frame counts (1–8) with clickable reference stream, frame slot visualizer, and step trace table.
- **Deadlock Avoidance:** Banker's Algorithm with editable `Allocation` and `Maximum` matrices, derived `Need` and `Available` vectors, safety sequence verification, and speculative resource request/release evaluation.
- **Virtual File System (VFS):** Purely in-memory hierarchical directory tree supporting folder/file creation, editing, renaming, deletion, metadata inspection (`stat`), and operation history.
- **Disk Scheduling:** FCFS, SSTF, SCAN, C-SCAN, LOOK, and C-LOOK scheduling with 2D seek trajectory plotting, step playback, and 6-algorithm comparison.
- **Protection & Security:** Simulated users, groups, Unix 9-bit permissions (`chmod`, `chown`, `chgrp`), access authorization tester, and filterable audit log.
- **Command-Line Shell:** Theme-adaptive interactive console connected to shared simulation subsystems (`ps`, `run`, `kill`, `ls`, `cd`, `mkdir`, `touch`, `cat`, `write`, `rm`, `whoami`, `memory`, `disk`, `deadlock`, `security`, `history`, `help`, `clear`) with Up/Down command history navigation.
- **Light & Dark Themes:** Warm Mineral (light) and Midnight Slate (dark) themes with bundled `IBM Plex Sans` and `JetBrains Mono` fonts.

## Technology Stack

- **Language:** Python 3.10+ (tested on Python 3.13)
- **GUI Framework:** PySide6
- **Styling:** Qt Style Sheets (QSS) with centralized Light/Dark tokens (`ThemeManager`)
- **Visualizations:** Custom PySide6 `QPainter` vector widgets (`GanttChartWidget`, `MemoryMapWidget`, `PageFrameWidget`, `DiskTrajectoryWidget`)
- **Packaging:** PyInstaller (`prime_os.spec`, macOS `.app` bundle via `scripts/build_macos.sh`)
- **Testing:** pytest

## Project Structure

```text
PRIME_OS/
├── app/                   # Application entry point, Qt setup, and resource path resolution
│   ├── application.py
│   ├── main.py
│   └── paths.py
├── core/                  # Pure Python OS simulation logic (decoupled from PySide6)
│   ├── deadlock/          # Banker's Algorithm and resource manager
│   ├── disk/              # FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK schedulers
│   ├── file_system/       # In-memory virtual file system
│   ├── memory/            # Contiguous memory allocation and coalescing
│   ├── page_replacement/  # FIFO and LRU page replacement
│   ├── process/           # Process, PCB, and state transition manager
│   ├── scheduling/        # CPU scheduling algorithms and timeline generation
│   ├── security/          # Users, groups, Unix permissions, and audit log
│   └── shell/             # Command parser, executor, and shell session
├── simulation/            # Base simulation engine, timeline clock, and history stack
├── ui/                    # PySide6 presentation layer
│   ├── components/        # Sidebar, header, telemetry strip, icons, custom painters
│   ├── pages/             # Interactive views for all 10 modules
│   ├── themes/            # ThemeManager, light.qss, and dark.qss
│   ├── main_window.py     # Main application window and shared subsystem wiring
│   └── qt_compat.py       # PySide6 imports with headless/mock fallbacks
├── resources/             # Bundled OFL fonts (IBM Plex Sans, JetBrains Mono) and app icons
├── scripts/               # macOS PyInstaller packaging script (build_macos.sh)
├── tests/                 # Unit and UI integration test suites
├── prime_os.spec          # PyInstaller spec for macOS app bundle
└── requirements.txt       # Python dependencies
```

## Installation and Setup

1. Clone the repository and enter the project directory:

   ```bash
   cd PRIME_OS
   ```

2. Create and activate a Python virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install the required dependencies:

   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

Run PRIME OS from the `PRIME_OS` directory:

```bash
python3 -m app.main
```

### Building the Standalone macOS `.app` (Optional)

With PyInstaller installed in `.venv`, you can package `dist/PRIME OS.app`:

```bash
./scripts/build_macos.sh
open "dist/PRIME OS.app"
```

## Running Tests

Run the full automated test suite with `pytest`:

```bash
pytest -v
```

For headless / CI environments without a display server:

```bash
QT_QPA_PLATFORM=offscreen pytest -v
```
