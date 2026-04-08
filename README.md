# nUI — TouchDesigner VJ Mixer

A live performance VJ tool built natively in TouchDesigner — 8-channel HAP video mixer with a clip launcher grid, real-time compositing, and full MVC architecture in pure Python.

Built for live use at **SAT Satosphere** (Montreal). Designed as a TD-native alternative to Resolume Arena.

**TL;DR:** Production-ready real-time VJ system · 160 clips loaded simultaneously · 8-channel 4096×4096 playbck · ~3.4 GB VRAM · zero-latency switching · Python MVC

---

## Problem

Existing VJ tools (e.g. Resolume) are limited in:
- compositing flexibility
- access to advanced processing pipelines
- integration with custom real-time systems

TouchDesigner provides full control over rendering and processing, but lacks a scalable interface for live performance.

## Solution

nUI bridges this gap by combining:
- TouchDesigner's full processing capabilities
- a performance-ready clip launcher interface
- scalable multi-channel architecture

This allows:
- custom compositing pipelines (per slot, channel, and master)
- integration of generative networks and real-time systems
- synchronized playback of complex visual setups (e.g. UE renders)

## Use Cases

- Live VJ performance
- Fulldome projection (e.g. SAT Satosphere)
- Multi-screen installations
- Interactive media setups
- Hybrid setups combining video playback and generative visuals

---

## Demo

▶️ **[Live Demo Video](https://youtu.be/lboYgghbt6w)**

---

## What it does

nUI is a clip launcher and video mixer designed for live VJ performance:

- Load hundreds of HAP video clips into a scrollable **5×8 grid** (expandable to unlimited rows)
- **8 simultaneous channels** composited in real time — blend modes configurable per channel
- **Instant switching** between clips with no loading stutter
- **Scene triggering** — fire an entire row across all 8 channels simultaneously
- Per-slot **insert FX chain** — each slot has its own compositing insert point
- **Drag & drop** clip loading directly into slots
- **Copy / paste / cut** slots including FX chain state
- **Snapshot & restore** — save and reload full grid state
- Per-channel and master **preview monitoring**
- Real-time **FPS and VRAM indicators** in UI

---

## Architecture

```
nUI.tox
├── controller/
│   └── logic/
│       ├── grid_controller.py   ← MVC Controller: all user interaction logic
│       ├── grid_model.py        ← MVC Model: virtual grid state, offset, active clips
│       ├── grid_view.py         ← MVC View: UI updates, button states, player routing
│       ├── slot_data_manager.py ← slot CRUD: path, mode, label, copy/paste, snapshot
│       └── row_manager.py       ← dynamic row insert/delete/reorder
├── player/
│   ├── channel_1..8/            ← 8 independent playback channels
│   │   ├── player_1             ← MovieFileIn A (active)
│   │   ├── player_2             ← MovieFileIn B (preloaded)
│   │   ├── switch1              ← instant A/B switch
│   │   └── channel_logic        ← per-channel playback Python module
├── UI/
│   ├── clip_launcher/           ← scrollable slot grid (Panel COMPs)
│   ├── scene_launcher/          ← scene trigger buttons
│   └── channel_controls/        ← select, stop, master controls
└── execute_on_start             ← system bootstrap and grid sync
```

---

## Key Engineering Decisions

### Dual MovieFileIn per channel (VRAM optimization)
The naive approach — one `moviefilein` per slot — collapses under real content. With 160 HAP clips loaded simultaneously, VRAM usage becomes unmanageable.

Instead, each of the 8 channels uses **two** `moviefilein` operators (A and B). Only the active clip occupies VRAM at full resolution. When switching, the new clip loads into the idle player while the active one is still playing — then a `switch1` TOP flips instantly. No stutter, no black frame.

Tested with 160 HAP clips (1–15 GB each, 4096×4096):
- **nUI VRAM usage: ~3.4 GB** (RTX 4080 Laptop, 12 GB card)
- **Resolume Arena VRAM usage: ~3.7 GB** on the same content (DXV codec, its native format)

Lower dedicated VRAM usage despite HAP being a higher-bandwidth codec than DXV — achieved through the dual MovieFileIn architecture where only 8 clips occupy GPU memory at any time, regardless of total library size.

### MVC in TouchDesigner
Most TD projects mix logic, state, and UI into callbacks scattered across the node network. nUI separates these cleanly:

- `GridModel` — pure state, no TD API calls
- `GridView` — all UI and player routing, reads from model
- `GridController` — handles all user events, coordinates model + view

This makes the codebase testable, readable, and extensible without touching the node network.

### Dynamic row system
Rows are not hardcoded. `row_manager.py` handles inserting, deleting, and reordering rows at runtime — including syncing the physical Panel COMPs, scene buttons, and the virtual grid state in the model simultaneously.

### Per-slot insert FX chain
Each slot has its own `insert` COMP — a mini node network where the user can drop any TD operators (color correction, effects, feedback, etc.). On activation, the slot's insert output is routed into the channel. On deactivation, it's disconnected cleanly and its state is preserved.

### Slot state persistence
Player settings (speed, loop mode, cue point, blend mode, etc.) are saved to a `table2` DAT inside each slot on deactivation, and restored on next play. Copy/paste transfers both the clip path and the full player state.

### Bootstrap system
On start, `execute_on_start` registers a `systems` dictionary into TD's storage — a central registry of controller/model/view paths. Any module can resolve dependencies without hardcoded paths, making the component relocatable inside any project.

---

## Performance

| | nUI (HAP) | Resolume Arena (DXV) |
|---|---|---|
| Dedicated VRAM (8 active channels) | ~3.4 GB | ~3.7 GB |
| Simultaneous channels | 8 | 8 |
| Switch latency | 0 frames | 0 frames |
| Max tested clips | 160 | 160 |
| GPU utilization | 48% | 48% |

*Benchmarked on RTX 4080 Laptop GPU (12 GB). nUI used HAP codec, Resolume used DXV — optimal native codec for each.*

---

## Slot Modes

Each slot has two modes (toggleable):

| Mode | Behaviour on click |
|---|---|
| `stop` | Empty slot stops the channel |
| `bypass` | Empty slot leaves channel unchanged |

## Known Issues (v1.0)

- Keyboard shortcuts (Ctrl+C/V/X) may conflict with TouchDesigner's own shortcuts when the network editor and UI are open simultaneously. Workaround: use right-click context menu or close the network editor during performance.
- Minor UI scaling glitch on stop buttons observed in some configurations. Does not affect playback functionality.

---

## File Structure

```
nUI_001.tox          ← drop into any TouchDesigner project to use
```

All Python logic lives inside the `.tox` as Text DATs — exported here for readability:

```
src/
├── grid_controller.py
├── grid_model.py
├── grid_view.py
├── slot_data_manager.py
├── row_manager.py
├── channel_logic.py
├── slot_logic.py
├── channel_select_logic.py
└── execute_on_start.py
```

---

## Requirements

- **TouchDesigner** 2023.11+ (free non-commercial or commercial license)
- **Windows** (tested) / macOS (untested)
- HAP codec recommended for best performance ([HAP codec](https://hap.video/))

---

## Roadmap (v2.0)

- MIDI integration (Akai APC40) — LED feedback + full hardware control
- Responsive UI panels (resolution-independent scaling)
- BPM sync and beat-quantized triggering
- OSC input support

---

## About

Built by **Danila Sergienko** — AV engineer and developer based in Montreal.  
Used in live performance at **SAT Satosphere**.  
Planned release for the VJ community on Patreon (v2.0).

---

*v1.0 — April 2025*
