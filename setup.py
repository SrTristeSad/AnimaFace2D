"""Build the original C++ facial engine using the stable CPython buffer interface."""
import sys
from setuptools import Extension, setup

flags = ["/O2", "/std:c++17", "/fp:precise"] if sys.platform == "win32" else ["-O3", "-std=c++17", "-ffp-contract=off"]
setup(ext_modules=[Extension(
    "animaface2d.engine._face_native",
    ["src/animaface2d/engine/native/face.cpp"],
    language="c++",
    extra_compile_args=flags,
)])
