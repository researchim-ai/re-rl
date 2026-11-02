"""Exercise explicit inputs and serialized, constructor-free execution for the whole queue."""
import inspect
import json
import random
import pytest
from scripts.audit_remaining_execution import coverage, run_case
from re_rl.tasks.generators import ALL_TASK_GENERATORS
from re_rl.tasks.registry import registry
from re_rl.tasks.model_input_codec import encode, decode
from re_rl.tasks.solver_execution import replay_solver


@pytest.mark.parametrize('name',coverage())
@pytest.mark.parametrize('level',[1,5,10])
def test_replay_and_poisoned_outputs(name,level):
    kinds=getattr(registry[name],'TASK_TYPES',[None])
    for kind in kinds:
        result=run_case((name,kind,level,'en',31))
        assert result['status']=='ok',result


@pytest.mark.parametrize('name',['matrix_multiplication','partial_derivatives','system_linear','arithmetic','state_tracking','countdown_24'])
def test_public_json_replay(name):
    random.seed(31)
    task=ALL_TASK_GENERATORS[name](language='en',difficulty=5)
    task.solve()
    data=json.loads(json.dumps(task.computation_inputs,allow_nan=False))
    rng=random.getstate();result=replay_solver(name,data,language='en')
    assert random.getstate()==rng
    assert result['final_answer']==task.final_answer
    assert result['algorithm_trace']==task.algorithm_trace


@pytest.mark.parametrize('payload',[
 {'kind':'symbolic_expression','function':'__import__','arguments':[]},
 {'kind':'symbolic_expression','function':'Pow','arguments':[{'kind':'symbolic_integer','value':'2'},{'kind':'symbolic_integer','value':'99999999999'}]},
 {'kind':'arithmetic_node','name':'BaseTask','fields':{}},
 {'kind':'numeric_array','dtype':'object','shape':[10001],'items':[]},
 {'kind':'symbol','name':'x','assumptions':{'positive':'yes'}},
])
def test_input_codec_is_not_an_object_loader(payload):
    with pytest.raises((ValueError,TypeError,KeyError)):decode(payload)


def test_execution_manifests_cover_the_complete_registry():
    from re_rl.tasks.reviewed_coverage import REVIEWED_TASKS
    from re_rl.tasks.recomputed_execution import coverage as recomputed_coverage
    from re_rl.tasks.generators import ALL_TASK_GENERATORS
    from re_rl.tasks.visual.generators import ALL_VISUAL_TASK_GENERATORS
    supported = set(REVIEWED_TASKS) | set(recomputed_coverage()) | set(coverage())
    from re_rl.tasks.ml.detailed_solvers import TRACED_ML_TASKS
    from re_rl.tasks.rl.detailed_solvers import TRACED_RL_TASKS
    from re_rl.tasks.math.algorithm_traces.solvers import TRACED_DP_TASKS
    from re_rl.tasks.physics.detailed_solvers import TRACED_PHYSICS_TASKS
    from re_rl.tasks.math.algorithm_traces.automata import TRACED_AUTOMATA_TASKS
    from re_rl.tasks.math.logic.graph_algorithms_shared.coverage import TRACED_GRAPH_TASKS, TRACED_VISUAL_GRAPH_TASKS
    supported.update(TRACED_ML_TASKS + TRACED_RL_TASKS + TRACED_DP_TASKS + TRACED_PHYSICS_TASKS + TRACED_AUTOMATA_TASKS + TRACED_GRAPH_TASKS + TRACED_VISUAL_GRAPH_TASKS)
    supported.update(('atwood_machine', 'confusion_metrics'))
    assert supported == set(ALL_TASK_GENERATORS) | set(ALL_VISUAL_TASK_GENERATORS)
