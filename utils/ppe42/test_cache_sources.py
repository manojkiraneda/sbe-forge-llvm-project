# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""Exercise restored-object timestamp races without compiling LLVM."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from cache_sources import PENDING, STATE, prepare


class RestoredSourcesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.source = Path(self.tmp.name) / 'source'
        self.source.mkdir()
        self.build = Path(self.tmp.name) / 'build'
        self.build.mkdir()
        self.git('init', '-q')
        for name in ('changed.cpp', 'unchanged.cpp'):
            (self.source / name).write_text('original\n')
        self.git('add', '.')
        (self.build / 'build.ninja').touch()

    def git(self, *args):
        subprocess.run(['git', '-C', str(self.source), *args], check=True,
                       stdout=subprocess.DEVNULL)

    def mark_built(self):
        (self.build / PENDING).replace(self.build / STATE)

    def old_checkout(self):
        for path in self.source.glob('*.cpp'):
            os.utime(path, (100, 100))

    def test_legacy_cache_refreshes_sources(self):
        self.old_checkout()
        self.assertEqual(prepare(self.source, self.build), 2)
        self.assertGreater((self.source / 'changed.cpp').stat().st_mtime, 100)
        self.assertFalse((self.build / STATE).exists())

    def test_identical_content_keeps_incremental_build(self):
        prepare(self.source, self.build)
        self.mark_built()
        self.old_checkout()
        self.assertEqual(prepare(self.source, self.build), 0)
        self.assertEqual((self.source / 'unchanged.cpp').stat().st_mtime, 100)

    def test_branch_change_refreshes_only_changed_source(self):
        prepare(self.source, self.build)
        self.mark_built()
        (self.source / 'changed.cpp').write_text('new branch\n')
        self.git('add', '.')
        self.old_checkout()
        self.assertEqual(prepare(self.source, self.build), 1)
        self.assertGreater((self.source / 'changed.cpp').stat().st_mtime, 100)
        self.assertEqual((self.source / 'unchanged.cpp').stat().st_mtime, 100)

    def test_new_build_needs_no_invalidation(self):
        (self.build / 'build.ninja').unlink()
        self.old_checkout()
        self.assertEqual(prepare(self.source, self.build), 0)
        self.assertTrue((self.build / PENDING).exists())


if __name__ == '__main__':
    unittest.main()
