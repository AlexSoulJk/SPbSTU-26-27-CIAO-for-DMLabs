"""Одна сборка Program для трёх обходов и общего View."""

from dataclasses import dataclass

from ciao import AutomatonObject, Connection, Program

from .automatos.inorder import InorderContext, InorderController
from .automatos.postorder import PostorderContext, PostorderController
from .automatos.preorder import PreorderContext, PreorderController
from .automatos.view import TraversalView, ViewContext


@dataclass(frozen=True)
class TraversalProgram:
    program: Program
    inorder: AutomatonObject
    preorder: AutomatonObject
    postorder: AutomatonObject
    view: AutomatonObject


def build_program() -> TraversalProgram:
    inorder = AutomatonObject("inorder", InorderController, InorderContext())
    preorder = AutomatonObject("preorder", PreorderController, PreorderContext())
    postorder = AutomatonObject("postorder", PostorderController, PostorderContext())
    view = AutomatonObject("view", TraversalView, ViewContext())
    program = Program(
        objects=(inorder, preorder, postorder, view),
        connections=(
            Connection((inorder, InorderController.next_tick), (inorder, InorderController.tick)),
            Connection((preorder, PreorderController.next_tick), (preorder, PreorderController.tick)),
            Connection((postorder, PostorderController.next_tick), (postorder, PostorderController.tick)),
            Connection((inorder, InorderController.draw), (view, TraversalView.draw)),
            Connection((preorder, PreorderController.draw), (view, TraversalView.draw)),
            Connection((postorder, PostorderController.draw), (view, TraversalView.draw)),
            Connection((view, TraversalView.start_inorder), (inorder, InorderController.start)),
            Connection((view, TraversalView.start_preorder), (preorder, PreorderController.start)),
            Connection((view, TraversalView.start_postorder), (postorder, PostorderController.start)),
            Connection((view, TraversalView.resume_inorder), (inorder, InorderController.ret_comp)),
            Connection((view, TraversalView.resume_preorder), (preorder, PreorderController.ret_comp)),
            Connection((view, TraversalView.resume_postorder), (postorder, PostorderController.ret_comp)),
        ),
    )
    return TraversalProgram(program, inorder, preorder, postorder, view)
