# ResearchModule workspace guidance

## Behavioral guidelines

These guidelines reduce common LLM coding mistakes and apply together with the project-specific instructions below. They bias toward caution over speed; use judgment for trivial tasks.

### 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:

- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them; do not pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop the work that depends on it, name what is confusing, and ask. This is especially relevant to the still-open calibration procedure and hardware mapping.

### 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No flexibility or configurability that was not requested.
- No error handling for impossible scenarios. Connection failures, cancellation, and cleanup of selected relays are real scenarios in this project and still need the handling described below.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

### 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:

- Do not improve adjacent code, comments, or formatting.
- Do not refactor things that are not broken.
- Match existing style, even if you would do it differently, using the Python conventions below.
- If you notice unrelated dead code, mention it; do not delete it.

When your changes create orphans:

- Remove imports, variables, and functions that your changes made unused.
- Do not remove pre-existing dead code unless asked.

The test: every changed line should trace directly to the user's request.

### 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:

- "Add validation" becomes "Write tests for invalid inputs, then make them pass."
- "Fix the bug" becomes "Write a test that reproduces it, then make it pass."
- "Refactor X" becomes "Ensure tests pass before and after."

For multi-step tasks, state a brief plan:

```text
1. [Step] -> verify: [check]
2. [Step] -> verify: [check]
3. [Step] -> verify: [check]
```

- Strong success criteria let you loop independently. Weak criteria such as "make it work" require clarification before dependent implementation.
- Choose checks that establish the requested behavior. For trivial documentation changes, inspect the resulting text; do not add a test framework. For Python behavior changes, isolate device dependencies for offline tests where possible and keep physical measurement verification within the agreed plan.
- Do not claim hardware behavior is verified by an offline test. State any remaining integration or measurement checks explicitly.

These guidelines are working when diffs contain fewer unnecessary changes, overcomplication causes fewer rewrites, and clarifying questions come before implementation rather than after mistakes.

## Project context

- The `ionlab/` directory is the IonLab repository. Development for this project is limited to the Python code under `ionlab/python/`, with the current lab-automation prototype in `Develop_Python_Lab_Automation/`. The older `ionlab/matlab_legacy/` code is optional reference material only; consult it when useful and do not develop or modify it for this project.
- The Python prototype has an LCD/menu-driven controller, GPIO outputs, and Thales Remote control of Zahner equipment. `actions/thales_handler.py` wraps the Thales connection and EIS setup/run. `actions/zahner_core.py` coordinates CAN messages, channel numbering, relay switching around EIS, and completion feedback. `actions/zahner_Wartung.py` provides a reference EIS workflow but currently does not call its imported relay helpers.
- The low-level relay API exposes independent GPIO operations, including an all-on operation; it does not enforce exclusive channel selection. Existing sequencing in `zahner_core.py` is code behavior, not proof of the actual multiplexer wiring or safe behavior on every failure path.
- `Forschungsmodul_Röder.txt` is the local source of project context and open research ideas. The setup described there is summarized below; the notes do not establish that every behavior is implemented or hardware-verified.
- The existing `ThalesHandler.connect()` calls `calibrateOffsets()`. Keep that device offset routine distinct from the planned end-to-end calibration measurement through the multiplexer using a dummy cell; do not assume one substitutes for the other.

## Measurement setup from the project notes

- Basytec and its PC software perform cell cycling. The custom Python remote-control unit receives measurement commands over CAN, translates their parameters for Zahner/Thales, starts EIS, waits for completion, and sends completion information back over CAN so Basytec can continue. Preserve the distinction between a measurement request, measurement completion, and subsequent cycling.
- The controller communicates over TCP/IP with Thales software running on the measurement PC. The Zahner instrument is connected to that PC over USB. A Thales output path therefore belongs to the measurement PC, not automatically to the Python controller's filesystem.
- Each control unit controls eight multiplexer channels individually. The multiplexer connects Zahner to the selected channel; never select two measurement channels at the same time. Verify the actual wiring, channel map, switching behavior, and interlocks with the hardware owner.
- During EIS, the selected cell channel is physically disconnected from Basytec. Do not assume normal Basytec cell-channel information remains available during that interval. The controller's CAN completion message is a separate part of the workflow.
- The maintenance entry point `actions/zahner_Wartung.py` starts a configured EIS measurement, but the notes explicitly identify channel selection as missing from that workflow. The output menu can switch relays manually; agree how channel selection should be integrated into maintenance before treating it as a complete measurement procedure.
- `wartung_config.json` supplies maintenance measurement settings. Its `speicherOrt` must name an existing physical directory on the PC running Thales. Confirm the host and destination before a measurement; a local path on the controller does not establish that Thales can save there.
- The operator interface is a four-row, 20-character LCD. The physical button arrangement in the notes is left=BACK, right=CANCEL, center=SELECT, top=UP, and bottom=DOWN. Continue passing input through `get_event` so the workflow can use the existing input interface.

## Active research goal: dummy-cell calibration before real measurements

Plan a procedure that can be run before measuring real cells, using a dummy cell through the Zahner and multiplexer path. The purpose is to check the complete measurement chain and establish how to recognize a valid result. The exact dummy-cell design, measurement procedure, automation boundary, and acceptance criteria are not decided yet.

- Work with the user to settle the measurement and hardware plan before implementing or running a new automated calibration sequence. Keep unresolved choices explicit; do not present proposals as approved requirements.
- In planning, cover at least: what the dummy cell represents and its known values; which EIS settings and outputs matter; how the measurement is routed through the multiplexer; channel identification and one-channel-at-a-time behavior; safe switching and failure handling; comparison against expected results and pass/fail limits; result naming, metadata, and storage; and how the calibration is repeated or compared across channels.
- Verify Zahner/Thales behavior and the physical multiplexer wiring before relying on code comments or example GPIO pin settings. Never infer channel mapping from relay index alone.
- First develop and check the Thales-facing maintenance functionality on the PC running Thales, as the notes recommend. Once that works, integrate the LCD/status presentation and `get_event` button interaction, then deploy to the control unit. Use the dummy cell for commissioning; do not use a real cell as a substitute for an early hardware test.
- Preserve the existing Basytec/Zahner operating boundary described in the project notes, and verify the wiring and isolation requirements with the hardware owner before changing switching behavior.
- The project notes say `actions/thales_handler.py` is shared with its original developer; coordinate before changing its existing functions. Prefer a small, separately reviewable design and implementation once the procedure is agreed.
- When a procedure is approved, record the approved settings, hardware/channel map, expected response, acceptance limits, and test evidence alongside its implementation so later runs are reproducible.

## Research planning and outstanding work

- Put a research question and testable hypothesis at the center of the plan. The notes suggest differences in measurement response between channels and whether validation can reduce deviations as possible questions; these are candidates to discuss, not established hypotheses or demonstrated effects.
- Reading and processing Zahner measurement results is explicitly outstanding in the notes; `ThalesHandler.read_data()` is currently a placeholder. Plan how to obtain the actual spectra and metadata before implementing comparisons or acceptance decisions. A successful EIS call alone does not establish that the resulting data were retrieved or checked.
- Decide together whether maintenance/calibration is manual, automatic, or staged between the two. Its trigger, channel-selection procedure, dummy-cell connection, evaluation, and relationship to the real measurement remain open design choices.
- Later research may evaluate the agreed procedure with real cells and deliberately introduced faults to study detection, as the notes propose. Define the hypothesis, fault scenarios, and evaluation criteria before those experiments; they are not part of initial dummy-cell commissioning.
- Consult Thales Remote documentation and its GitHub examples when resolving API behavior. Check examples against the actual installed version and existing wrapper contracts before adopting them.
- The notes also mention fixed meetings (written as "15"), a safety briefing, an introductory presentation after a few weeks, and code-access enablement. Their dates, precise meaning, and completion status are unspecified; clarify them when relevant to scheduling or lab work rather than assuming they are completed or booked.

## Working style

- Inspect the relevant Python automation files and project notes before changing hardware-control behavior. Base implementation decisions on the Python code; consult the MATLAB reference material only when it helps answer a specific question.
- Distinguish implemented behavior from hardware-verified behavior. Do not claim a successful calibration from code inspection or simulation alone.
- Use meaningful offline checks and tests appropriate to the requested implementation, following the goal-driven guidelines above. Run hardware operations only within the agreed measurement plan. Clearly identify any assumptions that still need physical verification.

## Where to put changes

All Python paths below are relative to `ionlab/python/Develop_Python_Lab_Automation/`.

- `main.py` owns application startup, the top-level event loop, and final cleanup. `menus.py` declares the menu tree using `MenuItem`; register new menu actions there.
- `actions/` holds application workflows and device wrappers. Follow `actions/outputs_relays.py` for a menu action with local state and rendering helpers, `actions/can_handler.py` for a connection wrapper, and `actions/zahner_Wartung.py` for the shape of the existing reference-measurement flow. Review their behavior before reusing it.
- `hardware/` holds GPIO setup, input events, and output primitives. Use its existing functions from workflows instead of duplicating pin access in a new action.
- `ui/lcd_menu.py` owns menu navigation and display integration. Its controller also forwards LCD text to the web display; use the supplied `lcd` object so that integration remains effective.
- Put GPIO pins, output polarity, display dimensions, and button debounce settings in `config.py`. The maintenance workflow reads measurement settings from `wartung_config.json`; extend the existing configuration mechanism deliberately rather than scattering settings through menu code.
- Keep additions small and organized by purpose, consistent with `ionlab/python/README.txt`. Introduce a class for persistent device/connection state when appropriate, as `CanHandler` and `ThalesHandler` do. Use ordinary functions for menu actions and simple helpers. Do not introduce an application framework, async event loop, or generic plugin architecture for a focused feature.

## Python coding conventions

- Use four spaces per indentation level and preserve UTF-8 text and the encoding header where present. Match nearby quote and import formatting; do not reformat unrelated lines. Group a long local import with parentheses, as in `hardware/gpio_outputs.py`.
- For new reusable functions and helpers, follow the prevalent `snake_case` names such as `set_relay`, `get_event`, and `configure_measurement`; use `PascalCase` for classes and uppercase names for new constants. Existing German or mixed-case names such as `Geraet`, `Speicher_Ort`, `program2`, and `statusAnzege` are existing interfaces: preserve them and their callers unless renaming is part of the task.
- Python comments, docstrings, operator prompts, and log messages are mostly German. Continue that language in the controller code, while keeping established technical names such as CAN, EIS, and Thales. Use a short module docstring and comments explaining hardware meaning, units, or workflow phases; larger actions use section comments for those phases.
- Prefer explicit loops and `if`/`elif` branches, plain lists/dictionaries, and short local helpers. The code uses nested `render()` helpers and local variables for action state. Match that approach rather than adding decorators, metaprogramming, or a new state-management framework.
- Type annotations are selective: `MenuItem` annotates its callback and child list, and GPIO helpers annotate indices and logical states. Add useful annotations at new boundaries without requiring annotations across existing modules or replacing dictionary parameters with a new model type.
- Use the existing `logging.info`, `logging.warning`, and `logging.error` approach for device operations and failures. Follow the nearby message language and formatting. Use the existing logging setup rather than introducing another logging system.
- Matching style does not require copying defects or unfinished code. Do not add bare `except:`, silently ignored measurement failures, obsolete commented-out implementations, or unexplained magic values merely because they appear in an older module. Fix behavior within the requested scope and preserve external contracts.

## Python interfaces and control flow

- A menu action accepts `(lcd, get_event)` and returns control to the menu when finished. The menu controller calls actions synchronously. Preserve that calling convention and avoid introducing background execution without addressing how completion, errors, and cancellation reach the menu.
- Read input through `get_event(timeout=...)` and the existing string events `UP`, `DOWN`, `SELECT`, `BACK`, and `CANCEL`. Timeouts can return `None`. Follow the short polling loops in existing actions; do not access GPIO buttons directly from a new workflow. Define and implement the action's BACK/CANCEL behavior explicitly.
- LCD output uses `lcd.text(text, row)` with rows 1 through 4 and 20 columns. Keep prompts short, clear stale rows, and truncate or pad changing text as the surrounding display code does. Preserve German operator labels and established button terminology.
- GPIO helper indices are zero-based and their `on` argument is a logical Boolean; `hardware/gpio_outputs.py` applies configured polarity. Displayed/CAN channel numbers are a separate concept: `zahner_core.py` uses `filter + 1 + offset`, with device offsets 0, 8, 16, or 24. Keep these meanings explicit and verify the physical mapping before using them for a new sequence.
- Measurement settings are plain dictionaries. Preserve the exact existing keys and their case, including `Mode`, `Pad`, `Ampl`, `bias`, `lowfreq`, `upperfreq`, `MesperLT`, `StepsLT`, `MesPerGT`, and `StepsGT`. Trace the producer and consumer before changing a key or value; a similarly named mode or PAD value is not interchangeable.
- Device wrappers generally return `True`/`False` for operations and log exceptions. Preserve those contracts for existing callers and check their results in new code before proceeding or reporting success. Do not silently switch an existing API to exception-only signaling.
- Use explicit cleanup, following `try`/`finally` in `main.py` and `actions/outputs_relays.py`. A workflow that acquires a connection, starts a timer, or selects a relay must account for release on completion, cancellation, and failure. Do not assume a copied watchdog or a disconnect call covers the full measurement or safely stops the instrument.

## Development and verification workflow

- Before editing an interface, trace its callers, configuration keys, and side effects. If a `.codegraph/` directory exists at the repository root, use CodeGraph first for code discovery; otherwise use ordinary source searches. Do not create an index as part of an unrelated change.
- No project-wide formatter configuration, Python dependency manifest, or automated Python test-runner configuration was found during this inspection. Follow the concrete file conventions above; do not impose a formatter or invent a setup/test command without checking the checkout and task requirements.
- The Python controller uses imports rooted at its application directory, and the maintenance JSON path is relative to the working directory. Account for that layout when documenting or adding entry points.
- Reading or importing controller modules is not necessarily inert: `hardware/gpio_buttons.py` imports Raspberry Pi GPIO and starts an HTTP-server thread at import time, while other modules configure log files. Use source inspection for exploration and isolate hardware/network dependencies in any approved offline check.
- Keep changes focused. Preserve existing Python APIs, file names, configuration schemas, and local language; avoid unrelated renaming, formatting, dependency changes, or restructuring. Explain any necessary departure from an existing convention.
- Report the checks actually performed and distinguish source review, offline checks, Thales integration, and physical measurements. Hardware success requires evidence from the intended setup.
