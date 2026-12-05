import tempfile
import unittest
from pathlib import Path
from archive import Archive
from expedition import Expedition
from main import restart_maze


def finish(e,seed=95,theme="classic"):
    maze,tour=restart_maze(21,21,seed,theme=theme)
    e.begin(maze,tour,theme,seed)
    tour.advance(100000)
    e.observe(tour,10.)
    return e


class ArchiveTests(unittest.TestCase):
    def test_restart_persists_and_replays_do_not_duplicate_collection(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"archive.sqlite3"
            e=finish(Expedition())
            first=Archive(path)
            try:
                a=first.checkpoint(e)
                self.assertGreater(a["unique_relics"],0)
                self.assertEqual(a["cleared"],1)
                self.assertEqual(a["sessions"],1)
                self.assertEqual(first.checkpoint(e),a)
                self.assertFalse(e.pending_discoveries)
                self.assertFalse(e.pending_clears)
            finally:
                first.close()
            second=Archive(path)
            try:
                b=second.checkpoint(finish(Expedition()))
                self.assertEqual(b["unique_relics"],a["unique_relics"])
                self.assertEqual(b["collection"],a["collection"])
                self.assertEqual(b["relic_visits"],2*a["relic_visits"])
                self.assertEqual(b["distance"],round(2*e.total_distance,1))
                self.assertEqual(b["cleared"],2)
                self.assertEqual(b["sessions"],2)
                self.assertEqual(b["worlds"]["classic"],2)
                self.assertTrue(b["milestones"][0]["unlocked"])
            finally:
                second.close()

    def test_checkpoint_before_and_after_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=Archive(Path(tmp)/"archive.sqlite3")
            try:
                maze,tour=restart_maze(5,5,95)
                e=Expedition()
                e.begin(maze,tour,"classic",95)
                self.assertEqual(store.checkpoint(e)["cleared"],0)
                tour.advance(1000)
                e.observe(tour,1)
                self.assertEqual(store.checkpoint(e)["cleared"],1)
                self.assertEqual(store.summary()["sessions"],1)
            finally:
                store.close()

    def test_corrupt_database_is_not_silently_replaced(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"archive.sqlite3"
            path.write_bytes(b"not a database")
            with self.assertRaises(sqlite3.Error):
                Archive(path)
            self.assertEqual(path.read_bytes(),b"not a database")
