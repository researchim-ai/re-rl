"""A formatting loop must not hide reads of a constructor's cached answer."""
from scripts.audit_task_traces import static_indicators


class CachedRenderingLoop:
    def solve(self):
        self.solution_steps=[str(v) for v in self.trace]
        self.final_answer=str(self.answer)


class ActualCalculation:
    def solve(self):
        self.answer=sum(self.inputs)
        self.final_answer=str(self.answer)


def test_cached_result_is_flagged_even_inside_a_rendering_loop():
    cached=static_indicators(CachedRenderingLoop)
    assert cached['has_iteration']
    assert cached['static_cached_result_reads']==['answer']
    assert cached['candidate']
    assert static_indicators(ActualCalculation)['static_cached_result_reads']==[]
