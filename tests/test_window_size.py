"""CPU-only checks for the native game window dimensions."""
import contextlib
import io
import unittest
from unittest.mock import patch

import pygame

from config import WINDOW_SIZE
from main import main


class _StopBeforeCreatingWindow(Exception):
    pass


class WindowSizeTests(unittest.TestCase):
    def assert_display_request(self, argv, size, *, fullscreen=False):
        flags = pygame.DOUBLEBUF | pygame.OPENGL
        if fullscreen:
            flags |= pygame.FULLSCREEN
        with (patch.object(pygame.display, "init"),
              patch.object(pygame.display, "gl_set_attribute"),
              patch.object(pygame.display, "set_mode", side_effect=_StopBeforeCreatingWindow) as set_mode,
              patch.object(pygame, "quit")):
            with self.assertRaises(_StopBeforeCreatingWindow):
                main(argv)
        set_mode.assert_called_once_with(size, flags, vsync=1)

    def test_default_live_and_fullscreen_are_unchanged(self):
        self.assert_display_request(["--silent"], WINDOW_SIZE)
        self.assert_display_request(["--silent", "--fullscreen"], WINDOW_SIZE, fullscreen=True)

    def test_explicit_window_size_reaches_live_or_finite_capture(self):
        self.assert_display_request(["--window-size", "1920x1080", "--silent"], (1920, 1080))
        self.assert_display_request(
            ["--window-size", "1280X800", "--frames", "120", "--fixed-step", "--capture", "frame.png"],
            (1280, 800),
        )

    def assert_rejected_before_display(self, argv, message):
        stderr = io.StringIO()
        with patch.object(pygame.display, "init") as init, contextlib.redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as caught:
                main(argv)
        init.assert_not_called()
        self.assertEqual(caught.exception.code, 2)
        self.assertIn(message, stderr.getvalue())

    def test_invalid_sizes_do_not_open_display(self):
        for size in ("1920", "1920x", "1920×1080", "60x1080", "1920x0", "7681x1080", "1920x4321"):
            with self.subTest(size=size):
                self.assert_rejected_before_display(["--window-size", size], "--window-size")

    def test_fullscreen_conflict_is_rejected(self):
        self.assert_rejected_before_display(
            ["--fullscreen", "--window-size", "1920x1080"], "--window-size cannot be used with --fullscreen"
        )
