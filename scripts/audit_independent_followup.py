"""Reproduce independent oracles and the two-family multi-seed contract matrix.

This is a bounded follow-up audit, not certification of all remaining families.
"""
import hashlib
import inspect
import json
from pathlib import Path
import random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.atomic_files import write_text
from re_rl.tasks.physics.mechanics.atwood_machine.task import AtwoodMachineTask
from re_rl.tasks.ml.confusion.task import ConfusionMetricsTask


def main():
    subprocess.run([sys.executable, '-m', 'pytest', 'tests/test_atwood_independent_model.py',
                    'tests/test_confusion_independent_model.py', '-q', '--tb=short'],
                   cwd=ROOT, check=True)
    state = random.getstate()
    rows = []
    sources = {}
    try:
        for cls in (AtwoodMachineTask, ConfusionMetricsTask):
            path = Path(inspect.getfile(cls))
            sources[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
            for kind in cls.TASK_TYPES:
                for language in ('ru', 'en'):
                    for level in range(1, 11):
                        for seed in (0, 17, 31):
                            random.seed(seed)
                            task = cls(task_type=kind, language=language, difficulty=level)
                            task.solve()
                            before = json.dumps(task.get_result(), sort_keys=True, allow_nan=False)
                            rng = random.getstate()
                            task.solve()
                            assert random.getstate() == rng
                            assert before == json.dumps(task.get_result(), sort_keys=True, allow_nan=False)
                            assert task.verify(task.final_answer) == 1
                            assert task.verify(task.final_answer + ' 999') == 0
                            rows.append(dict(task=cls.__name__, subtype=kind, language=language,
                                             difficulty=level, seed=seed,
                                             events=len(task.algorithm_trace), status='ok'))
    finally:
        random.setstate(state)
    report = dict(scope='Two independently checked families from the 153-family queue; not a complete remaining-task audit',
                  cases=len(rows), source_sha256=sources, tasks=rows,
                  independent_oracles=['numpy linear solve of translational and rotational Newton equations',
                                       'set-intersection binary confusion metrics for all samples of length 1..4'])
    write_text(ROOT / 'docs/independent_followup_audit.json', json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(f'{len(rows)} contract cases passed')


if __name__ == '__main__':
    main()
