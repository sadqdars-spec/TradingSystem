"""Compatibility shim for the Python stdlib `logging` module.

This project defines an internal module under `app.utils.logging`, which in
some Docker/Python path setups can accidentally shadow the standard library
`logging` module when Python tries to import it. That caused a circular import
during stdlib initialization. To avoid that problem we dynamically load the
real stdlib `logging` implementation and copy its symbols into this module's
namespace so the rest of the system (and third-party libraries) receive a
normal logging module.

Afterwards we provide two convenience helpers `setup_logging` and
`get_logger` (used across the project).
"""
import importlib.util
import importlib.machinery
import sysconfig
import os
import sys

# Locate the stdlib `logging` module file (either package or single file)
_stdlib_dir = sysconfig.get_paths().get('stdlib')
_candidates = []
if _stdlib_dir:
    _candidates.append(os.path.join(_stdlib_dir, 'logging', '__init__.py'))
    _candidates.append(os.path.join(_stdlib_dir, 'logging.py'))

_logging_path = None
for _p in _candidates:
    if _p and os.path.exists(_p):
        _logging_path = _p
        break

if not _logging_path:
    # Fallback: try normal import (best-effort)
    try:
        import logging as _real_logging
    except Exception:
        raise ImportError("Could not locate stdlib logging module")
else:
    spec = importlib.util.spec_from_file_location('_stdlib_logging', _logging_path)
    _real_logging = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(_real_logging)

# Copy stdlib logging attributes into this module namespace
for _k, _v in _real_logging.__dict__.items():
    if _k.startswith('__'):
        continue
    globals()[_k] = _v

# Re-export module as 'logging' in sys.modules to help other importers
sys.modules['logging'] = sys.modules.get('logging', sys.modules.get(__name__, _real_logging))

try:
    # Some code in the project expects helper functions; provide safe wrappers
    from pythonjsonlogger import jsonlogger  # type: ignore
except Exception:
    jsonlogger = None


def setup_logging(level: str = 'INFO'):
    """Setup structured JSON logging using the stdlib logger.

    If pythonjsonlogger is available, we wire a JSON formatter; otherwise
    we leave the stdlib logger configured with a basic StreamHandler.
    """
    logger = _real_logging.getLogger()
    logger.setLevel(level)
    # Clear handlers
    logger.handlers.clear()

    handler = _real_logging.StreamHandler(sys.stdout)
    if jsonlogger is not None:
        formatter = jsonlogger.JsonFormatter('%(asctime)s %(name)s %(levelname)s %(message)s')
    else:
        formatter = _real_logging.Formatter('%(asctime)s %(name)s %(levelname)s %(message)s')

    handler.setFormatter(formatter)
    logger.addHandler(handler)


def get_logger(name: str):
    """Get logger for module (compat wrapper)."""
    return _real_logging.getLogger(name)