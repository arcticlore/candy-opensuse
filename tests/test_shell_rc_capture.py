"""Замок: запрет на ловушку `if ! cmd; then rc=$?`.

В bash внутри ветки `then` у конструкции `if ! cmd` переменная $?
содержит статус выражения `! cmd`, а не самой команды. Для упавшей
команды это всегда 0, и диагностика врёт: реальный случай —
"FAIL: не удалось поставить rpm-build/rpm (zypper rc=0)".

Правильно: выполнить команду, сразу присвоить rc=$?, потом ветвиться.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = os.path.join(ROOT, ".github", "workflows")

# `if ! <что-то>; then` … и в пределах пары строк `rc=$?`
TRAP = re.compile(r"if\s+!\s+[^\n]+;\s*then\s*\n\s*[A-Za-z_][A-Za-z0-9_]*=\$\?")


class TestShellRcCapture(unittest.TestCase):
    def test_no_negated_if_then_status_capture(self):
        bad = []
        for fn in sorted(os.listdir(WF)):
            if not fn.endswith((".yml", ".yaml")):
                continue
            path = os.path.join(WF, fn)
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            for m in TRAP.finditer(text):
                line = text[: m.start()].count("\n") + 1
                bad.append(f"{fn}:{line}")
        self.assertEqual(
            bad, [],
            "в ветке `then` у `if ! cmd` значение $? равно 0 — "
            "статус команды потерян. Присвойте rc сразу после команды. "
            f"Найдено: {bad}",
        )


if __name__ == "__main__":
    unittest.main()
