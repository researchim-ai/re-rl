"""Re-execute failed families in the persisted complete contract matrix."""
from collections import Counter
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.atomic_files import write_text
from scripts.audit_unreviewed_tasks import inspect_family


def main():
    path = ROOT/'docs/all_task_contract_audit.json'
    report = json.loads(path.read_text())
    rechecked = []
    for index, row in enumerate(report['tasks']):
        if any(case['status'] != 'ok' for case in row['cases']):
            updated = inspect_family((row['id'], list(range(1, 11)), 20, True))
            report['tasks'][index] = updated
            rechecked.append(row['id'])
    cases = [case for row in report['tasks'] for case in row['cases']]
    statuses = Counter(case['status'] for case in cases)
    report['summary'] = dict(families=len(report['tasks']), cases=len(cases), statuses=dict(statuses),
                             missing_execution_cases=sum(not case.get('events') or not case.get('has_inputs') for case in cases))
    report['rechecked_after_fixes'] = rechecked
    write_text(path, json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(report['summary']))
    return int(set(statuses) != {'ok'} or report['summary']['missing_execution_cases'] != 0)


if __name__ == '__main__':
    sys.exit(main())
