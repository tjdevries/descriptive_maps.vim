import os
import sys
import tempfile
import types
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
RPLUGIN_DIR = os.path.join(REPO_ROOT, 'rplugin', 'python3')
if RPLUGIN_DIR not in sys.path:
    sys.path.insert(0, RPLUGIN_DIR)

if 'neovim' not in sys.modules:
    _nv = types.ModuleType('neovim')
    _nv.plugin = lambda cls: cls
    _nv.command = lambda *args, **kwargs: (lambda fn: fn)
    _nv.function = lambda *args, **kwargs: (lambda fn: fn)
    sys.modules['neovim'] = _nv

if 'descriptive_maps.prompt.prompt' not in sys.modules:
    _prompt_pkg = types.ModuleType('descriptive_maps.prompt')
    _prompt_mod = types.ModuleType('descriptive_maps.prompt.prompt')

    class _DummyPrompt:
        def __init__(self, nvim):
            self.nvim = nvim

    _prompt_mod.Prompt = _DummyPrompt
    _prompt_mod.STATUS_ACCEPT = 1
    sys.modules['descriptive_maps.prompt'] = _prompt_pkg
    sys.modules['descriptive_maps.prompt.prompt'] = _prompt_mod

from descriptive_maps.config import DescriptorConfig, FilterCase
from descriptive_maps.descriptor import option_filter
from descriptive_maps.parser import ParsedLine, parse


class TestParserAndFilter(unittest.TestCase):
    def test_line_zero_mapping_does_not_wrap_to_eof_comment(self):
        with tempfile.NamedTemporaryFile('w', suffix='.vim', delete=False) as tf:
            tf.write('nnoremap ,a :echo 1<CR>\n" unrelated footer comment\n')
            path = tf.name
        try:
            pl = ParsedLine(
                'n  ,a           :echo 1<CR>',
                '        Last set from ' + path,
            )
            self.assertEqual(pl.comments, [])
        finally:
            os.unlink(path)

    def test_preceding_comments_collected_in_order(self):
        with tempfile.NamedTemporaryFile('w', suffix='.vim', delete=False) as tf:
            tf.write('" first\n" second\nnnoremap ,a :echo 1<CR>\n')
            path = tf.name
        try:
            pl = ParsedLine(
                'n  ,a           :echo 1<CR>',
                '        Last set from ' + path,
            )
            self.assertEqual(pl.comments, ['first', 'second'])
        finally:
            os.unlink(path)

    def test_parse_ignores_orphan_last_set_from(self):
        res = parse(['v  ,x  :foo<CR>', '        Last set from /tmp/x.vim'], mode='n')
        self.assertEqual(res, [])

    def test_option_filter_respects_filter_case(self):
        opts = [
            ParsedLine('n  ,Aa           :echo 1<CR>'),
            ParsedLine('n  ,aa           :echo 2<CR>'),
        ]
        default_cfg = DescriptorConfig({'descriptive_maps#filter_case': 'default'})
        ignore_cfg = DescriptorConfig({'descriptive_maps#filter_case': 'ignorecase'})

        self.assertEqual([o.lhs for o in option_filter(opts, ',a', default_cfg)], [',aa'])
        self.assertEqual([o.lhs for o in option_filter(opts, ',a', ignore_cfg)], [',Aa', ',aa'])
        self.assertEqual([o.lhs for o in option_filter(opts, ',a', FilterCase.default)], [',aa'])
        self.assertEqual([o.lhs for o in option_filter(opts, ',a', FilterCase.ignorecase)], [',Aa', ',aa'])


if __name__ == '__main__':
    unittest.main()
