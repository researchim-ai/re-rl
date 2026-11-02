"""Build a wheel offline in a temporary tree and exercise all repaired families.

No dependencies are installed, and neither the working tree's package nor its
build/egg-info directories are used by the smoke test. Requires wheel/setuptools
already available in the current environment.
"""
import argparse,json,os,sys,tempfile,shutil,subprocess,zipfile
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path)
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='re-rl-wheel-') as work:
 p=Path(work);src=p/'source';src.mkdir()
 shutil.copytree(root/'re_rl',src/'re_rl',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 for name in ('setup.py','pyproject.toml','requirements.txt','LICENSE'):shutil.copyfile(root/name,src/name)
 build=subprocess.run([sys.executable,'setup.py','bdist_wheel','--dist-dir',str(p/'dist'),'--bdist-dir',str(p/'build')],cwd=src,capture_output=True,text=True)
 if build.returncode:raise RuntimeError(build.stderr[-3000:])
 wheel=next((p/'dist').glob('*.whl'));target=p/'installed';target.mkdir()
 with zipfile.ZipFile(wheel) as archive:
  resources=[name for name in archive.namelist() if name.endswith('.json')]
  assert 're_rl/tasks/recomputed_coverage.json' in resources
  archive.extractall(target)
 program=r'''
import sys,json,random,inspect
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import re_rl
assert Path(re_rl.__file__).resolve().is_relative_to(Path(sys.argv[1]).resolve())
from re_rl.tasks.generators import ALL_TASK_GENERATORS
from re_rl.tasks.visual.generators import ALL_VISUAL_TASK_GENERATORS
from re_rl.tasks.recomputed_execution import coverage
from re_rl.tasks.recomputed_replay import replay_calculation
from re_rl.tasks.registry import registry
n=0;images=0
for name in sorted(set(ALL_TASK_GENERATORS) | set(ALL_VISUAL_TASK_GENERATORS)):
 assert Path(inspect.getfile(registry[name])).resolve().is_relative_to(Path(sys.argv[1]).resolve())
 random.seed(31);generator={**ALL_TASK_GENERATORS,**ALL_VISUAL_TASK_GENERATORS}[name]
 parameters=inspect.signature(generator).parameters
 kwargs=dict(language='ru',difficulty=5)
 t=generator(**kwargs)
 r=t.get_result();json.dumps(r,allow_nan=False);assert t.verify('<answer>'+str(r['final_answer'])+'</answer>')==1
 if name in coverage():
  assert replay_calculation(name,r['computation_inputs'],'ru')['algorithm_trace']==r['algorithm_trace']
 if name in ALL_VISUAL_TASK_GENERATORS:
  picture=t.render_image();assert picture.width>0 and picture.height>0;images+=1
 n+=1
print(json.dumps(dict(installed_families=n,visual_images=images)))
'''
 env=dict(os.environ,MPLCONFIGDIR='/tmp/re-rl-mpl')
 result=subprocess.run([sys.executable,'-c',program,str(target)],cwd=p,env=env,capture_output=True,text=True)
 if result.returncode:raise RuntimeError(result.stderr[-4000:])
 report=dict(json_resources=len(resources),**json.loads(result.stdout),wheel_isolated=True,network_used=False)
 print(json.dumps(report))
 if args.output:
  args.output.parent.mkdir(parents=True,exist_ok=True)
  args.output.write_text(json.dumps(report,indent=2)+'\n')
