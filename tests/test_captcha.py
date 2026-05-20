from __future__ import annotations

import pytest

from easy_social import captcha

pytestmark = pytest.mark.unit

_ALLOWED = set("ABCDEFGHJKLMNPQRSTUVWXYZ23456789")


def test_generate_captcha_text_length_and_charset():
    text = captcha.generate_captcha_text(6)
    assert len(text) == 6
    assert set(text.upper()) <= _ALLOWED


def test_render_captcha_png_is_valid_png():
    png = captcha.render_captcha_png("ab12c")
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(png) > 200
