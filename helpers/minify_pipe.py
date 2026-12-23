"""Minify an OpenWebUI pipe/filter/tool Python file.

Drops comments, docstrings, annotations and the changelog in the header, uses
one space per indent level, shortens local names and shares repeated strings.
Function, class, attribute and parameter names stay, because OpenWebUI and
pydantic use them. The result is still plain Python, on purpose not packed or
encoded: an admin must be able to read what they install.

Kept as they are: the header OpenWebUI reads (title, version, requirements),
valve descriptions and the annotations of class fields.

Needs uv (https://docs.astral.sh/uv/). uv runs the pinned python-minifier on
Python 3.11, so every machine writes the same file and it works on 3.11+.

Usage:
    python helpers/minify_pipe.py <input.py> [-o <output.py>] [--check]

If -o is omitted, writes <input>.min.py next to the input.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

UV_RUN = ["uv", "run", "--quiet", "--no-project", "--python", "3.11",
          "--with", "python-minifier==3.4.0", "python", "-X", "utf8"]
QUOTES = '"""'


def _split_header(source: str) -> tuple[str, str]:
    """The module docstring as OpenWebUI needs it, and the code after it.

    OpenWebUI only reads the header if the first line is exactly three double quotes.
    """
    if not source.startswith(QUOTES + "\n"):
        return "", source
    end = source.index(QUOTES, len(QUOTES))
    header = re.split(r"(?m)^Changelog\b", source[len(QUOTES):end])[0].rstrip()
    return f"{QUOTES}{header}\n{QUOTES}\n", source[end + len(QUOTES):]


def minify(source: str) -> str:
    header, code = _split_header(source.replace("\r\n", "\n"))
    worker = subprocess.run([*UV_RUN, str(Path(__file__).resolve()), "--worker"],
                            input=code.encode("utf-8"), capture_output=True)
    if worker.returncode:
        raise RuntimeError(f"minifying failed:\n{worker.stderr.decode('utf-8', 'replace')}")
    return header + worker.stdout.decode("utf-8").rstrip("\n") + "\n"


def _worker() -> int:
    """Runs inside the uv environment: code on stdin, minified code on stdout."""
    import python_minifier
    from python_minifier.transforms.remove_annotations_options import RemoveAnnotationsOptions

    out = python_minifier.minify(
        sys.stdin.buffer.read().decode("utf-8"),
        remove_literal_statements=True,
        rename_globals=False,
        remove_asserts=False,
        remove_debug=False,
        remove_annotations=RemoveAnnotationsOptions(
            remove_variable_annotations=True,
            remove_return_annotations=True,
            remove_argument_annotations=True,
            remove_class_attribute_annotations=False,  # pydantic and dataclass fields
        ),
    )
    compile(out, "minified", "exec")
    sys.stdout.buffer.write(out.encode("utf-8"))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("input", type=Path, help="Path to source pipe file.")
    parser.add_argument("-o", "--output", type=Path, default=None,
                        help="Output path (default: <input>.min.py).")
    parser.add_argument("--check", action="store_true",
                        help="Accepted for older callers; the output is always compiled on Python 3.11.")
    args = parser.parse_args(argv)

    src = args.input.read_text(encoding="utf-8")
    minified = minify(src)
    out_path = args.output or args.input.with_suffix(".min.py")
    out_path.write_text(minified, encoding="utf-8", newline="\n")

    in_size, out_size = len(src.encode("utf-8")), len(minified.encode("utf-8"))
    print(f"Wrote {out_path}")
    print(f"  size:  {in_size:,} -> {out_size:,} bytes ({(1 - out_size / in_size) * 100:.1f}% smaller)")
    print("  py_compile: OK")
    return 0


if __name__ == "__main__":
    sys.exit(_worker() if sys.argv[1:] == ["--worker"] else main())
