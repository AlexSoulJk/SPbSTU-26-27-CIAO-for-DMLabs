import os


def run_demo(window, root):
    if os.environ.get('DEMO_SCENARIO') != 'euclidean':
        return
    delay = window.delay
    delay.set(400)

    def step1():
        window.a_var.set('252')
        window.b_var.set('105')
        root.after(800, step2)

    def step2():
        window.init_button.invoke()
        root.after(1200, step3)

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
        root.after(600, step8)

    def step8():
        window.next_button.invoke()
        root.after(800, step9)

    def step9():
        window.reset_button.invoke()
        root.after(1500, step10)

    def step10():
        window.a_var.set('1071')
        window.b_var.set('462')
        root.after(800, step11)

    def step11():
        window.init_button.invoke()
        root.after(1200, step12)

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
        root.after(600, step16)

    def step16():
        window.next_button.invoke()
        root.after(800, step17)

    def step17():
        window.next_button.invoke()
        root.after(1500, lambda: None)

    root.after(1500, step1)