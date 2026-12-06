import ast
import math
import operator
import re
import tkinter as tk
from tkinter import messagebox, ttk


class CalculatorError(Exception):
    """вызывается при некорретном выражении или неопределенном."""


class SafeEvaluator:
    """вычисление доступных арифметических функций и AST узлов"""

    BIN_OPS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.Mod: operator.mod,
    }
    UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}

    def __init__(self, degrees=False):
        self.degrees = degrees
        self.functions = {
            "sin": self._sin, "cos": self._cos, "tan": self._tan,
            "asin": self._asin, "acos": self._acos, "atan": self._atan,
            "sqrt": math.sqrt, "ln": math.log, "log": math.log10,
            "abs": abs, "exp": math.exp, "factorial": self._factorial,
        }
        self.constants = {"pi": math.pi, "e": math.e}

    def _to_rad(self, x):
        return math.radians(x) if self.degrees else x

    def _from_rad(self, x):
        return math.degrees(x) if self.degrees else x

    @staticmethod
    def _factorial(value):
        if not math.isfinite(float(value)) or int(value) != value:
            raise CalculatorError("Факториал принимает только целые числа.") # может добавить гамма функцию
        if value < 0 or value > 170:
            raise CalculatorError("Факториал доступен для целых 0…170.") # иначе переполнение
        return math.factorial(int(value))

    @staticmethod
    def close_parentheses(expression):
        """автозаполнение закрывающих скобок"""
        depth = 0
        for char in expression:
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth < 0:
                    raise CalculatorError("Лишняя закрывающая скобка.")
        return expression + ")" * depth

    def _sin(self, x): return math.sin(self._to_rad(x))
    def _cos(self, x): return math.cos(self._to_rad(x))
    def _tan(self, x): return math.tan(self._to_rad(x))
    def _asin(self, x): return self._from_rad(math.asin(x))
    def _acos(self, x): return self._from_rad(math.acos(x))
    def _atan(self, x): return self._from_rad(math.atan(x))

    def evaluate(self, expression):
        expression = expression.replace("^", "**").strip()
        if not expression:
            raise CalculatorError("Введите выражение.")
        if len(expression) > 500:
            raise CalculatorError("Выражение слишком длинное (максимум 500 символов).")
        try:
            tree = ast.parse(expression, mode="eval")
            result = self._visit(tree.body)
            if isinstance(result, complex):
                raise CalculatorError("Комплексные результаты не поддерживаются.")
            if not math.isfinite(float(result)):
                raise CalculatorError("Результат не является конечным числом.")
            return result
        except CalculatorError:
            raise
        except ZeroDivisionError as exc:
            raise CalculatorError("Деление на ноль.") from exc
        except (ValueError, OverflowError) as exc:
            raise CalculatorError("Недопустимый аргумент или переполнение.") from exc
        except (SyntaxError, TypeError, KeyError, AttributeError, RecursionError) as exc:
            raise CalculatorError("Некорректное выражение.") from exc

    def _visit(self, node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in self.constants:
                return self.constants[node.id]
            raise CalculatorError(f"Неизвестная константа: {node.id}")
        if isinstance(node, ast.BinOp) and type(node.op) in self.BIN_OPS:
            left, right = self._visit(node.left), self._visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 10000:
                raise CalculatorError("Слишком большая степень.")
            return self.BIN_OPS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in self.UNARY_OPS:
            return self.UNARY_OPS[type(node.op)](self._visit(node.operand))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id
            if name not in self.functions or node.keywords or len(node.args) != 1:
                raise CalculatorError("Функция неизвестна или вызвана неверно.")
            arg = self._visit(node.args[0])
            return self.functions[name](arg)
        raise CalculatorError("Разрешены только числа, арифметика и функции калькулятора.")


class ScientificCalculator:
    BG = "#101827"
    PANEL = "#182337"
    FG = "#e8eef8"
    ACCENT = "#6ea8fe"
    BUTTON = "#26354d"
    FUNCTION = "#334b68"
    OPERATOR = "#465a75"
    CLEAR = "#a84d63"

    def __init__(self, root):
        self.root = root
        root.title(" ")
        root.geometry("920x760")
        root.minsize(760, 650)
        root.configure(bg=self.BG)
        self.degrees = tk.BooleanVar(value=True)
        self.expression = tk.StringVar()
        self.just_calculated = False
        self.status = tk.StringVar(value="Готово, DEG")
        self.evaluator = SafeEvaluator(degrees=True)
        self._build_menu()
        self._build_ui()
        root.bind("<Return>", lambda _event: self.calculate())
        root.bind("<KP_Enter>", lambda _event: self.calculate())
        root.bind("<Escape>", lambda _event: self.clear())
        root.bind("<BackSpace>", lambda _event: self.backspace())

    def _build_menu(self):
        menu = tk.Menu(self.root)
        file_menu = tk.Menu(menu, tearoff=False)
        file_menu.add_command(label="Очистить", command=self.clear)
        file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.root.destroy)
        menu.add_cascade(label="Файл", menu=file_menu)
        help_menu = tk.Menu(menu, tearoff=False)
        help_menu.add_command(label="Справка", command=self.show_help)
        menu.add_cascade(label="Справка", menu=help_menu)
        self.root.config(menu=menu)

    def _build_ui(self):
        outer = tk.Frame(self.root, bg=self.BG, padx=18, pady=16)
        outer.pack(fill="both", expand=True)
        display = tk.Entry(outer, textvariable=self.expression, justify="right",
                          font=("Consolas", 22), bg=self.PANEL, fg=self.FG,
                          insertbackground=self.FG, relief="flat", bd=0)
        display.pack(fill="x", ipady=14, pady=(0, 8))
        display.focus_set()

        mode_row = tk.Frame(outer, bg=self.BG)
        mode_row.pack(fill="x", pady=(0, 10))
        tk.Checkbutton(mode_row, text="Градусы (DEG)", variable=self.degrees,
                      command=self.change_mode, bg=self.BG, fg=self.FG,
                      selectcolor=self.PANEL, activebackground=self.BG,
                      activeforeground=self.FG).pack(side="left")
        tk.Button(mode_row, text="⌫", command=self.backspace, bg=self.BUTTON,
                  fg=self.FG, relief="flat", padx=14).pack(side="right", padx=3)
        tk.Button(mode_row, text="Очистить", command=self.clear, bg=self.BUTTON,
                  fg=self.FG, relief="flat", padx=12).pack(side="right", padx=3)

        workspace = tk.Frame(outer, bg=self.BG)
        workspace.pack(fill="both", expand=True)
        workspace.columnconfigure(0, weight=1, uniform="panels")
        workspace.columnconfigure(1, weight=2, uniform="panels")
        workspace.rowconfigure(1, weight=1)
        tk.Label(workspace, text="ФУНКЦИИ", bg=self.BG, fg="#9fb0c8",
                 font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w", padx=4)
        tk.Label(workspace, text="ЦИФРЫ И ОПЕРАЦИИ", bg=self.BG, fg="#9fb0c8",
                 font=("Segoe UI", 9, "bold")).grid(row=0, column=1, sticky="w", padx=4)
        funcs = tk.Frame(workspace, bg=self.BG)
        funcs.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        keys = tk.Frame(workspace, bg=self.BG)
        keys.grid(row=1, column=1, sticky="nsew")
        for r in range(7):
            funcs.rowconfigure(r, weight=1, uniform="function_rows")
        for c in range(2):
            funcs.columnconfigure(c, weight=1, uniform="function_columns")
        # Every keypad column must expand equally to fill the entire right panel.
        for c in range(4):
            keys.columnconfigure(c, weight=1, uniform="keypad_columns")
        for r in range(5):
            keys.rowconfigure(r, weight=1, uniform="keypad_rows")

        function_buttons = [
            ("sin", "sin("), ("cos", "cos("), ("tan", "tan("), ("√", "sqrt("),
            ("asin", "asin("), ("acos", "acos("), ("atan", "atan("), ("ln", "ln("),
            ("log", "log("), ("exp", "exp("), ("abs", "abs("), ("n!", "factorial("),
            ("π", "pi"), ("e", "e"),
        ]
        for i, (label, value) in enumerate(function_buttons):
            self._make_button(funcs, label, value, "function", i // 2, i % 2)

        key_rows = [
            [("7", "digit"), ("8", "digit"), ("9", "digit"), ("÷", "operator", "/")],
            [("4", "digit"), ("5", "digit"), ("6", "digit"), ("×", "operator", "*")],
            [("1", "digit"), ("2", "digit"), ("3", "digit"), ("−", "operator", "-")],
            [("0", "digit"), (".", "digit"), ("(", "function"), ("+", "operator")],
            [(")", "function"), ("^", "operator"), ("mod", "operator", "%"), ("=", "accent")],
        ]
        for r, row in enumerate(key_rows):
            keys.rowconfigure(r, weight=1)
            for c, item in enumerate(row):
                label, kind = item[0], item[1]
                value = item[2] if len(item) == 3 else label
                if label:
                    self._make_button(keys, label, value, kind, r, c)

        tk.Label(outer, textvariable=self.status, bg=self.BG, fg="#9fb0c8",
                 anchor="w").pack(fill="x", pady=(10, 0))

    def _make_button(self, parent, label, value, kind, row, col):
        colors = {
            "digit": ("#26354d", self.FG),
            "function": ("#334b68", self.FG),
            "operator": ("#465a75", self.FG),
            "accent": (self.ACCENT, "#101827"),
        }
        bg, fg = colors[kind]
        button = tk.Button(
            parent, text=label, command=lambda v=value: self.press(v),
            font=("Segoe UI", 12, "bold" if kind in ("operator", "accent") else "normal"),
            bg=bg, fg=fg, activebackground=bg, activeforeground=fg,
            relief="flat", bd=0, padx=4, pady=9, cursor="hand2",
        )
        button.grid(row=row, column=col, sticky="nsew", padx=4, pady=4)

    def press(self, value):
        try:
            if value == "=":
                self.calculate()
                return
            if value == "C":
                self.clear()
                return
            if value == "⌫":
                self.backspace()
                return

            current = self.expression.get()
            if value.isdigit() or value == ".":
                if self.just_calculated:
                    current = ""
                    self.just_calculated = False
                if value == ".": # максимум один разделитель числа (точка)
                    match = re.search(r"(\d*\.?\d*)$", current)
                    token = match.group(1) if match else ""
                    if "." in token:
                        return
                    if not token:
                        if current.endswith(")") or current.endswith("pi") or current.endswith("e"):
                            current += "*"
                        value = "0."
                elif current.endswith(")") or current.endswith("pi") or current.endswith("e"):
                    current += "*"
                self.expression.set(current + value)
                return

            if self.just_calculated:
                if value.endswith("(") or value in ("pi", "e"): # новая функция сбрасывает выражение
                    current = ""
                self.just_calculated = False

            if value in ("+", "-", "*", "/", "%", "^"):
                if not current and value != "-":
                    return
                if current and current[-1] in "+-*/%^":
                    current = current[:-1]
            elif value in ("sin(", "cos(", "tan(", "asin(", "acos(",
                          "atan(", "sqrt(", "ln(", "log(", "exp(",
                          "abs(", "factorial("):
                if current and (current[-1].isdigit() or current.endswith(")")
                                or current.endswith("pi") or current.endswith("e")):
                    current += "*"
            self.expression.set(current + value)
        except Exception as exc:
            self._show_error(f"Не удалось добавить символ: {exc}") # не помню откуда у меня эта ошибка появилась

    def calculate(self):
        try:
            self.evaluator.degrees = self.degrees.get()
            original = self.expression.get()
            completed = self.evaluator.close_parentheses(original)
            result = self.evaluator.evaluate(completed)
            self.expression.set(str(result))
            self.just_calculated = True
            mode = "DEG" if self.degrees.get() else "RAD"
            note = f"{completed}" if completed != original else f"{original} = {result}"
            self.status.set(f"{note}, {mode}")
        except CalculatorError as exc:
            self._show_error(str(exc))
        except Exception as exc:
            self._show_error(f"Непредвиденная ошибка: {exc}")

    def change_mode(self):
        self.evaluator.degrees = self.degrees.get()
        mode = "DEG" if self.degrees.get() else "RAD"
        self.status.set(f"Режим: {mode}")

    def clear(self):
        self.expression.set("")
        self.just_calculated = False
        self.status.set("Готово")

    def backspace(self):
        self.expression.set(self.expression.get()[:-1])
        self.just_calculated = False

    def _show_error(self, message):
        self.status.set("Ошибка: " + message)
        messagebox.showerror("Ошибка вычисления", message, parent=self.root)

    def show_help(self):
        messagebox.showinfo(
            "Справка",
            "Поддерживаются + − * / %, степени ^, скобки, pi, e,\n"
            "sin/cos/tan, asin/acos/atan, sqrt, ln, log, exp,\n"
            "abs и factorial. Тригонометрия использует DEG(градусы) или RAD(радианы).\n"
            "Незакрытые скобки автоматически закрываются при нажатии =.\n"
            "Enter - вычислить, Esc - очистить, Backspace - удалить.",
            parent=self.root,
        )


def main():
    try:
        root = tk.Tk()
        ScientificCalculator(root)
        root.mainloop()
    except tk.TclError as exc:
        messagebox.showerror("Ошибка интерфейса", str(exc))
    except Exception as exc:
        messagebox.showerror("Ошибка запуска", str(exc))


if __name__ == "__main__":
    main()
