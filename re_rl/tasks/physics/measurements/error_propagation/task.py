"""Parameterized first-order standard uncertainties with explicit covariance."""
import random
from re_rl.tasks.base_task import BaseMathTask
from re_rl.tasks.i18n import TaskTexts
from .solver import calculate,inputs,verify_task
texts=TaskTexts(__file__)


class ErrorPropagationTask(BaseMathTask):
    TASK_TYPE="error_propagation"
    TASK_TYPES=["sum_difference","product","power","formula"]
    DIFFICULTY_PRESETS={1:{"scale":10,"power":2},5:{"scale":100,"power":4},10:{"scale":1000,"power":8}}

    def __init__(self,language="ru",detail_level=3,task_type=None,difficulty=None,output_format="text",
                 reasoning_mode=False,A=None,dA=None,B=None,dB=None,x=None,dx=None,n=None,rho=0,sign="+",**kwargs):
        selected=random.choice(self.TASK_TYPES) if task_type is None else task_type
        self.task_type=selected.lower() if isinstance(selected,str) else selected
        if self.task_type not in self.TASK_TYPES:raise ValueError("invalid_task_type")
        self.difficulty=difficulty;p=self._interpolate_difficulty(5 if difficulty is None else difficulty)
        if self.task_type in ("sum_difference","product"):
            self.A=A if A is not None else round(random.uniform(1,p["scale"]),2)
            self.B=B if B is not None else round(random.uniform(1,p["scale"]),2)
            self.dA=dA if dA is not None else round(random.uniform(.001,.01),4)
            self.dB=dB if dB is not None else round(random.uniform(.001,.01),4)
            self.rho=rho
            if self.task_type=="sum_difference":self.sign=sign
        else:
            self.x=x if x is not None else round(random.uniform(1,p["scale"]),2)
            self.dx=dx if dx is not None else round(random.uniform(.001,.01),4)
            if self.task_type=="power":self.n=n if n is not None else random.randint(1,p["power"])
        data=inputs(self);calculate(self.task_type,data,[])
        description=texts.t("problem_"+self.task_type,language,**data)
        super().__init__(description,language,detail_level,output_format,reasoning_mode)

    def solve(self):
        from re_rl.tasks.reviewed_solvers import solve_reviewed
        solve_reviewed(self)

    def _solve_before_trace(self):self.solve()
    def verify(self,prediction):return verify_task(self,prediction)
    def get_task_type(self):return self.TASK_TYPE

    @classmethod
    def generate_random_task(cls, reasoning_mode: bool = False, **kwargs):
        task=cls(reasoning_mode=reasoning_mode, **kwargs)
        task.solve();return task
