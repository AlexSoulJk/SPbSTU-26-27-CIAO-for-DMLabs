from labs.yatsishin.stable_matching import contracts
from labs.yatsishin.stable_matching.automatos.view import View
from labs.yatsishin.stable_matching.program import build_program
from labs.yatsishin.stable_matching.ui.presentation import present
from labs.yatsishin.desktop import launch


if __name__ == "__main__":
    launch(contracts, View, build_program, present)
