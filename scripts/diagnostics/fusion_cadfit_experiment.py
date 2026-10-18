"""Run CADFit on an existing mesh with process-tree timeout and preserved diagnostics."""
import argparse
import json
from pathlib import Path
import sys
import time
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from genie3d_api.isolated_worker import run_isolated
from genie3d_api.fusion_resources import ResourceMonitor
import psutil


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--mesh', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--timeout', type=int, default=600)
    parser.add_argument('--resume-from', help='Prior experiment with matching input, revision and completed analysis')
    parser.add_argument('--reserve-mib', type=int, default=2048)
    parser.add_argument('--source', default='output/experiments/cadfit-source')
    parser.add_argument('--python', default='output/experiments/cadfit-runtime/Scripts/python.exe')
    args = parser.parse_args()
    output = Path(args.output).resolve()
    if output.exists():
        raise SystemExit('Choose a new experiment output; existing results are preserved.')
    log_path = output.with_suffix('.log')
    log_path.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    if args.reserve_mib < 1024:
        raise SystemExit('Retain at least 1024 MiB system RAM for this experiment.')
    def memory_guard():
        if psutil.virtual_memory().available < args.reserve_mib*1024**2:
            raise RuntimeError('CADFit stopped: system RAM reserve reached; originals and intermediate files retained.')
    memory_guard()
    monitor = ResourceMonitor().start()
    with log_path.open('w', encoding='utf-8') as stream:
        def log(message):
            stream.write(message+'\n')
            stream.flush()
            if any(token in message for token in ('Step ', 'CADFit mesh', 'Error', 'ERROR', 'Failed', 'FINAL', 'IoU:', 'Traceback')):
                print(message, flush=True)
        try:
            result = run_isolated('genie3d_api.fusion_cadfit:fit_mesh',
                args=[str(Path(args.mesh).resolve()), str(Path(args.source).resolve()), str(output)],
                kwargs={'resume_from':str(Path(args.resume_from).resolve()) if args.resume_from else None},
                python_executable=str(Path(args.python).resolve()), timeout_s=args.timeout, log=log,
                check_cancel=memory_guard)
            print(json.dumps(result, indent=2))
        except BaseException as error:
            output.mkdir(parents=True, exist_ok=True)
            report_path = output/'experiment.json'
            report = json.loads(report_path.read_text()) if report_path.exists() else {}
            report.update(status='failed_or_timed_out', error=str(error),
                          elapsed_seconds=round(time.perf_counter()-started, 3),
                          cleanup='isolated worker terminated its tracked process tree', automatically_accepted=False)
            report_path.write_text(json.dumps(report, indent=2), encoding='utf-8')
            raise
        finally:
            resources = monitor.finish()
            output.mkdir(parents=True, exist_ok=True)
            report_path = output/'experiment.json'
            report = json.loads(report_path.read_text()) if report_path.exists() else {}
            report.update(parent_resources=resources, system_reserve_mib=args.reserve_mib)
            report_path.write_text(json.dumps(report, indent=2), encoding='utf-8')
