"""Build a .ipynb from a cell spec and execute it, embedding outputs (no Jupyter needed).

Usage: python tools/build_notebook.py specs/01_cleaning.py notebooks/01_cleaning.ipynb
A spec file defines CELLS = [("md", "..."), ("code", "..."), ...].
"""
import ast
import base64
import contextlib
import io
import json
import os
import runpy
import sys
import traceback

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def lines(src):
    parts = src.strip("\n").split("\n")
    return [p + "\n" for p in parts[:-1]] + [parts[-1]]


def run_cell(src, ns):
    outputs = []
    buf = io.StringIO()
    tree = ast.parse(src)
    last = None
    if tree.body and isinstance(tree.body[-1], ast.Expr):
        last = ast.Expression(tree.body.pop().value)
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(tree, "<cell>", "exec"), ns)
            val = eval(compile(last, "<cell>", "eval"), ns) if last else None
    except Exception:
        print(buf.getvalue())
        traceback.print_exc()
        raise
    if buf.getvalue():
        outputs.append({"output_type": "stream", "name": "stdout", "text": lines(buf.getvalue())})
    for num in plt.get_fignums():
        fig = plt.figure(num)
        b = io.BytesIO()
        fig.savefig(b, format="png", dpi=110, bbox_inches="tight")
        outputs.append({"output_type": "display_data", "metadata": {},
                        "data": {"image/png": base64.b64encode(b.getvalue()).decode(), "text/plain": ["<Figure>"]}})
    plt.close("all")
    if val is not None and not (isinstance(val, matplotlib.figure.Figure)):
        data = {"text/plain": lines(repr(val))}
        if hasattr(val, "_repr_html_"):
            html = val._repr_html_()
            if html:
                data["text/html"] = lines(html)
        outputs.append({"output_type": "execute_result", "metadata": {}, "data": data, "execution_count": None})
    return outputs


def main(spec_path, out_path):
    cells_spec = runpy.run_path(spec_path)["CELLS"]
    os.chdir(os.path.dirname(os.path.abspath(out_path)))
    ns = {"__name__": "__main__"}
    cells, n = [], 0
    for kind, src in cells_spec:
        if kind == "md":
            cells.append({"cell_type": "markdown", "metadata": {}, "source": lines(src)})
            continue
        n += 1
        outs = run_cell(src, ns)
        for o in outs:
            if o["output_type"] == "execute_result":
                o["execution_count"] = n
        cells.append({"cell_type": "code", "metadata": {}, "execution_count": n, "source": lines(src), "outputs": outs})
    nb = {"cells": cells, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                                       "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
    with open(os.path.basename(out_path), "w") as f:
        json.dump(nb, f, indent=1)
    print(f"wrote {out_path}: {len(cells)} cells")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
