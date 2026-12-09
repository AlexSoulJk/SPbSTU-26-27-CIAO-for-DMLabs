from labs.yatsishin.independent_set import contracts
from labs.yatsishin.independent_set.automatos.view import View
from labs.yatsishin.independent_set.program import build_program
from labs.yatsishin.independent_set.ui.presentation import present
from labs.yatsishin.desktop import launch


if __name__ == "__main__":
    launch(contracts, View, build_program, present)
