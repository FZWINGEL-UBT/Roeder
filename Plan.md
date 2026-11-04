# Dummy-cell reference measurement plan

Date: 2026-10-11

Status: proposed design for joint planning. Implementation and hardware verification are still pending.

## Goal and agreed scope

Before measuring real cells, run a guided reference measurement through the Zahner and multiplexer using a dummy cell. The operator connects the dummy cell at the normal cell terminals; the software runs EIS, reads the spectrum, compares it with a defined reference, and saves the result for the selected channel.

- The first version performs a reference check. Calculating and applying corrections to subsequent measurements is deferred.
- Development is limited to Python and follows the workspace `AGENTS.md`. MATLAB is optional reference material.
- The user understands that the dummy cell connects like a real cell. Its circuit, model, and exact connection are not yet known.
- The proposed initial workflow checks one channel at a time, with the operator moving the dummy cell between channels. An automatic eight-channel run depends on the actual fixture and remains undecided.

The circuit and permitted measurement settings must be identified before the first physical measurement. Until a documented expected response and acceptance limits exist, the software can collect measurements but must report that a reference is missing rather than pass or fail.

## Operator workflow

```mermaid
flowchart LR
    A["Select channel"] --> B["Connect dummy cell"]
    B --> C["Confirm setup"]
    C --> D["Run EIS"]
    D --> E["Stop output and release channel"]
    E --> F["Read and evaluate spectrum"]
    F --> G["Save and show result"]
```

1. **Prepare the measurement.** Start maintenance while the normal measurement workflow is idle. Select the channel and load the agreed measurement settings. Show the channel and dummy-cell identity before starting.
2. **Connect and confirm.** The operator connects the dummy cell and confirms the setup.
3. **Select and measure.** Use the verified switching sequence to select exactly one channel, allow the required settling time, then run EIS.
4. **Finish and evaluate.** Confirm the measurement has stopped, perform the agreed output and relay cleanup, retrieve the spectrum, and evaluate it.
5. **Show the outcome.** Display a short German status on the four-row, 20-character LCD and save the full evidence on disk. The operator can repeat the measurement or move to another channel.

Cancellation and timeout handling are part of this sequence. If the instrument's state becomes uncertain, the workflow stops progressing to another channel until that state is resolved. The exact stop and relay-release sequence must be established against the actual equipment; disconnecting a network connection alone is not proof that the instrument has stopped.

## Reference and evaluation

The expected impedance of the dummy cell is currently unknown. Evaluation develops in the following stages:

| Available information | Supported conclusion |
| --- | --- |
| No defined reference | Save and plot the measurement; report "reference missing." |
| Documented expected response and tolerances | Compare measured impedance magnitude and phase across the required frequency range; report pass or fail. |
| Previous measurements of the same setup | Assess repeatability and drift. A previous measurement alone does not establish accuracy. |

Acceptance limits should account for the dummy-cell specification, measurement conditions, and observed repeatability. Define them before evaluating a measurement intended to establish a pass.

Distinguish the outcomes explicitly:

- **Pass:** a complete measurement satisfies the agreed reference limits.
- **Fail:** a complete measurement exceeds the agreed reference limits.
- **Reference missing:** data were collected, but the reference or acceptance limits are not established.
- **Error:** measurement, retrieval, or evaluation could not complete, including a missing or incomplete spectrum.
- **Aborted:** the operator cancelled the workflow.

A pass applies to the tested channel and conditions. It does not establish performance for untested channels or changed measurement conditions.

## Saved evidence

For each run, retain:

- Original spectrum.
- Channel and dummy-cell ID.
- Timestamp and measurement settings.
- Reference and acceptance limits used, when available.
- Calculated deviations, outcome, and any error or cancellation information.

Associate the spectrum reliably with the run that produced it. The result must not be inferred solely from the measurement function's success flag.

## Python implementation structure

The application is under `ionlab/python/Develop_Python_Lab_Automation/`. Keep the implementation small and compatible with the existing style.

| Piece | Responsibility |
| --- | --- |
| Existing maintenance action in `actions/zahner_Wartung.py` | Channel selection, prompts, button handling, and LCD result. Preserve the `(lcd, get_event)` interface. |
| One new calibration module, with its filename to be chosen during implementation | Measurement coordination, spectrum evaluation, and result saving. Callable from a PC without GPIO or LCD imports. |
| Existing GPIO helpers in `hardware/gpio_outputs.py` | Channel switching through a small, explicit selection and cleanup routine. |
| Existing Thales wrapper in `actions/thales_handler.py` | Connection and measurement commands, with necessary changes coordinated with its original developer. |
| Maintenance JSON configuration | Measurement settings, dummy-cell ID, reference location, and agreed acceptance limits. |

Use the existing functions, dictionaries, device wrappers, German messages, and synchronous menu conventions. The design does not require a new application framework.

For spectrum retrieval, Zahner provides `ThalesFileInterface`, which transfers measurement files from the Thales PC to Python. This provides a supported route when Python later runs on the control unit. Verify compatibility with the installed version before implementation: [Zahner file-interface documentation](https://doc.zahner.de/thales_remote/file_interface.html).

The Thales output directory belongs to the PC running Thales. Keep that location distinct from any local directory receiving transferred files.

## Existing behavior to address within this work

These findings come from source inspection and have not been verified against physical hardware:

- `actions/zahner_Wartung.py` cancels its watchdog before calling `run_eis()`, so that timer does not cover the EIS measurement.
- `ThalesHandler.read_data()` is a placeholder. Measurement results still need to be obtained and evaluated.
- `wartung_config.json` assigns `Pad4ModeVOLTAGE` to `Mode`. The wrapper expects a potentiostat mode in that field and falls back to galvanostatic operation for the current value. Establish the actual dummy-cell protocol before reusing these defaults.
- The maintenance workflow does not call its imported relay helpers. Its channel selection must be integrated deliberately, using the verified mapping and switching sequence.

Coordinate changes to existing `ThalesHandler` functions with the original developer, as required by `Forschungsmodul_Röder.txt`. Keep fixes focused on the agreed reference-measurement workflow.

## Development steps and success criteria

1. **PC measurement and retrieval** -> Verify that a complete spectrum from the identified dummy cell is saved and reliably associated with its measurement settings. Establish the permitted protocol and stop behavior before running it.
2. **Reference evaluation** -> Verify evaluation offline using saved spectra, including acceptable results, known deviations, missing reference information, and incomplete data. Define the reference and acceptance limits from documented specifications and measurement evidence.
3. **Controller integration** -> Add channel switching and LCD interaction. Verify one channel first, then cancellation and error handling, followed by repeated measurements across channels. Record the actual hardware evidence separately from offline checks.

The first useful milestone is one reproducible dummy-cell measurement with saved data and settings. Once that works, establish the reference and acceptance criteria from actual evidence.

## Open decisions

- Dummy-cell circuit or model, component values and tolerances, and permitted excitation and bias.
- Exact wiring, measurement terminals, channel mapping, switching sequence, and settling time.
- Required frequency range, measurement mode, PAD usage, and acquisition settings.
- Documented reference response, acceptance limits, and repeatability assessment.
- Installed Thales and Python-library versions, file retrieval behavior, and reliable abort/timeout handling.
- How the saved reference-check outcome is used before starting a real measurement; automatic enforcement is not yet specified.

