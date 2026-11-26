"""Compile pure-C firmware modules into shared libraries for ctypes tests.

Toolchains, tried in order:
1. WISENTRY_C_COMPILER (any gcc-compatible compiler);
2. clang, gcc or mingw32-gcc on PATH;
3. on Windows, MSVC from a Visual Studio or Build Tools installation found through
   vswhere (the "Desktop development with C++" workload).

Libraries are built once per test session and export exactly the functions listed by the
caller, so the same tests work with MinGW, clang and MSVC.
"""
from __future__ import annotations

import atexit
import functools
import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_BUILD_DIR = Path(tempfile.mkdtemp(prefix="wisentry_c_"))
atexit.register(shutil.rmtree, _BUILD_DIR, True)


class CompilerUnavailable(RuntimeError):
    pass


def _gcc_like() -> str | None:
    requested = os.environ.get("WISENTRY_C_COMPILER")
    if requested:
        return shutil.which(requested) or (requested if Path(requested).is_file() else None)
    return next((shutil.which(name) for name in ("clang", "gcc", "mingw32-gcc") if shutil.which(name)), None)


def _msvc_environment() -> dict | None:
    """Environment of vcvars64.bat, captured once (about 3 s), or None without MSVC."""
    if os.name != "nt":
        return None
    vswhere = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / \
        "Microsoft Visual Studio" / "Installer" / "vswhere.exe"
    if not vswhere.is_file():
        return None
    found = subprocess.run([str(vswhere), "-latest", "-products", "*", "-requires",
                            "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath"],
                           capture_output=True, text=True)
    install = found.stdout.strip().splitlines()
    vcvars = Path(install[0]) / "VC" / "Auxiliary" / "Build" / "vcvars64.bat" if install else None
    if vcvars is None or not vcvars.is_file():
        return None
    script = _BUILD_DIR / "env.bat"
    script.write_text(f'@call "{vcvars}" >nul 2>&1\r\n@set\r\n', encoding="ascii")
    result = subprocess.run(["cmd", "/d", "/c", str(script)], capture_output=True, text=True)
    if result.returncode != 0:
        return None
    env = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line and not line.startswith("="))
    # CreateProcess searches the caller's PATH, so keep the absolute path of cl.exe.
    cl = shutil.which("cl", path=env.get("Path") or env.get("PATH"))
    return {"cl": cl, "env": env} if cl else None


@functools.lru_cache(maxsize=1)
def toolchain() -> tuple[str, object] | None:
    compiler = _gcc_like()
    if compiler:
        return "gcc", compiler
    env = _msvc_environment()
    if env:
        return "msvc", env
    return None


def available() -> bool:
    return toolchain() is not None


SKIP_REASON = ("no C compiler: set WISENTRY_C_COMPILER, put clang, gcc or mingw32-gcc on PATH, "
               "or install the Visual Studio C++ build tools")


@functools.lru_cache(maxsize=None)
def build_library(name: str, sources: tuple[str, ...], exports: tuple[str, ...],
                  include_dirs: tuple[str, ...] = ()) -> Path:
    """Build ``sources`` (paths relative to the repository root) into one shared library."""
    chain = toolchain()
    if chain is None:
        raise CompilerUnavailable(SKIP_REASON)
    kind, tool = chain
    key = hashlib.sha1(repr((name, sources, exports, include_dirs)).encode()).hexdigest()[:10]
    directory = _BUILD_DIR / f"{name}_{key}"
    directory.mkdir(parents=True, exist_ok=True)
    suffix = ".dll" if os.name == "nt" else ".so"
    library = directory / f"{name}{suffix}"
    source_paths = [str(ROOT / source) for source in sources]
    includes = [str(ROOT / include) for include in include_dirs]

    definition = directory / f"{name}.def"
    definition.write_text("EXPORTS\n" + "".join(f"    {symbol}\n" for symbol in exports), encoding="ascii")

    if kind == "gcc":
        command = [tool, "-shared", "-O2", "-std=c11", "-ffp-contract=off", "-o", str(library), *source_paths]
        for include in includes:
            command += ["-I", include]
        if os.name == "nt":
            machine = subprocess.run([tool, "-dumpmachine"], capture_output=True, text=True).stdout
            command += [f"-Wl,/DEF:{definition}"] if "msvc" in machine else [str(definition)]
        else:
            command += ["-fPIC", "-lm"]
        result = subprocess.run(command, capture_output=True, text=True)
    else:
        command = [tool["cl"], "/nologo", "/O2", "/std:c11", "/fp:precise", "/W3", "/LD", *source_paths,
                   *[f"/I{include}" for include in includes], f"/Fe{library}", f"/Fo{directory}\\",
                   "/link", f"/DEF:{definition}"]
        result = subprocess.run(command, capture_output=True, text=True, env=tool["env"], cwd=directory)
    if result.returncode != 0:
        raise RuntimeError(f"C build failed ({kind}):\n{result.stdout}\n{result.stderr}")
    return library
