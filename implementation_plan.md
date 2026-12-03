# PRIME OS — Technical Editorial Minimalism Redesign Proposal & Implementation Plan

> **Status:** Planning Only — Zero source files modified. Awaiting explicit user approval before Phase 1 implementation begins.  
> **Confirmed Alignment Decisions (from Design Review):**
> 1. **Typography:** Bundle OFL fonts (`IBM Plex Sans` + `JetBrains Mono`) in `resources/fonts/` with macOS native fallbacks (`Avenir Next`, `Menlo`).
> 2. **Color & Accent:** **Warm Mineral** (Light) & **Midnight Slate** (Dark) with **Deep Mineral Jade** (`#1B6B63` light / `#34A89A` dark), updating `tests/test_theme_manager.py` to assert the new approved tokens.
> 3. **Iconography:** Replace all colorful Unicode emojis across sidebar, headers, cards, and action buttons with a custom 1.5px stroke monochrome vector `QIcon`/`QPainter` icon engine.
> 4. **Dashboard Data:** Wire `DashboardPage` (presentation-layer only via `MainWindow`) to live shared state (`ProcessManager`, `MemoryManager`, `VirtualFileSystem`, `SecurityManager`, `ResourceManager`) and replace the 3x3 card grid with an asymmetric telemetry + indexed module directory layout.
> 5. **Page Ergonomics:** Tailored desktop layouts per module (split-panes, compact telemetry strips, matrix/playback workbenches, and segmented sub-views in `SecurityPage`) while preserving all existing widget attributes and functional tests.
> 6. **Terminal & Motion:** Theme-adaptive shell terminal + subtle 140ms `OutCubic` transitions that never block simulation ticks or headless tests.

---

## A. Creative Direction

**Visual Identity: Technical Editorial Minimalism**

PRIME OS transitions from a stack of generic rounded cards and default Tailwind-indigo controls into a disciplined **Swiss-grid engineering instrument**. Inspiration comes from high-craft desktop engineering tools—Linear's hairline structural restraint, Raycast's tactile keyboard-first focus, Apple Pro Apps' Retina typographic hierarchy, and editorial technical manuals.

### Core Principles
1. **Structure Over Chrome:** Replace heavy borders, repeated card frames, and decorative drop shadows with **1px hairline structural dividers**, subtle surface luminance steps, and deliberate horizontal/vertical rules.
2. **Information Density with Breathing Room:** Replace repetitive 4-box StatCard rows with compact **segmented inline telemetry strips** (labeled mono numerals separated by 1px vertical hairlines), reserving elevated framing strictly for primary interactive canvases (Gantt chart, Memory Map, Seek Plot, Terminal).
3. **Zero Emoji Noise:** All colorful OS emojis (`⚙`, `⚡`, `💾`, `📁`, `🛡`, `💻`) are replaced with custom 1.5px stroke monochrome vector glyphs rendered sharply at Retina 2x DPI and tinted automatically by theme/state.
4. **Purposeful Single Accent:** **Deep Mineral Jade** signals active navigation, primary commit actions, and focus rings. Data visualizations use a curated **Architectural Mineral Palette** (muted slate-blue, ochre, sage, verdigris, terracotta) rather than saturated web rainbows.

---

## B. Color System

### 1. Semantic Theme Tokens (`LIGHT_TOKENS` & `DARK_TOKENS`)

| Token Key | Light: **Warm Mineral** | Dark: **Midnight Slate** | Usage Role |
| :--- | :--- | :--- | :--- |
| `canvas` | `#F6F5F1` | `#111417` | Main application background (`QMainWindow`, scroll viewport) |
| `surface` | `#FCFCFA` | `#181C20` | Primary work surfaces, tables, editors, technical canvases |
| `surface_elevated` | `#FFFFFF` | `#1F2429` | Dialogs, popovers, active row highlights, floating toolbars |
| `surface_subtle` | `#EEECE6` | `#15181C` | Inset wells, secondary button fills, table headers, code/metadata boxes |
| `sidebar` | `#EBE9E2` | `#13161A` | Fixed navigation rail (`212px` width, subtle warm/cool graphite shift) |
| `text_primary` | `#181A1B` | `#ECEFEA` | Primary headings, active body copy, table numerals |
| `text_secondary` | `#555956` | `#9CA49F` | Descriptions, column headers, secondary labels |
| `text_muted` | `#848883` | `#6A736E` | Placeholders, disabled labels, hairline captions, ruler ticks |
| `border` | `#DFDDD4` | `#272D33` | Primary 1px hairline structural dividers, card & table borders |
| `border_strong` | `#C8C5BA` | `#363E46` | Input borders, hovered controls, active split handles |
| `accent` | `#1B6B63` | `#34A89A` | **Deep Mineral Jade** — Primary buttons, active indicator, selection focus |
| `accent_hover` | `#14544D` | `#46BEB0` | Primary hover / active press state |
| `accent_subtle` | `#E4F0EE` | `#182E2B` | Selected table row fill, subtle active nav surface, active tag tint |
| `focus` | `#2A8C82` | `#4CC2B4` | Input focus border ring and keyboard focus outline |
| `success` | `#237A57` | `#3FB984` | Page hits, SAFE status, ACCESS GRANTED, completed state |
| `warning` | `#B57214` | `#E09F3E` | External fragmentation notice, boundary seek, NEW/pending states |
| `error` | `#B83B3B` | `#E06464` | Page faults, UNSAFE/DEADLOCK, ACCESS DENIED, terminate/danger actions |

### 2. Visualization Categorical Palette (`CHART_PALETTE`)
Used across `GanttChartWidget`, `MemoryMapWidget`, and Dashboard allocation bars — tuned for perceptual legibility on both `#FCFCFA` and `#181C20` without visual harshness:
- `#1B6B63` (Mineral Jade), `#3B6E8C` (Steel Blue), `#B57214` (Warm Ochre), `#5E6B82` (Graphite Blue), `#7D6145` (Bronze Umber), `#2E7D6F` (Sea Slate), `#8C5362` (Muted Plum), `#4B7A47` (Moss).

---

## C. Typography System

### 1. Bundled Open-Source Font Stack (OFL 1.1)
We will bundle verified `.ttf` weights in `resources/fonts/` (and register them via `QFontDatabase.addApplicationFont()` in `app/application.py` + include them in `prime_os.spec`):
- **Primary UI & Headings:** `IBM Plex Sans` (`Regular 400`, `Medium 500`, `SemiBold 600`, `Bold 700`)
  - *macOS Fallback Stack:* `"IBM Plex Sans", "Avenir Next", "Helvetica Neue", sans-serif`
- **Technical / Numeric / Terminal:** `JetBrains Mono` (`Regular 400`, `Medium 500`, `SemiBold 600`, `Bold 700`)
  - *macOS Fallback Stack:* `"JetBrains Mono", "Menlo", "Monaco", "Courier New", monospace`

> **Graceful Degradation:** If `resources/fonts/` fails to load or is absent in any environment, Qt cleanly resolves to `Avenir Next` + `Menlo` on macOS with zero crashes.

### 2. Typographic Scale & Hierarchy

| Role | Font Family | Size | Weight | Tracking / Line Height | Application |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **App Display / Hero** | `IBM Plex Sans` | `20px` | `600` (SemiBold) | `-0.4px` | Dashboard System Header / Workspace Hero |
| **Page Title (Header)** | `IBM Plex Sans` | `15px` | `600` (SemiBold) | `-0.2px` | Top Utility Header Title (`#header_title`) |
| **Section Heading** | `IBM Plex Sans` | `13px` | `600` (SemiBold) | `-0.1px` | Panel titles, workbench sections |
| **Body / Description** | `IBM Plex Sans` | `12.5px` | `400` (Regular) | `line-height: 1.45` | Subheadings, contextual explanations |
| **Field Label / Table Header** | `IBM Plex Sans` | `11px` | `600` (SemiBold) | `+0.6px` uppercase | Form labels, table columns, telemetry keys |
| **Tabular Metric Numeral** | `JetBrains Mono` | `20px` | `600` (SemiBold) | `-0.5px` | Telemetry strip KPI numbers |
| **Table Data / Hex / Matrices** | `JetBrains Mono` | `12px` | `400` / `500` | tabular | PIDs, addresses, matrices, cylinder values, timestamps |
| **Terminal Output / Prompt** | `JetBrains Mono` | `12.5px` | `400` / `600` | `1.45` | `ShellPage` buffer, command input, VFS path bar |
| **Chart Axis & Ticks** | `JetBrains Mono` | `9.5px` | `500` | crisp 1x/2x | `GanttChartWidget`, `MemoryMapWidget`, `DiskTrajectoryWidget` |

---

## D. Application Shell

```
┌───────────────────────────────────────────────────────────────────────────────────┐
│  [Sidebar: 212px]        │  [Header Utility Bar: 48px]                            │
│  PRIME OS   v1.0         │  PRIME OS / CPU Scheduling        [USER-SPACE] [Theme] │
│  User-Space Simulator    ├────────────────────────────────────────────────────────┤
│  ──────────────────────  │                                                        │
│  ▋ [ico] Dashboard       │  [Page Content Viewport — Tailored per Module]         │
│    [ico] Process Mgmt    │                                                        │
│  ▍ [ico] CPU Scheduling  │  • Asymmetric 2-pane / workbench layouts               │
│    [ico] Memory Mgmt     │  • 1px hairline separated telemetry strips             │
│    [ico] Virtual Memory  │  • High-craft custom QPainter technical canvases       │
│    [ico] Deadlock Avoid  │  • Smooth 8px thin scrollbars                          │
│    [ico] File System     │                                                        │
│    [ico] Disk Scheduling │                                                        │
│    [ico] Protection/Sec  │                                                        │
│    [ico] Command Shell   │                                                        │
│                          │                                                        │
│  ──────────────────────  │                                                        │
│  KERNEL: SIMULATED       │                                                        │
│  SESSION: student1       │                                                        │
└──────────────────────────┴────────────────────────────────────────────────────────┘
```

### Key Architectural Upgrades
1. **Sidebar (`ui/components/sidebar.py` + `ui/components/navigation_item.py`):**
   - Width refined from `220px` to `212px` in `sidebar` color (`#EBE9E2` light / `#13161A` dark) with 1px right hairline border.
   - Brand lockup: `PRIME OS` + subtle mono `v1.0` pill + `User-Space Simulator` caption.
   - Navigation items: 1.5px vector icon + concise label, `6px` border radius, `transparent` resting, subtle hover tint, active item uses `surface_elevated` / `accent_subtle` fill with a **2.5px left vertical Deep Mineral Jade bar** (`border-left`) instead of heavy full-bleed solid blocks.
   - Bottom System Status Footer: Flat inline status block showing `RUNTIME: USER-SPACE` and live active security user (`SESSION: <username>`), updated on `refresh()` / user switch.
2. **Minimal Utility Header (`ui/components/header.py`):**
   - Compact `48px` height with bottom 1px hairline border (`#DFDDD4` / `#272D33`), matching `canvas`/`surface` tone seamlessly.
   - Left: Single-line breadcrumb / active module title + subtle inline descriptor (`self.title_label` stays exact `"CPU Scheduling"`, etc. to satisfy tests, with muted `self.desc_label` beside or neatly stacked at `11px`).
   - Right: Crisp hairline `SIMULATED KERNEL` status indicator with a 6px emerald dot + subtle monochrome vector icon theme switcher (`Sun` / `Moon`).
3. **Responsive Transitions without Text Blur:**
   - Audited correction: Keep immediate, crisp `QStackedWidget` switching without `QGraphicsOpacityEffect` page fades (which cause offscreen rasterization blur on macOS Retina text and risk mid-navigation opacity glitches), paired with instant QSS hover/focus state transitions.

---

## E. Component Design

1. **Vector Icon Engine (`ui/components/icons.py` — NEW):**
   - Pure Python `QPainter`-drawn 16x16 / 20x20 crisp 1.5px stroke monochrome icons (`dashboard`, `process`, `cpu`, `memory`, `vm`, `deadlock`, `filesystem`, `disk`, `security`, `shell`, `play`, `pause`, `step_fwd`, `step_back`, `reset`, `plus`, `trash`, `sun`, `moon`, `folder`, `file`, `refresh`, `compare`, `check`).
   - Automatically tints to current theme text/accent colors via `ThemeManager`.
2. **Buttons (`QPushButton` classes in QSS):**
   - Modest **`6px` border radius** (no pill shapes), `1px` crisp borders, `7px 14px` padding (`5px 10px` for compact table/toolbar actions).
   - Hierarchy:
     - `.btn_primary`: Deep Mineral Jade (`#1B6B63` / `#34A89A`), crisp high-contrast text (`#FCFCFA` / `#0D1110`), subtle hover darken/lighten.
     - `.btn_secondary`: Subtle surface fill (`surface_subtle`) with `1px solid border` and `text_primary`.
     - `.btn_ghost`: Transparent background, `text_secondary`, subtle surface hover — used for toolbar secondary actions (`Reset`, `Refresh`, `Clear`).
     - `.btn_danger`: Muted terracotta/crimson surface tint (`#F7E8E8` / `#2D1B1B`) with `1px` border (`#E0B4B4` / `#5C2B2B`) and `#B83B3B` / `#E06464` text.
3. **Inline Telemetry Strip / `StatCard` Refactor (`ui/components/stat_card.py`):**
   - Preserve `StatCard` public API (`title_label`, `value_label`, `subtitle_label`, `set_value()`, `set_subtitle()`) so all 261 tests pass unmodified.
   - Redesign `StatCard` visually from heavy `12px`-rounded white boxes into flat, editorial **Telemetry Cells**: `6px` crisp radius (or `0px` when grouped inside a `TelemetryStrip` container with `1px` vertical hairline dividers), uppercase tracked `10.5px` label (`text_secondary`), `20px` `JetBrains Mono` SemiBold numeral (`text_primary`), and muted `11px` subtitle — optional tiny right-aligned tag instead of noisy pill tags everywhere.
4. **Tables (`SmoothTableWidget` & `QTableWidget`):**
   - Crisp `1px` outer border (`6px` radius), subtle header background (`surface_subtle`), uppercase `10.5px` tracked headers (`text_secondary`), subtle row hairline separators (`border`), `JetBrains Mono` font option/alignment for numeric columns, subtle `accent_subtle` row selection without loud outlines.
5. **Segmented Controls & Inputs (`QLineEdit`, `QSpinBox`, `QComboBox`, `QCheckBox`):**
   - Consistent `6px` radius across `QLineEdit`, `QSpinBox`, `QComboBox`, and `QTextEdit`.
   - Single `1px` border (`border_strong`), transitioning smoothly on focus to `2px` or highlighted `1px solid focus` (`#2A8C82`).
   - Styled `QComboBox` drop-down arrow and `QSpinBox` up/down buttons so native Qt Chrome doesn't look clunky on macOS.
6. **Dialogs (`CreateProcessDialog`, `AddScheduleProcessDialog`, `CompareStrategiesDialog`, `ComparePageReplacementDialog`):**
   - Zero inline hardcoded colors; inherit clean `surface_elevated` dialog background, `20px` generous padding, clear top title + hairline separator, clean form alignment, and crisp bottom-right `Cancel` + primary CTA row.
7. **Status Banners & Inline Badges:**
   - Subtle tinted background + `1px` border + left-aligned concise status text (no oversized neon boxes).

---

## F. Ten-Page Redesign Plan

### 1. System Dashboard (`ui/pages/dashboard_page.py`)
- **Current Weaknesses:** Static fake strings (`"0 / 1024 KB"`, `"Foundation active • Core pending"`), identical 3x3 grid of 9 `"Pending"` cards with emojis and generic buttons.
- **Proposed Layout (Asymmetric Two-Column Editorial Overview):**
  - **Top Hero Band:** Restrained editorial masthead (`PRIME OS — Kernel & Subsystem Telemetry`) with concise one-line user-space disclaimer, paired with a compact **4-Cell Live Telemetry Strip** (Active Processes, Contiguous Memory Usage, VFS Storage Nodes, Active Security Session).
  - **Lower Asymmetric Split (58% Left / 42% Right):**
    - *Left Column — Interactive Subsystem Index:* Clean structured editorial list/table of all 9 simulator modules (`MODULE_DEFINITIONS` preserved!) showing vector icon, module name, concise technical scope, live status metric (e.g., `0 procs`, `0% alloc`, `Safe`), and crisp `Open →` row trigger (no `"Pending"` badges!).
    - *Right Column — Live System Snapshot & Quick Workbench:* Visual **Memory Allocation Proportional Bar**, **Process State Distribution Strip** (`New / Ready / Running / Terminated` counts), **Active User & VFS CWD Summary**, and quick jump buttons to `Command-Line Shell` and `Process Management`.

### 2. Process Management (`ui/pages/process_page.py`)
- **Current Weaknesses:** Stacks 5 tall cards vertically; PCB Inspector sits far below the table requiring scrolling even with 2 processes; inline `#334155` / `#F8FAFC` colors break dark mode.
- **Proposed Layout (Master-Detail Split Workbench):**
  - Top: Compact toolbar row (`+ Create Process` primary button + inline **5-cell Telemetry Strip**: Total, New, Ready, Running, Terminated — keeping `card_total`..`card_terminated` `.value_label` attributes).
  - Center/Bottom Split (`QHBoxLayout` / `QSplitter` 58% / 42%):
    - *Left:* **Simulated Process Table** (`self.table` & `self.empty_label`) with crisp `StateBadge` (dot + monospace state label, muted tints) and compact inline transition buttons (`Ready →`, `Run`, `Yield`, `Kill`).
    - *Right:* Persistent **PCB Inspector Drawer** (`self.pcb_card` / `self.pcb_title`) always visible beside the selected row — displays PID, PC hex register (`0x0000`), CPU registers grid in `JetBrains Mono`, Memory limit, and chronological **State Transition Timeline** styled via theme tokens.

### 3. CPU Scheduling (`ui/pages/cpu_page.py` + `ui/components/gantt_chart.py`)
- **Current Weaknesses:** Heavy emoji headers, disconnected 5-card grid, `GanttChartWidget` uses saturated rainbow palette (`#EC4899`, `#F43F5E`) and hardcoded `#FFFFFF`/`#1E293B`/`Inter` fonts; divider in CPU/Ready Queue inspector had `QFrame.HLine` with `max-width: 1px` bug!
- **Proposed Layout (Focused Academic Timeline Studio):**
  - **Top Command Strip:** Clean segmented algorithm selector (`FCFS` | `SJF (Non-Preemptive)` | `Round Robin`), contextual `Time Quantum (q)` spinbox (visible for RR), workload action group (`+ Add`, `Sample`, `Import PM`, `Clear`), and primary `Run Scheduling` CTA.
  - **Focal Gantt Chart & Transport Dock:** Full-width `GanttChartWidget` using the **Architectural Mineral Palette**, crisp `JetBrains Mono` tick rulers (`0, 6, 9, 16, 24`), subtle diagonal hatch or neutral stone fill for `IDLE` blocks, and a crisp hairline terracotta playhead with live tick badge (`t = 0 / 24`). Transport controls (`Reset`, `Prev`, `Play/Pause`, `Next`, `Speed`) cleanly integrated directly beneath the timeline canvas.
  - **Asymmetric Lower Split (64% Left / 36% Right):**
    - *Left:* **Per-Process Scheduling Metrics Table** (`results_table`) with right-aligned `JetBrains Mono` numbers + compact **5-Metric Summary Strip** (`card_avg_wait`, `card_avg_ta`, `card_avg_resp`, `card_util`, `card_throughput`) immediately above or below.
    - *Right:* **Execution State Inspector** showing active CPU Core (`cpu_status_label`) and live Ready Queue (`ready_queue_label`) separated by a proper vertical hairline (`QFrame.Shape.VLine`).

### 4. Contiguous Memory Management (`ui/pages/memory_page.py` + `ui/components/memory_map.py`)
- **Current Weaknesses:** Inline hardcoded light backgrounds on `note_card` and `CompareStrategiesDialog` cards (`#FFFFFF`, `#F8FAFC`), 2x3 generic StatCard grid, rainbow block colors in `MemoryMapWidget`.
- **Proposed Layout (Memory Strip Workbench):**
  - **Top Controls & Capacity Bar:** Inline physical capacity spinbox + `Set Capacity`, paired with compact **6-Cell Telemetry Strip** (`3x2` or tight `6`-column hairline bar preserving `card_total`..`card_ext_frag`).
  - **Focal Physical Memory Partition Map (`MemoryMapWidget`):** Taller proportional strip (`136px`) with crisp address tick ruler (`0 .. 1000`), architectural mineral fills, distinct hatched/dashed subtle stone pattern for FREE holes, and crisp white/dark selection border when a block is clicked (`block_selected`).
  - **Allocation Bar + Asymmetric Tables (55% / 45%):** Streamlined single-bar Allocation/Strategy controls (`ID`, `Name`, `Size`, `Strategy`, `Allocate`, `Demo SRS 7.1`, `Compare`, `Reset`) + side-by-side **Active Allocations Table** and **Operation History Log**, plus a refined theme-aware **Fragmentation Analysis Callout**.

### 5. Virtual Memory / Page Replacement (`ui/pages/virtual_memory_page.py` + `ui/components/page_frame_view.py`)
- **Current Weaknesses:** Generic 6-card grid, playback bar hardcoded `#F8FAFC`, `PageFrameWidget` uses hardcoded `#0C4A6E`/`#451A03` slot colors and `"Inter"` font.
- **Proposed Layout (Cycle-by-Cycle Paging Studio):**
  - **Top Workload & Policy Strip:** Reference string editor (`ref_seq_input`), `Frames` (`frames_spin`), `Algorithm` (`FIFO`/`LRU`), `Run`, `Load SRS 7.2`, and `Compare FIFO vs LRU` neatly arranged in two compact hairline rows.
  - **6-Cell Compact Paging Strip:** Preserving `card_refs`, `card_hits`, `card_faults`, `card_hit_ratio`, `card_fault_ratio`, `card_replaces` cleanly.
  - **Interactive Reference Stream + Frame Visualizer:** Horizontal step stream pills (clickable or cursor-highlighted in `JetBrains Mono`) directly paired above the redesigned `PageFrameWidget` — sharp `4px`/`6px` architectural frame cells with crisp green `HIT`, sky/jade `LOADED`, and ochre `EVICTED X` labels, plus integrated playback transport strip (`Reset`, `Prev`, `Play`, `Next`, `Speed`).
  - **Step-by-Step Page Trace Table** below with clean hit/fault status typography.

### 6. Deadlock Avoidance (`ui/pages/deadlock_page.py`)
- **Current Weaknesses:** Heavy inline light-only hex stylesheets (`#0F172A`, `#ECFDF5`, `#F8FAFC`, `#4F46E5`) everywhere — breaks dark mode completely; 6 stacked full-width cards.
- **Proposed Layout (Matrix Workbench):**
  - **Top Config & Status Strip:** System State (`SAFE`/`UNSAFE` subtle semantic badge + `card_status`, `card_processes`, `card_resources`, `card_last_op`) + inline Process/Resource dimension controls & `Standard Example` / `Reset` triggers.
  - **Three-Column Resource Matrix Grid:** `Allocation`, `Maximum`, and `Need (Max - Alloc)` tables side-by-side in `JetBrains Mono` with aligned headers and right-aligned `Available` vector strip (`label_available`) + `Update Need & Available`.
  - **Asymmetric Safety & Request/Release Split:**
    - *Left (60%):* **Safety Sequence Verification** (`Check Safety State`, `badge_safety`, `label_sequence` in mono arrow chain, and `table_safety_steps`).
    - *Right (40%):* Stacked **Resource Request Evaluator** (with rollback feedback `label_req_result`) and **Resource Release** (`label_rel_result`).

### 7. Virtual File System (`ui/pages/file_system_page.py`)
- **Current Weaknesses:** Stacked vertical cards instead of a desktop file manager; all buttons/path bar/info box hardcode light mode hex (`#F1F5F9`, `#4F46E5`, `#1E293B`); emojis in buttons and tree labels.
- **Proposed Layout (Responsive Two-Tier Desktop File Manager — audited for 960x640+):**
  - **Top Navigation & Action Bar:** Compact `JetBrains Mono` path breadcrumb bar (`label_current_path`), `Root (/)`, `Parent (..)` + vector-icon file operations (`New Folder`, `New File`, `Rename`, `Delete`, `Refresh`) + compact 4-cell VFS Telemetry Strip (`card_cwd`, `card_dirs`, `card_files`, `card_bytes`).
  - **Upper Explorer Split (`QSplitter` 32% / 68%):** Directory Tree (`tree_widget`) with monochrome folder icons beside full-width Folder Contents Table (`table_files`) so all 4 columns stay unclipped even at `960x640`.
  - **Lower Detail Split (`QSplitter` 62% / 38%):** File Content Editor (`label_editor_title`, `btn_save_file`, `text_editor` in `JetBrains Mono`) beside Node Metadata Inspector (`info_details`).
  - **Operation History Log** (`table_history`) anchored cleanly at the bottom.

### 8. Disk Scheduling (`ui/pages/disk_page.py` + `ui/components/disk_trajectory_widget.py`)
- **Current Weaknesses:** `DiskTrajectoryWidget` hardcodes `QColor("#FFFFFF")` canvas background (blinding white rectangle in dark mode!) and `"sans-serif"` font; `DiskPage` hardcodes light-only button colors (`#0F172A`, `#4F46E5`, `#F1F5F9`).
- **Proposed Layout (Trajectory Lab):**
  - **Top Workload & Geometry Bar:** Min/Max cylinder, Initial head, Direction, Queue input, `Apply`, `Standard Example`, `Reset`, paired with compact 4-cell metrics strip (`card_total_mov`, `card_avg_mov`, `card_serviced`, `card_final_head`).
  - **Algorithm Segmented Selector + Trajectory Canvas:** Clean segmented 6-button bar (`FCFS`, `SSTF`, `SCAN`, `C-SCAN`, `LOOK`, `C-LOOK`) with concise algorithm subtitle, playback controls (`Run All`, `Step Forward`, `Reset`), and theme-reactive `DiskTrajectoryWidget` (`surface` canvas, hairline dashed gridlines, Jade service path, Ochre boundary sweep, Terracotta wraparound jump, crisp `JetBrains Mono` cylinder coordinates).
  - **Lower Asymmetric Split (45% / 55%):** *Left:* `table_movements` (Seek Segments); *Right:* `table_comparison` (`Compare All 6 Algorithms` highlighting optimal policy with Jade badge).

### 9. Protection and Security (`ui/pages/security_page.py`)
- **Current Weaknesses:** 977-line vertical stack of 8 full-width cards requiring heavy scrolling; 30+ hardcoded inline `#0F172A` / `#ECFDF5` / `#F8FAFC` / `#4F46E5` styles.
- **Proposed Layout (Persistent Session Strip + Clean Segmented Sub-Views):**
  - **Persistent Top Identity & Telemetry Strip:** Compact 4-cell security metrics (`card_users`, `card_groups`, `card_resources`, `card_access`) + inline **Active Session Bar** (`label_session_info`, `combo_switch_user`, `Switch User`, `Logout`).
  - **Clean Minimal Tab/Segmented Bar (`QTabWidget` styled with editorial bottom accent underline):**
    - *Tab 1 — Access Control & Permissions:* Side-by-side **Authorization Tester** (User / Resource / Operation / Result banner) + **Interactive 3x3 `chmod` Matrix Editor** (Owner / Group / Others checkboxes, octal & symbolic mono preview) + **Protected Resources Registry Table** (`table_resources` with Chown / Chgrp / Delete actions).
    - *Tab 2 — Directory: Users & Security Groups:* Clean 50/50 side-by-side layout of `table_users` and `table_groups` with respective creation/membership controls.
    - *Tab 3 — Security Audit Trail:* Full-height filterable `table_audit` with crisp GRANTED/DENIED semantic text colors.
  - *Test Compatibility Guarantee:* All widgets (`table_users`, `table_groups`, `table_resources`, `table_audit`, `chk_*`, `combo_*`, `label_*`) are instantiated at initialization on `SecurityPage` regardless of active tab, ensuring 100% compatibility with `tests/test_disk_security_ui_integration.py`.

### 10. Command-Line Shell (`ui/pages/shell_page.py`)
- **Current Weaknesses:** Hardcoded dark-only slate `#1E293B`/`#0F172A` styling even in Light mode; emojis in section titles (`🖥`, `📋`); `"Courier New"` font; hardcoded `#4F46E5` focus border.
- **Proposed Layout (Integrated Console Workbench):**
  - **Top Compact Session Strip:** Preserving `_stat_user`, `_stat_cmds`, `_stat_exit`, `_stat_cwd` cleanly in a single hairline strip.
  - **Asymmetric Console Split (72% Left Terminal / 28% Right Quick Reference & Command Index):**
    - *Left (Primary Focus):* Theme-adaptive `terminal_output` (`#FCFCFA` warm paper with `#181A1B` ink and `#1B6B63` prompts in Light mode; `#15181C` Midnight Slate well with `#ECEFEA` ink and `#34A89A` prompts in Dark mode) in `JetBrains Mono 12.5px`, plus crisp inline command input bar (`_prompt_label`, `cmd_input`, `Execute`, `Clear`) + **Up/Down Arrow command history navigation** (`eventFilter` on `cmd_input` cycling `self.shell.history`)!
    - *Right (Collapsible/Compact Reference Drawer):* Clean grouped monospace command cheat-sheet (General, Process, VFS, Subsystems) with **click-to-insert** command templates into `cmd_input`!

---

## G. Implementation Architecture

```
resources/
  fonts/                          [NEW] Bundled OFL IBM Plex Sans & JetBrains Mono .ttf files
app/
  application.py                  [MODIFY] Load bundled fonts via QFontDatabase on startup
prime_os.spec                     [MODIFY] Ensure resources/fonts/* included in PyInstaller bundle
ui/
  qt_compat.py                    [MODIFY] Add safe mock stubs if needed (QTabWidget, QIcon, QFontDatabase, QPropertyAnimation, QEasingCurve)
  themes/
    theme_manager.py              [MODIFY] Replace tokens with Warm Mineral & Midnight Slate + Jade palette + CHART_PALETTE + typography helpers
    light.qss                     [MODIFY] Full QSS rewrite (hairlines, 6px radii, tabs, splitters, combos, tables, scrollbars)
    dark.qss                      [MODIFY] Matching Midnight Slate QSS rewrite
  components/
    __init__.py                   [MODIFY] Export new reusable components
    icons.py                      [NEW] Theme-reactive 1.5px stroke QPainter monochrome vector icon generator
    telemetry_strip.py            [NEW] Hairline-divided horizontal/grid container for StatCard telemetry cells
    stat_card.py                  [MODIFY] Redesign visual structure as flat editorial telemetry cell (preserve API)
    sidebar.py                    [MODIFY] 212px refined rail, vector icons, live footer session hook
    navigation_item.py            [MODIFY] Crisp vector icon integration + 2.5px active Jade rail state
    header.py                     [MODIFY] Minimal 48px utility bar, vector theme icon, restrained status dot
    gantt_chart.py                [MODIFY] ThemeManager tokens, CHART_PALETTE, JetBrains Mono ticks
    memory_map.py                 [MODIFY] ThemeManager tokens, CHART_PALETTE, hatched free blocks, mono ruler
    page_frame_view.py            [MODIFY] ThemeManager tokens, mineral hit/evict states, JetBrains Mono
    disk_trajectory_widget.py     [MODIFY] ThemeManager-reactive dark/light canvas, Jade/Ochre/Terracotta trajectory
  main_window.py                  [MODIFY] Wire live DashboardPage refresh + subtle 140ms OutCubic page transition + theme re-polish hook
  pages/
    dashboard_page.py             [MODIFY] Asymmetric live telemetry + module index layout (preserve MODULE_DEFINITIONS)
    process_page.py               [MODIFY] Master-detail split layout, remove inline hex colors
    cpu_page.py                   [MODIFY] Focused Gantt studio, fix inspector VLine divider, remove inline hex colors
    memory_page.py                [MODIFY] Memory strip workbench, theme-aware note & compare dialog
    virtual_memory_page.py        [MODIFY] Cycle-by-cycle paging studio, theme-aware playback bar & dialog
    deadlock_page.py              [MODIFY] Matrix workbench, eradicate inline light-only hex styles
    file_system_page.py           [MODIFY] 3-pane desktop file explorer, eradicate inline light-only hex styles
    disk_page.py                  [MODIFY] Trajectory lab, segmented algorithm bar, eradicate inline hex styles
    security_page.py              [MODIFY] Persistent session bar + 3-tab segmented workbench, eradicate inline hex styles
    shell_page.py                 [MODIFY] Theme-adaptive JetBrains Mono console, Up/Down history cycling, reference drawer
tests/
  test_theme_manager.py           [MODIFY] Update expected hex tokens to verified Warm Mineral & Midnight Slate specs
  test_application_foundation.py  [VERIFY / EXTEND] Keep all 10 module checks passing; test bundled font/icon helpers
```

> **Zero Core Algorithm Changes:** `core/*`, `simulation/*`, and `models/*` remain 100% untouched. All enhancements (including Dashboard live state reading and Shell Up/Down history recall) stay cleanly inside `ui/` and `app/application.py`.

---

## H. Implementation Phases

1. **Phase 1 — Fonts, Tokens & QSS Foundation:**
   - Bundle OFL `IBM Plex Sans` and `JetBrains Mono` in `resources/fonts/`, load in `app/application.py`, update `prime_os.spec`.
   - Update `ui/themes/theme_manager.py`, `light.qss`, `dark.qss`, and `tests/test_theme_manager.py`.
2. **Phase 2 — Monochrome Vector Icon Engine & Shared Components:**
   - Create `ui/components/icons.py` and `ui/components/telemetry_strip.py`.
   - Redesign `stat_card.py`, `navigation_item.py`, `sidebar.py`, `header.py`, and ensure `ui/qt_compat.py` mocks remain compatible.
3. **Phase 3 — Application Shell & Live Dashboard:**
   - Update `ui/main_window.py` (theme propagation to custom painters, subtle `OutCubic` transition, live Dashboard data injection).
   - Redesign `ui/pages/dashboard_page.py` as an asymmetric live telemetry + module directory overview.
4. **Phase 4 — Custom Technical Visualizations:**
   - Upgrade `gantt_chart.py`, `memory_map.py`, `page_frame_view.py`, and `disk_trajectory_widget.py` to read `ThemeManager.get_instance().tokens` dynamically, use `CHART_PALETTE` and `JetBrains Mono`, and repaint cleanly on theme toggles.
5. **Phase 5 — Core Execution & Memory Pages:**
   - Redesign `process_page.py`, `cpu_page.py`, `memory_page.py`, and `virtual_memory_page.py` with tailored layouts and zero hardcoded hex colors.
6. **Phase 6 — Resource, File System, Security & Shell Pages:**
   - Redesign `deadlock_page.py`, `file_system_page.py`, `disk_page.py`, `security_page.py` (segmented tabs), and `shell_page.py` (theme-adaptive console + Up/Down history).
7. **Phase 7 — Light/Dark Theme, Retina & Responsive Verification:**
   - Run full `pytest -v` regression suite, launch GUI / headless checks across `1200x800` and `960x640` minimum sizes, verify scrolling, light/dark toggle refresh on every custom widget, and confirm zero missing resources.

---

## I. Risks & Mitigations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| **Inline `.setStyleSheet()` overriding QSS on theme toggle** | Dark mode leaves bright white boxes or dark unreadable text | Remove all hardcoded color inline styles from pages; use QSS objectNames/classes or connect `ThemeManager.theme_changed` to semantic helper classes (`[status="safe"]`, `[status="error"]`). |
| **UI Integration Test Breakage from Widget Refactors** | Existing tests query specific attribute names (`card_total.value_label`, `table_users`, `empty_label`, etc.) | Preserve exact public/tested attribute names across every page; keep all widgets constructed even inside tabbed `SecurityPage` views. |
| **Font Loading in Offscreen Tests & PyInstaller `.app`** | `QFontDatabase.addApplicationFont` before `QApplication` crashes Qt | Always invoke font registration *after* `QApplication` initialization inside `create_application()`, with graceful `Avenir Next` / `Menlo` fallback. |
| **Qt Animation Interference with Simulation / Offscreen Tests** | Animation timers delaying widget visibility (`isHidden()`) | Use `140ms` opacity transition strictly on page navigation when `QT_QPA_PLATFORM != "offscreen"` and `PYSIDE_AVAILABLE` is True; never animate simulation steps or visibility toggles tested synchronously. |
| **QSS `text-transform` / Property Polish Lag** | Qt doesn't auto-restyle dynamic `[active="true"]` or `[status="..."]` attributes | Call `style().unpolish(w); style().polish(w)` on dynamic property changes and connect `theme_changed` to custom `QWidget.update()` repaints. |

---

## Visual Concept Specification & Mockup

![PRIME OS Application Shell & CPU Scheduling Concept (Warm Mineral + Deep Mineral Jade)](/Users/foyezahmmednirob/.gemini/antigravity/brain/33ba9d95-c1f6-4adb-a7b4-d9a6e70637b5/prime_os_concept_mockup_1796189224486.jpg)

### Exact Shell & Representative Module Visual Spec (`CPU Scheduling`)
```
┌──────────────────┬────────────────────────────────────────────────────────────────┐
│ PRIME OS    v1.0 │  CPU Scheduling   · FCFS / SJF / Round Robin    ● Sim   [Dark] │
│ User-Space Sim   ├────────────────────────────────────────────────────────────────┤
├──────────────────┤  Algorithm: [ FCFS | SJF | Round Robin ]  q:[2]  [Run Sched]   │
│   Dashboard      │  + Add Process  ·  Sample Workload  ·  Import PM  ·  Clear     │
│   Process Mgmt   ├────────────────────────────────────────────────────────────────┤
│ ▌ CPU Scheduling │  AVG WAIT    │ AVG TURNAROUND │ AVG RESP   │ CPU UTIL │ THRUPT │
│   Memory Mgmt    │  7.75 ms     │ 13.75 ms       │ 7.75 ms    │ 100.0%   │ 0.17/t │
│   Virtual Mem    ├────────────────────────────────────────────────────────────────┤
│   Deadlock Avoid │  Execution Gantt Chart                          t = 0 / 24 tk  │
│   File System    │  ┌───────────┬───────────────┬─────────────┬────────┐          │
│   Disk Sched     │  │ P1 (6)    │ P2 (8)        │ P3 (7)      │ P4 (3) │          │
│   Security       │  └───────────┴───────────────┴─────────────┴────────┘          │
│   Command Shell  │  0           6              14             21       24         │
│                  │  [Reset] [Prev] [▶ Play] [Next]   Speed ───●── 500ms           │
│                  ├───────────────────────────────────────────┬────────────────────┤
│ ──────────────── │  Per-Process Metrics                      │ Execution State    │
│ KERNEL: USER-SPC │  PID │ Name │ Arr │ Bur │ Cmp │ TA │ Wait │ Active Core:       │
│ SESSION:student1 │  P1  │ P1   │  0  │  6  │  6  │  6 │   0  │ P1 (rem: 6 ticks)  │
│                  │  P2  │ P2   │  1  │  8  │ 14  │ 13 │   5  │ ────────────────── │
│                  │  P3  │ P3   │  2  │  7  │ 21  │ 19 │  12  │ Ready Queue:       │
│                  │  P4  │ P4   │  3  │  3  │ 24  │ 21 │  18  │ P2 → P3 → P4       │
└──────────────────┴───────────────────────────────────────────┴────────────────────┘
```

---

## Verification Plan (Post-Approval)

### Automated Tests
1. `cd /Users/foyezahmmednirob/Desktop/OS_Project/PRIME_OS && .venv/bin/pytest -v` — verify all 261+ tests pass (with `tests/test_theme_manager.py` updated to the newly approved tokens).
2. `cd /Users/foyezahmmednirob/Desktop/OS_Project/PRIME_OS && .venv/bin/python3 -m compileall -q app core models simulation tests ui` — verify zero syntax/import errors.

### Manual & Headless Desktop Verification
1. Launch `python -m app.main` locally and inspect all 10 sidebar pages at `1200x800` and `960x640` in both **Warm Mineral (Light)** and **Midnight Slate (Dark)** themes.
2. Verify all custom-painted canvases (`GanttChartWidget`, `MemoryMapWidget`, `PageFrameWidget`, `DiskTrajectoryWidget`) dynamically repaint on theme switch with crisp Retina text and zero clipping.
3. Verify shared state across Dashboard, Process Management, VFS, Security, and Shell (including Up/Down command history in Shell).
4. Re-run `./scripts/build_macos.sh` to verify standalone macOS `.app` bundle packages `resources/fonts/` cleanly.
