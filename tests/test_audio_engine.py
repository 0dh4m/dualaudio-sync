"""Tests for the parts of the audio engine that need no sound card or Sonos speaker."""

import importlib
import io
import re
import sys
import unittest
import wave
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

# These only exist on Windows, with the audio packages installed.
HARDWARE_MODULES = ("numpy", "pyaudiowpatch", "audioop", "winreg")


def load_engine():
    stubs = {name: mock.MagicMock() for name in HARDWARE_MODULES}
    with mock.patch.dict(sys.modules, stubs):
        return importlib.import_module("audio_engine")


engine_module = load_engine()


class WavHeader(unittest.TestCase):
    def test_header_is_readable_as_pcm_wav(self):
        header = engine_module.create_wav_header()
        self.assertEqual(len(header), 44)
        with wave.open(io.BytesIO(header)) as stream:
            self.assertEqual(stream.getframerate(), 44100)
            self.assertEqual(stream.getnchannels(), 2)
            self.assertEqual(stream.getsampwidth(), 2)


class Settings(unittest.TestCase):
    def setUp(self):
        # Skip __init__, which opens the audio devices.
        self.engine = engine_module.AudioEngine.__new__(engine_module.AudioEngine)
        self.engine.sonos = mock.Mock()

    def test_delay_is_limited_to_four_seconds(self):
        self.assertEqual(self.engine.set_delay_ms(800), 800)
        self.assertEqual(self.engine.set_delay_ms(9000), 4000)

    def test_missing_delay_uses_the_default(self):
        self.assertEqual(self.engine.set_delay_ms(None), 1150)

    def test_preamp_gain_is_limited(self):
        self.assertEqual(self.engine.set_preamp_gain(0.2), 1.0)
        self.assertEqual(self.engine.set_preamp_gain(9), 3.0)

    def test_volume_is_limited_and_sent_to_sonos(self):
        self.assertEqual(self.engine.set_volume("sonos", 140), 100)
        self.engine.sonos.set_volume.assert_called_once_with(100)
        self.assertEqual(self.engine.set_volume("master", -5), 0)


class DashboardPort(unittest.TestCase):
    def test_launcher_and_readme_use_the_server_port(self):
        source = (ROOT / "backend" / "app.py").read_text(encoding="utf-8")
        port = re.search(r"^SERVER_PORT = (\d+)", source, re.M).group(1)
        for name in ("scripts/start.bat", "README.md", "docs/README_AR.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertEqual(set(re.findall(r"localhost:(\d+)", text)), {port}, name)


if __name__ == "__main__":
    unittest.main()
