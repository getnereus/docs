"""A browser of this suite sees the distribution's fonts alone (#3990, conftest.py, fonts.conf): a font the person installed
draws other pixels, and a screenshot baseline would pass on one machine and fail on another. Skips without fontconfig."""
import pathlib
import shutil
import subprocess

import pytest


def test_the_browsers_see_only_the_distribution_s_fonts():
  if not shutil.which("fc-list"):
    pytest.skip("no fontconfig")
  # The environment the driver and its browsers inherit.
  listed = subprocess.run(["fc-list", ":", "file"], capture_output=True, text=True, timeout=60, check=True)
  fonts = [pathlib.PurePath(line.split(":")[0].strip()) for line in listed.stdout.splitlines() if line.strip()]
  assert fonts, "fontconfig offers no font at all"
  assert [str(font) for font in fonts if not font.is_relative_to("/usr/share/fonts") or "msttcorefonts" in font.parts] == []
