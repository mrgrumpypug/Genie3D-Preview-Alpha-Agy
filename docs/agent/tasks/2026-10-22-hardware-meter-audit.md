# 2026-10-22-hardware-meter-audit — Status telemetry accuracy

- Status: complete (audit only; recommendations not implemented)
- Updated: 2026-10-22
- Owner: Codex
- Goal: audit CPU/GPU/RAM/VRAM sources, normalization, sampling and misleading zero readings; distinguish confirmed defects from runtime hypotheses.
- Scope: read-only application investigation and bounded live OS/driver telemetry. No model workload, app restart or application source modification.
- Owned files: this task. Shared append-only AGENT_UPDATES.md and CHANGELOG.md; relevant state documentation.
- Baseline: main; pre-existing frontend and shared documentation edits preserved.

## Checkpoints

- Read MANDATORY, shared handoff/latest updates, STATE/index, operations and genie-task skill. Initial overview packet exceeded 24000 characters; enlarged attempt hit host console encoding, to retry with UTF-8.
- Traced App StatusBar -> get_hardware_stats/hardware-stats -> hardware_monitor.rs -> Windows GetSystemTimes/GlobalMemoryStatusEx and NVML GPU index 0.
- Confirmed one-second poll, no timestamp/stale detection, no device selection, no graphics/copy/video breakdown. Driver utilization failure is null/N/A in main value but tooltip substitutes 0. RAM API failure substitutes zero. NVML initialization is attempted once.
- Overview packet succeeded with PYTHONIOENCODING=utf-8 and --max-chars 110000 into local temp, without exporting private context.

## Findings

1. GPU: hardware_monitor.rs:139 selects NVML device index 0; :165 reads nvmlDeviceGetUtilizationRates directly. There is no core-count division error. This is driver-reported activity time, not core occupancy or percent of theoretical throughput. Source: https://docs.nvidia.com/deploy/nvml-api/latest/api/structnvmlUtilization__t.html (driver sampling period 1/6 to 1 second). Generic GPU label does not communicate this limitation.
2. Confirmed device coverage limitation: Intel Iris Xe and NVIDIA RTX 4060 Laptop GPU are installed. Only the first NVIDIA adapter is monitored, independent of viewport or backend device choice. Windows GPU numbers are not interchangeable with NVML indices. No AMD/Intel GPU support or GPU selection, nor engine breakdown (copy/video/3D/compute). Windows overall GPU reporting uses the busiest engine: https://devblogs.microsoft.com/directx/gpus-in-the-task-manager/ . Do not average engine percentages or divide by core count.
3. Sampling: Rust sleeps 1000 ms between polls, without interval history, average/peak or timestamp. Short driver windows can leave gaps between observations; missed workload bursts are plausible, not measured here. Last values remain displayed indefinitely if broadcasts stop. A loaded model/allocated VRAM does not imply current GPU computation.
4. Failure presentation: main GPU value is N/A on NVML query failure, but App.tsx:312 tooltip converts missing usage/VRAM to zero. Initialization failure is never retried; gpu_available indicates initialization success rather than current measurement validity. RAM/GetSystemTimes API failures are converted to zeros, which can masquerade as real idle/free results; next CPU delta after a failure can also be distorted. Initial command returns default zero CPU/RAM before the first sample. Non-Windows monitoring broadcasts defaults rather than real telemetry.
5. CPU: busy=(kernel+user-idle)/(kernel+user), using differences between system counters. This correctly normalizes across logical processors on this 20-thread host. One fully busy logical processor contributes approximately 5%, not 100%. This is system-wide busy time, not Genie process CPU or a guarantee of Task Manager parity (frequency-based utility differs). Microsoft documents the >64-logical-processor group limitation: https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getsystemtimes .
6. RAM: Windows total physical minus available physical, system-wide. Not app allocation, committed memory or pagefile usage. Valid source for physical pressure, insufficient to audit a leak or commit exhaustion alone.
7. VRAM: NVML used/total device memory for the selected NVIDIA adapter; not PyTorch allocations, memory-bandwidth utilization or Windows shared GPU RAM. No evidence of fabricated successful values. Windows/driver memory accounting need not match exactly.
8. Units/colors: RAM and VRAM divide by 1024^3 but show GB; should say GiB (or use decimal conversion). Total RAM rounds to integer while used RAM rounds to one decimal. HardwareMeter applies memory-style amber/red thresholds to CPU/GPU as well; high compute utilization alone is not evidence of a fault, thermal problem or memory pressure. isMemory prop is unused.

## Live evidence (2026-10-22; no generation started)

- nvidia-smi identified RTX 4060 Laptop GPU, driver 616.92. Initial reading and five subsequent one-second-spaced invocations all returned GPU 0%, memory-controller utilization 0%, VRAM 236/8188 MiB. Thus zero is independently reported by the driver; no arithmetic bug established. Not a simultaneous comparison with the running native frontend.
- Windows GPU Engine counters returned active 3D instances (~20-27% individual process readings) on LUID 0x12270. Adapter memory snapshots show zero dedicated and ~1.52 GiB shared on that LUID; another LUID has ~240 MiB dedicated. LUID-to-physical-device identity was not resolved; these are not proof that the NVIDIA utilization contradicts Windows. Never sum these per-process percentages into a whole-GPU reading without engine/device aggregation.
- OS snapshot: total visible RAM 16395364 KiB, free physical 2063088 KiB (~13.67 GiB used / 15.64 GiB total at that later instant). The user's screenshot is a different time and is not expected to match.
- One nvidia-smi attempt with unsupported -c bounded-count syntax failed; replaced with five bounded PowerShell invocations, all successful. No persistent monitor remains.

## Recommended bounded implementation follow-up

- Preserve NVML as a clearly described NVIDIA activity reading. Enumerate adapters and show identity; use stable PCI/UUID or LUID mapping when joining driver and Windows counters. Add a Windows engine view when overall desktop GPU activity is the intended metric. Keep activity and SM occupancy distinct.
- Add sample timestamp, unknown/stale state and bounded NVML reconnect; never replace unavailable metrics with zero. Label physical RAM/dedicated VRAM/system scope and GiB correctly.
- To assess burst capture, compare timestamped NVML and mapped Windows engine readings through one explicitly chosen real generation, including CPU/offload/disk stages. Faster polling may reduce gaps but cannot improve the driver's underlying sampling resolution; label any average/peak and its window.

## Validation

- Source trace and five bounded live driver queries PASS; Windows RAM/device/engine inspection completed with device-mapping limitation above.
- python scripts/agent_context.py check initially PASS (296 source fingerprints). Final recheck reports concurrent source drift in features/phone/remoteClient.ts and remoteDesktop.ts and stale generated index; these unrelated files were not edited or rebaselined by this audit. Scoped git diff --check PASS.
- No application source changed, build or model tests warranted for this audit. No native UI/value comparison, sustained workload or burst-capture experiment run.

## Recovery / next action

- No owned process. Audit complete; next engineering task is timestamped validity/device coverage repair, followed by generation-time comparison. Preserve existing shared edits. Request a scoped Guardian checkpoint for this task record at a suitable logical milestone; shared docs contain other agents' work.
