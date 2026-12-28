#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.
License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
Regenerate the UI_*.py files in this folder from their Qt Designer .ui files,
with the same compiler as the pyuic5 command (PyQt5.uic.compileUi).

    python regenerate_ui_files.py --check          list files that differ
    python regenerate_ui_files.py Preview.ui       regenerate one file
    python regenerate_ui_files.py --all            regenerate every file that
                                                   already has a UI_ file

SCRIPT DEPENDENCIES
------------------------------------------------------------------------------
    This script is part of the pymdwizard package and is not intended to be
    used by the application. It needs PyQt5 only.

NOTES
------------------------------------------------------------------------------
The compiler runs with this folder as the working directory, so the icon
paths in the generated code stay relative, as in the committed files.

The name of a generated file is "UI_" plus the name of the .ui file, so
Preview.ui becomes UI_Preview.py. A .ui file with no UI_ file yet is skipped
by --all and --check; name it on the command line to generate it.

--check compares the syntax trees of the generated and the committed code,
leaving out four kinds of difference that come only from the pyuic version
that wrote the committed files: setContentsMargins(0, 0, 0, 0) calls, the
"from PyQt5 import ..." line, the if __name__ == "__main__" block, and the
order of the statements in retranslateUi (it only sets texts).
Comments, such as the generator version in the header, are never compared.

UI_Taxonomy.py and UI_taxonomy.py are one file on Windows. After changing it,
follow the two-index-entry procedure in .kiro/steering/workflow.md before
committing.
"""

# Standard python libraries.
import argparse
import ast
import contextlib
import io
import os
import sys

# Non-standard python libraries.
try:
    from PyQt5 import uic
except ImportError as err:
    raise ImportError(err, __file__)

UI_DIR = os.path.dirname(os.path.abspath(__file__))


def generated_name(ui_name):
    """
    Name of the generated file for a .ui file.

    Parameters
    ----------
    ui_name : str
        File name of the .ui file, with or without the ".ui" extension

    Returns
    -------
    str
        For example "UI_Preview.py" for "Preview.ui"
    """
    stem = os.path.basename(ui_name)
    if stem.lower().endswith(".ui"):
        stem = stem[:-3]
    return "UI_{}.py".format(stem)


def find_pairs(directory=UI_DIR):
    """
    Pair each .ui file with the UI_ file generated from it.

    Parameters
    ----------
    directory : str
        Folder to search

    Returns
    -------
    list of (str, str or None)
        Sorted (ui file name, UI_ file name) pairs. The second item is None
        for a .ui file that has no UI_ file yet.
    """
    pairs = []
    for name in sorted(os.listdir(directory)):
        if not name.endswith(".ui"):
            continue
        py_name = generated_name(name)
        has_py = os.path.exists(os.path.join(directory, py_name))
        pairs.append((name, py_name if has_py else None))
    return pairs


@contextlib.contextmanager
def _working_directory(path):
    """Change the working directory for the duration of a with block."""
    previous = os.getcwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(previous)


def generate(ui_name, directory=UI_DIR):
    """
    Compile a .ui file to Python source, without writing it.

    Parameters
    ----------
    ui_name : str
        File name of the .ui file, relative to directory
    directory : str
        Folder with the .ui file; also the working directory for the compiler

    Returns
    -------
    str
        The generated Python source
    """
    out = io.StringIO()
    with _working_directory(directory):
        uic.compileUi(ui_name, out, execute=False, indent=4)
    return out.getvalue()


class _Normalizer(ast.NodeTransformer):
    """Drop the two differences that come only from the pyuic version."""

    def visit_If(self, node):
        test = node.test
        if (
            isinstance(test, ast.Compare)
            and isinstance(test.left, ast.Name)
            and test.left.id == "__name__"
        ):
            return None
        return self.generic_visit(node)

    def visit_FunctionDef(self, node):
        node = self.generic_visit(node)
        if node.name == "retranslateUi":
            # It only sets texts, so the order of its statements does not
            # matter. Sort them so a moved call is not reported as a change.
            node.body = sorted(node.body, key=ast.dump)
        return node

    def visit_ImportFrom(self, node):
        # The list of names after "from PyQt5 import" depends on the version.
        if node.module == "PyQt5":
            return None
        return node

    def visit_Expr(self, node):
        call = node.value
        if (
            isinstance(call, ast.Call)
            and isinstance(call.func, ast.Attribute)
            and call.func.attr == "setContentsMargins"
            and len(call.args) == 4
            and all(isinstance(a, ast.Constant) and a.value == 0 for a in call.args)
        ):
            return None
        return self.generic_visit(node)


def _normalized_dump(source):
    return ast.dump(_Normalizer().visit(ast.parse(source)))


def same_code(generated, existing):
    """
    Compare two pieces of generated code, ignoring pyuic version noise.

    Parameters
    ----------
    generated : str
        Source from generate()
    existing : str
        Source of the committed file

    Returns
    -------
    bool
        True if the syntax trees match after normalizing
    """
    try:
        return _normalized_dump(generated) == _normalized_dump(existing)
    except SyntaxError:
        return False


def regenerate(ui_name, directory=UI_DIR):
    """Write the UI_ file for a .ui file and return its name."""
    source = generate(ui_name, directory)
    path = os.path.join(directory, generated_name(ui_name))
    with open(path, "w", encoding="utf-8") as f:
        f.write(source)
    return os.path.basename(path)


def check(directory=UI_DIR):
    """
    Find the UI_ files that differ from what their .ui file generates.

    Returns
    -------
    tuple of (list of str, list of str)
        .ui file names whose UI_ file matches, and those whose UI_ file
        differs. A .ui file with no UI_ file is in neither list.
    """
    same, different = [], []
    for ui_name, py_name in find_pairs(directory):
        if py_name is None:
            continue
        with open(os.path.join(directory, py_name), encoding="utf-8") as f:
            existing = f.read()
        if same_code(generate(ui_name, directory), existing):
            same.append(ui_name)
        else:
            different.append(ui_name)
    return same, different


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("PURPOSE")[0])
    parser.add_argument("names", nargs="*", help=".ui files to regenerate")
    parser.add_argument(
        "--all",
        action="store_true",
        help="regenerate every .ui file that already has a UI_ file",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="write nothing; list the UI_ files that differ",
    )
    args = parser.parse_args(argv)

    if args.check:
        same, different = check()
        for name in different:
            print("differs: {}".format(name))
        print("{} match, {} differ".format(len(same), len(different)))
        return 0

    if args.names:
        names = args.names
    elif args.all:
        names = [ui for ui, py in find_pairs() if py is not None]
    else:
        parser.error("name the .ui files to regenerate, or use --all or --check")

    for name in names:
        if not name.endswith(".ui"):
            name += ".ui"
        print("wrote {}".format(regenerate(name)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
