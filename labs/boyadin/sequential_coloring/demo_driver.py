import os


def run_demo(window, root):
    if os.environ.get('DEMO_SCENARIO') != 'sequential_coloring':
        return
    window.delay.set(400)

    def step1():
        window.graph_var.set('0-1,1-2,2-3')
        window.colors_var.set('3')
        root.after(800, step2)

    def step2():
        window.start_button.invoke()
        root.after(1500, step3)

    def step3():
        window.next_button.invoke()
        root.after(600, step4)

    def step4():
        window.next_button.invoke()
        root.after(600, step5)

    def step5():
        window.next_button.invoke()
        root.after(600, step6)

    def step6():
        window.next_button.invoke()
        root.after(600, step7)

    def step7():
        window.next_button.invoke()
        root.after(800, step8)

    def step8():
        window.reset_button.invoke()
        root.after(1500, step9)

    def step9():
        window.graph_var.set('0-1,1-2,2-0')
        window.colors_var.set('2')
        root.after(800, step10)

    def step10():
        window.start_button.invoke()
        root.after(1500, step11)

    def step11():
        window.next_button.invoke()
        root.after(600, step12)

    def step12():
        window.next_button.invoke()
        root.after(600, step13)

    def step13():
        window.next_button.invoke()
        root.after(600, step14)

    def step14():
        window.next_button.invoke()
        root.after(600, step15)

    def step15():
        window.next_button.invoke()
        root.after(800, step16)

    def step16():
        window.reset_button.invoke()
        root.after(1500, lambda: None)

    root.after(1500, step1)