"""Independent contingency-table metric checks on all short binary samples."""
import itertools
import json
from fractions import Fraction as F
import pytest
from re_rl.tasks.ml.confusion.task import ConfusionMetricsTask


def test_all_binary_samples_and_metrics():
    for n in range(1,5):
        for values in itertools.product((0,1),repeat=2*n):
            true,pred=list(values[:n]),list(values[n:])
            actual={i for i,v in enumerate(true) if v};positive={i for i,v in enumerate(pred) if v}
            tp=len(actual & positive);fp=len(positive-actual);fn=len(actual-positive)
            for kind,num,den in [('tp',tp,1),('precision',tp,tp+fp),('recall',tp,tp+fn),('f1',2*tp,2*tp+fp+fn)]:
                if not den:
                    with pytest.raises(ValueError):ConfusionMetricsTask(task_type=kind,y_true=true,y_pred=pred)
                    continue
                task=ConfusionMetricsTask(task_type=kind,y_true=true,y_pred=pred);task.solve()
                assert task.answer_frac==F(num,den)
                saved=json.dumps(task.get_result(),sort_keys=True)
                task.c=task.answer_frac='poison';task.solve()
                assert json.dumps(task.get_result(),sort_keys=True)==saved
                assert task.verify(task.final_answer)==1
                assert task.verify('999 '+task.final_answer)==0
                assert task.algorithm_trace


@pytest.mark.parametrize('kwargs', [dict(y_true=[1]),dict(y_true=[],y_pred=[]),dict(y_true=[0],y_pred=[0,1]),dict(y_true=[2],y_pred=[1]),dict(y_true=[True],y_pred=[1]),dict(task_type='unknown')])
def test_invalid_input(kwargs):
    with pytest.raises(ValueError):ConfusionMetricsTask(**kwargs)
