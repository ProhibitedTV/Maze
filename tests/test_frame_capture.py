"""Regression checks for nested frame capture destinations."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from main import save_frame_capture


class FrameCaptureTests(unittest.TestCase):
    def test_creates_missing_parents_before_writing_frame(self):
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "new" / "captures" / "frame.png"
            pygame = Mock()
            pixels = bytes([12, 34, 56])
            size = (1, 1)

            def write_png(image, destination):
                self.assertIs(image, pygame.image.frombytes.return_value)
                self.assertEqual(Path(destination), output)
                Path(destination).write_bytes(b"test")

            pygame.image.save.side_effect = write_png
            save_frame_capture(pygame, pixels, size, output)
            save_frame_capture(pygame, pixels, size, output)
            pygame.image.frombytes.assert_called_with(pixels, size, "RGB", True)
            self.assertTrue(output.is_file())
