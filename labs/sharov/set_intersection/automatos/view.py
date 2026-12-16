"""View-автомат: принимает команды окна, отображает снимки Controller."""
from dataclasses import dataclass
from ciao import AutomatonContext,Emits,State,ViewAutomaton,action,guard,provided_command,required_command,transition
from ..contracts import ControlsPresentation,DataPresentation,Mode,Phase,StartInput,StatusPresentation,Snapshot
@dataclass
class ViewContext(AutomatonContext):
 a:tuple[int,...]=();b:tuple[int,...]=();mode:Mode=Mode.STEP_BY_STEP;i:int=0;j:int=0;last_i:int|None=None;last_j:int|None=None;result:tuple[int,...]=();comparisons:int=0;matched:bool=False;phase:Phase=Phase.IDLE
class IntersectionView(ViewAutomaton[ViewContext]):
 idle=State(initial=True);step_ready=State();step_pending=State();continuous=State();completed=State();reset_pending=State();final=State(final=True)
 @provided_command(external=True)
 def init_clicked(self,request:StartInput)->None:...
 @provided_command(external=True)
 def next_clicked(self)->None:...
 @provided_command(external=True)
 def reset_clicked(self)->None:...
 @provided_command(external=True)
 def finish_clicked(self)->None:...
 @provided_command
 def draw(self,snapshot:Snapshot)->None:...
 @required_command
 def start(self,request:StartInput)->None:...
 @required_command
 def tick(self)->None:...
 @required_command
 def reset(self)->None:...
 @required_command
 def finish(self)->None:...
 @required_command
 def draw_completed(self)->None:...
 @required_command(external=True)
 def render_data(self,presentation:DataPresentation)->None:...
 @required_command(external=True)
 def render_controls(self,presentation:ControlsPresentation)->None:...
 @required_command(external=True)
 def render_status(self,presentation:StatusPresentation)->None:...
 @guard
 def step_request(self,ctx:ViewContext,request:StartInput)->bool:return request.mode is Mode.STEP_BY_STEP
 @guard
 def completed_snapshot(self,ctx:ViewContext,snapshot:Snapshot)->bool:return snapshot.phase is Phase.COMPLETED
 @guard
 def running_snapshot(self,ctx:ViewContext,snapshot:Snapshot)->bool:return snapshot.phase is Phase.RUNNING
 @action
 def remember(self,ctx:ViewContext,request:StartInput)->None:ctx.a=request.a;ctx.b=request.b;ctx.mode=request.mode;ctx.i=ctx.j=ctx.comparisons=0;ctx.last_i=ctx.last_j=None;ctx.result=();ctx.phase=Phase.RUNNING
 @action
 def apply_snapshot(self,ctx:ViewContext,snapshot:Snapshot)->None:
  ctx.a=snapshot.a;ctx.b=snapshot.b;ctx.i=snapshot.i;ctx.j=snapshot.j;ctx.last_i=snapshot.last_i;ctx.last_j=snapshot.last_j;ctx.result=snapshot.result;ctx.comparisons=snapshot.comparisons;ctx.matched=snapshot.matched;ctx.phase=snapshot.phase
 @staticmethod
 def _data(ctx):return DataPresentation(ctx.a,ctx.b,ctx.i,ctx.j,ctx.last_i,ctx.last_j,ctx.result,ctx.comparisons,ctx.matched,ctx.phase)
 @action(emits=(start,render_data,render_controls,render_status))
 def publish_start(self,ctx:ViewContext,request:StartInput,emits:Emits)->None:
  emits[self.start](request);emits[self.render_data](self._data(ctx));emits[self.render_controls](ControlsPresentation(False,False,True,True,False,False) if request.mode is Mode.STEP_BY_STEP else ControlsPresentation(False,False,False,False,False,False));emits[self.render_status](StatusPresentation("Алгоритм запущен"))
 @action(emits=(tick,render_controls,render_status))
 def publish_next(self,ctx:ViewContext,emits:Emits)->None:emits[self.tick]();emits[self.render_controls](ControlsPresentation(False,False,True,False,False,False));emits[self.render_status](StatusPresentation("Выполняется сравнение"))
 @action(emits=(render_data,render_controls,render_status,draw_completed))
 def publish_snapshot(self,ctx:ViewContext,emits:Emits)->None:
  emits[self.render_data](self._data(ctx))
  if ctx.phase is Phase.RUNNING and ctx.mode is Mode.STEP_BY_STEP:
   controls=ControlsPresentation(False,False,True,True,False,False);status="Можно выполнить следующий шаг"
  elif ctx.phase is Phase.RUNNING:
   controls=ControlsPresentation(False,False,False,False,False,False);status="Вычисление продолжается"
  elif ctx.phase is Phase.COMPLETED:
   controls=ControlsPresentation(False,False,False,False,True,True);status="Готово"
  else:
   controls=ControlsPresentation(True,True,False,False,False,False);status="Введите множества и нажмите «Начать»"
  emits[self.render_controls](controls);emits[self.render_status](StatusPresentation(status));emits[self.draw_completed]()
 @action(emits=(reset,render_controls,render_status))
 def publish_reset(self,ctx:ViewContext,emits:Emits)->None:emits[self.reset]();emits[self.render_controls](ControlsPresentation(False,False,False,False,False,False));emits[self.render_status](StatusPresentation("Сброс"))
 @action(emits=(finish,render_controls,render_status))
 def publish_finish(self,ctx:ViewContext,emits:Emits)->None:emits[self.finish]();emits[self.render_controls](ControlsPresentation(False,False,False,False,False,False));emits[self.render_status](StatusPresentation("Работа завершена"))
 on_step_start=transition(source=idle,event=init_clicked,guard=step_request,actions=(remember,publish_start),target=step_ready)
 on_auto_start=transition(source=idle,event=init_clicked,otherwise=True,actions=(remember,publish_start),target=continuous)
 on_next=transition(source=step_ready,event=next_clicked,actions=(publish_next,),target=step_pending)
 on_step_draw=transition(source=step_pending,event=draw,guard=completed_snapshot,actions=(apply_snapshot,publish_snapshot),target=completed)
 on_step_continue=transition(source=step_pending,event=draw,otherwise=True,actions=(apply_snapshot,publish_snapshot),target=step_ready)
 on_auto_running_draw=transition(source=continuous,event=draw,guard=running_snapshot,actions=(apply_snapshot,publish_snapshot),target=continuous)
 on_auto_completed_draw=transition(source=continuous,event=draw,otherwise=True,actions=(apply_snapshot,publish_snapshot),target=completed)
 on_reset=transition(source=completed,event=reset_clicked,actions=(publish_reset,),target=reset_pending)
 on_reset_draw=transition(source=reset_pending,event=draw,actions=(apply_snapshot,publish_snapshot),target=idle)
 on_finish=transition(source=completed,event=finish_clicked,actions=(publish_finish,),target=final)






