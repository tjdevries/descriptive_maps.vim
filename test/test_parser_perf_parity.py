import os
import sys
import tempfile
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
MOD_DIR = os.path.join(REPO_ROOT, 'rplugin', 'python3', 'descriptive_maps')
if MOD_DIR not in sys.path:
    sys.path.insert(0, MOD_DIR)

import parser as dmaps_parser


class TestParserCacheAndOrder(unittest.TestCase):
    def test_comments_cached_after_add_source_file_line(self):
        with tempfile.NamedTemporaryFile('w', suffix='.vim', delete=False) as tf:
            tf.write('" first\n" second\n" third\nnnoremap ,a :echo 1<CR>\n')
            path = tf.name
        try:
            pl = dmaps_parser.ParsedLine('n  ,a           :echo 1<CR>')
            pl.add_source_file_line('        Last set from ' + path)
            first = pl.comments
            self.assertEqual(first, ['first', 'second', 'third'])
            # After reading once, comments remain cached without re-reading disk
            os.unlink(path)
            self.assertEqual(pl.comments, ['first', 'second', 'third'])
            self.assertFalse(pl.requires_update)
        finally:
            if os.path.exists(path):
                os.unlink(path)

    def test_add_source_file_line_invalidates_cache(self):
        with tempfile.NamedTemporaryFile('w', suffix='.vim', delete=False) as tf1, \
             tempfile.NamedTemporaryFile('w', suffix='.vim', delete=False) as tf2:
            tf1.write('" one\nnnoremap ,a :echo 1<CR>\n')
            tf2.write('" two\nnnoremap ,a :echo 1<CR>\n')
            p1, p2 = tf1.name, tf2.name
        try:
            pl = dmaps_parser.ParsedLine('n  ,a           :echo 1<CR>')
            pl.add_source_file_line('        Last set from ' + p1)
            self.assertEqual(pl.comments, ['one'])
            pl.add_source_file_line('        Last set from ' + p2)
            self.assertEqual(pl.source_file, p2)
            self.assertEqual(pl.comments, ['two'])
        finally:
            os.unlink(p1)
            os.unlink(p2)


if __name__ == '__main__':
    unittest.main()
