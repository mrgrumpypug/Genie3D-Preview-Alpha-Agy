"""Process-wide reservations shared by interactive generation and batch workers.

Only the API owns this arbiter. Disposable workers have their own interpreter
and CUDA context; their admission/reservation stays in the owning API until exit.
"""
from __future__ import annotations

import threading
import csv
import os
import subprocess
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class Reservation:
    owner: str
    device: str | None = None
    ram_mb: float = 0
    vram_mb: float = 0
    exclusive: bool = False


class HardwareArbiter:
    def __init__(self):
        self._lock = threading.RLock()
        self._owners: dict[str, Reservation] = {}

    def locked(self) -> bool:
        with self._lock:
            return bool(self._owners)

    def acquire_exclusive(self, owner: str) -> bool:
        with self._lock:
            if self._owners:
                return False
            self._owners[owner] = Reservation(owner, exclusive=True)
            return True

    def acquire_batch(self, owner: str, device: str, ram_mb: float, vram_mb: float,
                      snapshot: dict, *, max_workers: int) -> tuple[bool, str]:
        with self._lock:
            if any(r.exclusive for r in self._owners.values()):
                return False, 'Waiting for interactive generation to finish.'
            if owner in self._owners or len(self._owners) >= max_workers:
                return False, 'Worker limit reached.'
            gpu = next((d for d in snapshot.get('devices', []) if d['id'] == device), None)
            if gpu is None:
                return False, 'A CUDA GPU is required for batch generation.'
            # Reserve the full outstanding envelopes as well as checking live
            # free memory. This is intentionally conservative during model load:
            # two admissions must never spend the same still-free memory twice.
            reserved_ram = sum(r.ram_mb for r in self._owners.values())
            reserved_vram = sum(r.vram_mb for r in self._owners.values() if r.device == device)
            if snapshot['ram_free_mb'] - reserved_ram < ram_mb + 2048:
                return False, 'Waiting for free system RAM (2 GiB safety reserve).'
            if gpu['free_mb'] - reserved_vram < vram_mb + 512:
                return False, 'Waiting for free GPU memory (512 MiB safety reserve).'
            self._owners[owner] = Reservation(owner, device, ram_mb, vram_mb)
            return True, ''

    def release(self, owner: str) -> None:
        with self._lock:
            self._owners.pop(owner, None)

    def reservations(self) -> list[Reservation]:
        with self._lock:
            return list(self._owners.values())


arbiter = HardwareArbiter()


def memory_snapshot() -> dict:
    """Read live GPU capacity without importing Torch into an idle API process."""
    import psutil
    devices = []
    try:
        torch = sys.modules.get('torch')
        if torch is not None:
            for index in range(torch.cuda.device_count()):
                free, total = torch.cuda.mem_get_info(index)
                visible = os.environ.get('CUDA_VISIBLE_DEVICES', '').split(',')
                token = visible[index].strip() if index < len(visible) and visible[index].strip() else str(index)
                devices.append({'id': token, 'name': torch.cuda.get_device_name(index),
                                'free_mb': free / 1024**2, 'total_mb': total / 1024**2})
        else:
            output = subprocess.run(['nvidia-smi', '--query-gpu=index,uuid,name,memory.free,memory.total',
                                     '--format=csv,noheader,nounits'], capture_output=True, text=True,
                                    timeout=4, check=True,
                                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).stdout
            visible = [value.strip() for value in os.environ.get('CUDA_VISIBLE_DEVICES', '').split(',') if value.strip()]
            for row in csv.reader(output.splitlines()):
                index, identity, name, free, total = (value.strip() for value in row)
                if visible and not any(value == index or identity.startswith(value) for value in visible):
                    continue
                devices.append({'id': identity, 'name': name, 'free_mb': float(free), 'total_mb': float(total)})
    except Exception:
        pass
    memory = psutil.virtual_memory()
    return {'ram_free_mb': memory.available / 1024**2, 'ram_total_mb': memory.total / 1024**2, 'devices': devices}
