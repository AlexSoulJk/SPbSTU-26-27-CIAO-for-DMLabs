"""Headless-выполнение CIAO-модели пересечения."""
from ciao import Runtime
from .contracts import Mode,StartInput
from .automatos import IntersectionController,IntersectionView
from .program import build_sample
def run(a,b,mode=Mode.RUN_TO_COMPLETION):
 sample=build_sample();runtime=Runtime(sample.program);request=StartInput(tuple(a),tuple(b),mode)
 runtime.send(sample.view,IntersectionView.init_clicked,request);runtime.run()
 while runtime.snapshot(sample.controller).state is IntersectionController.running_step:
  runtime.send(sample.view,IntersectionView.next_clicked);runtime.run()
 return runtime.snapshot(sample.controller).context.result,runtime.trace

def main():
 for a,b in [((1,2,3),(2,4)),((1,3),(2,4)),((),(2,))]:
  result,_=run(a,b);print(f"A={a}, B={b} => intersection={tuple(result)}")
if __name__=="__main__":main()

