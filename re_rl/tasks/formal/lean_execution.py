"""Run Lean locally and collect real goal states; no remote prover or downloads."""
from functools import lru_cache
import json
import os
from pathlib import Path
import shutil
import re
import subprocess
import tempfile


@lru_cache(maxsize=256)
def check_proof(statement, proof):
    executable = shutil.which('lean')
    if executable is None:
        return dict(status='unavailable', reason='lean_executable_missing', events=[])
    # An elan shim must not select/download a new toolchain during generation.
    home = Path(os.environ.get('ELAN_HOME', str(Path.home() / '.elan')))
    installed = sorted((p for p in home.glob('toolchains/*/bin/lean') if (p.parent.parent / 'lib/lean/Std.olean').exists()), key=lambda p: tuple(int(v) for v in re.findall(r'[0-9]+', p.parent.parent.name)))
    if installed:
        executable = str(installed[-1])
    elif Path(executable).resolve().name == 'elan':
        return dict(status='unavailable', reason='installed_toolchain_missing', events=[])
    instrumented = []
    for line in proof.splitlines():
        content = line.lstrip()
        indent = line[:len(line)-len(content)]
        if not content:
            continue
        if content.startswith('|') and '=>' in content:
            left, right = content.split('=>', 1)
            instrumented.append(indent + left + '=> trace_state; ' + right.strip())
        elif content.startswith('·'):
            instrumented.append(indent + '· trace_state; ' + content[1:].strip())
        else:
            instrumented.extend([indent + 'trace_state', line])
    code = 'import Std\nnamespace ReRlGeneratedProof\n' + statement + '\n' + '\n'.join('  '+line for line in instrumented) + '\nend ReRlGeneratedProof\n'
    with tempfile.TemporaryDirectory(prefix='re-rl-lean-') as directory:
        source = Path(directory) / 'Example.lean'
        source.write_text(code)
        try:
            process = subprocess.run([executable, '--json', str(source)], capture_output=True,
                                     text=True, timeout=20, cwd=directory)
        except (OSError, subprocess.TimeoutExpired) as error:
            return dict(status='unavailable', reason=type(error).__name__, events=[])
    messages = []
    for line in process.stdout.splitlines():
        try:
            messages.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    events = [dict(operation='lean_goal', line=message.get('pos',{}).get('line'),
                   goals=message['data']) for message in messages if message.get('kind') == 'trace']
    errors = [message.get('data','') for message in messages if message.get('severity') == 'error']
    # Do not treat sorry/admit as a checked proof.
    warnings = [message.get('data','') for message in messages if message.get('severity') == 'warning']
    valid = process.returncode == 0 and not errors and not any('sorry' in value for value in warnings)
    return dict(status='verified' if valid else 'rejected', events=events, errors=errors,
                compiler=executable, warnings=warnings)
