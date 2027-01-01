# SPDX-License-Identifier: MIT
"""re, also for Python 3.10, which has no possessive repeats (\\s*+): there they become ordinary ones, slower on crafted text and otherwise the same."""
import re
import sys
import types

if sys.version_info < (3, 11):
    _python_re = re
    _PART = _python_re.compile(r"\\.|\[\^?\]?(?:\\.|[^\]\\])*\]|([*+?}])\+", _python_re.S)

    def _compile(pattern, flags=0):
        return _python_re.compile(_PART.sub(lambda m: m.group(1) or m.group(), pattern) if isinstance(pattern, str) else pattern, flags)

    re = types.ModuleType("re")
    re.__dict__.update({k: v for k, v in _python_re.__dict__.items() if not k.startswith("__")}, compile=_compile)
