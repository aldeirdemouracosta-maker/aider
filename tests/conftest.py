"""Skip tests that need resources the current environment doesn't provide.

Markers:
  network    - needs outbound internet access
  audio      - needs a working PortAudio/soundfile setup
  streamlit  - needs streamlit installed
"""

import functools
import importlib.util

import pytest


@functools.lru_cache(maxsize=None)
def _has_network():
    try:
        import requests

        return requests.head("https://example.com", timeout=5).status_code < 400
    except Exception:
        return False


@functools.lru_cache(maxsize=None)
def _has_audio():
    try:
        import sounddevice  # noqa: F401
        import soundfile  # noqa: F401

        return True
    except (ImportError, OSError):
        return False


def _has_streamlit():
    return importlib.util.find_spec("streamlit") is not None


_CHECKS = {
    "network": (_has_network, "no outbound network access"),
    "audio": (_has_audio, "sounddevice/soundfile unavailable"),
    "streamlit": (_has_streamlit, "streamlit not installed"),
}


def pytest_configure(config):
    for name, (_, reason) in _CHECKS.items():
        config.addinivalue_line("markers", f"{name}: skipped when {reason}")


def pytest_collection_modifyitems(config, items):
    for item in items:
        for name, (check, reason) in _CHECKS.items():
            if item.get_closest_marker(name) and not check():
                item.add_marker(pytest.mark.skip(reason=reason))
