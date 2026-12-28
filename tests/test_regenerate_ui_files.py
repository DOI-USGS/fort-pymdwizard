"""Unittests for gui.ui_files.regenerate_ui_files"""
import os
import subprocess

import pytest

from pymdwizard.gui.ui_files import regenerate_ui_files as regen

UI_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<ui version="4.0">
 <class>Form</class>
 <widget class="QWidget" name="Form">
  <layout class="QVBoxLayout" name="verticalLayout">
   <item>
    <widget class="QLabel" name="label">
     <property name="text">
      <string>{text}</string>
     </property>
    </widget>
   </item>
  </layout>
 </widget>
 <resources/>
 <connections/>
</ui>
"""


def _write_ui(directory, name, text="Hello"):
    path = os.path.join(str(directory), name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(UI_TEMPLATE.format(text=text))
    return path


def test_generated_name():
    assert regen.generated_name("Preview.ui") == "UI_Preview.py"
    assert regen.generated_name("Preview") == "UI_Preview.py"
    # The .ui file name is used as it is, including its case.
    assert regen.generated_name("taxoncl.ui") == "UI_taxoncl.py"


def test_find_pairs_marks_a_ui_file_without_a_generated_file(tmp_path):
    _write_ui(tmp_path, "A.ui")
    _write_ui(tmp_path, "B.ui")
    (tmp_path / "UI_A.py").write_text("x = 1\n")
    (tmp_path / "notes.txt").write_text("not a ui file")

    assert regen.find_pairs(str(tmp_path)) == [
        ("A.ui", "UI_A.py"),
        ("B.ui", None),
    ]


def test_generate_returns_compilable_code_and_writes_nothing(tmp_path):
    _write_ui(tmp_path, "A.ui")

    source = regen.generate("A.ui", str(tmp_path))

    assert "class Ui_Form" in source
    compile(source, "UI_A.py", "exec")
    assert os.listdir(str(tmp_path)) == ["A.ui"]


def test_generate_leaves_the_working_directory_alone(tmp_path):
    _write_ui(tmp_path, "A.ui")
    before = os.getcwd()

    regen.generate("A.ui", str(tmp_path))

    assert os.getcwd() == before


def test_same_code_ignores_pyuic_version_noise():
    generated = (
        "from PyQt5 import QtCore, QtGui, QtWidgets\n"
        "class Ui_Form(object):\n"
        "    def setupUi(self, Form):\n"
        "        self.layout.setContentsMargins(0, 0, 0, 0)\n"
        "        self.label.setText('Hello')\n"
    )
    existing = (
        "from PyQt5 import QtCore, QtWidgets\n"
        "class Ui_Form(object):\n"
        "    def setupUi(self, Form):\n"
        "        self.label.setText('Hello')\n"
        "if __name__ == '__main__':\n"
        "    import sys\n"
    )
    assert regen.same_code(generated, existing)


def test_same_code_ignores_the_order_of_retranslate_statements():
    first = "def retranslateUi(self):\n    self.a.setText('A')\n    self.b.setText('B')\n"
    second = "def retranslateUi(self):\n    self.b.setText('B')\n    self.a.setText('A')\n"
    assert regen.same_code(first, second)


def test_same_code_still_compares_statement_order_in_setup():
    first = "def setupUi(self):\n    self.a = 1\n    self.b = 2\n"
    second = "def setupUi(self):\n    self.b = 2\n    self.a = 1\n"
    assert not regen.same_code(first, second)


def test_same_code_still_compares_retranslate_texts():
    first = "def retranslateUi(self):\n    self.a.setText('A')\n"
    second = "def retranslateUi(self):\n    self.a.setText('Z')\n"
    assert not regen.same_code(first, second)


@pytest.mark.parametrize(
    "existing_line",
    [
        "self.label.setText('Goodbye')",
        # A real margin is a layout change, not version noise.
        "self.label.setContentsMargins(5, 0, 5, 0)",
    ],
)
def test_same_code_detects_real_differences(existing_line):
    generated = "def f(self):\n    self.label.setText('Hello')\n"
    existing = "def f(self):\n    " + existing_line + "\n"
    assert not regen.same_code(generated, existing)


def test_same_code_treats_unparseable_code_as_different():
    assert not regen.same_code("x = 1\n", "def (:\n")


def test_regenerate_writes_the_generated_file(tmp_path):
    _write_ui(tmp_path, "A.ui", text="Hello")

    name = regen.regenerate("A.ui", str(tmp_path))

    assert name == "UI_A.py"
    text = (tmp_path / "UI_A.py").read_text(encoding="utf-8")
    assert "Hello" in text


def test_check_reports_a_file_that_no_longer_matches_its_ui_file(tmp_path):
    _write_ui(tmp_path, "A.ui", text="Hello")
    _write_ui(tmp_path, "B.ui", text="Hello")
    _write_ui(tmp_path, "C.ui", text="Hello")  # no UI_C.py
    regen.regenerate("A.ui", str(tmp_path))
    regen.regenerate("B.ui", str(tmp_path))
    # Edit the .ui file after generating B, as a Designer change would.
    _write_ui(tmp_path, "B.ui", text="Changed")

    same, different = regen.check(str(tmp_path))

    assert same == ["A.ui"]
    assert different == ["B.ui"]


def test_main_check_lists_differences_and_writes_nothing(monkeypatch, capsys):
    monkeypatch.setattr(regen, "check", lambda: (["A.ui", "B.ui"], ["C.ui"]))
    written = []
    monkeypatch.setattr(regen, "regenerate", lambda name: written.append(name))

    assert regen.main(["--check"]) == 0

    out = capsys.readouterr().out
    assert "differs: C.ui" in out
    assert "2 match, 1 differ" in out
    assert written == []


def test_main_all_skips_a_ui_file_with_no_generated_file(monkeypatch, capsys):
    monkeypatch.setattr(
        regen, "find_pairs", lambda: [("A.ui", "UI_A.py"), ("B.ui", None)]
    )
    written = []
    monkeypatch.setattr(regen, "regenerate", lambda name: written.append(name) or "x")

    assert regen.main(["--all"]) == 0

    assert written == ["A.ui"]


def test_main_adds_the_extension_to_a_bare_name(monkeypatch):
    written = []
    monkeypatch.setattr(regen, "regenerate", lambda name: written.append(name) or "x")

    regen.main(["Preview"])

    assert written == ["Preview.ui"]


def test_committed_ui_files_match_their_ui_files():
    # A UI_*.py file is generated. If this fails, someone edited a UI_ file by
    # hand: make the change in the .ui file (Qt Designer) and regenerate with
    # `python regenerate_ui_files.py <name>.ui`.
    same, different = regen.check()

    assert different == []
    assert len(same) > 60


def test_no_tracked_files_differ_only_by_case():
    # Two tracked names that differ only by case are one file on Windows and
    # on macOS. The in-app updater runs `git merge`, and deleting one of the
    # two names there deletes the file the other still refers to.
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        listing = subprocess.run(
            ["git", "ls-files"],
            cwd=repo,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("git is not available here")

    by_lower = {}
    for name in listing.splitlines():
        by_lower.setdefault(name.lower(), []).append(name)

    assert [names for names in by_lower.values() if len(names) > 1] == []


def test_main_needs_names_or_a_flag():
    with pytest.raises(SystemExit):
        regen.main([])
