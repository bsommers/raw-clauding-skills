import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'distill'))
import kb  # noqa: E402


class KbTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.sessions = self.root / 'sessions'
        (self.sessions / 'raw').mkdir(parents=True)

    def write(self, name, text):
        path = self.sessions / name
        path.write_text(text, encoding='utf-8')
        return path

    def run_kb(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = kb.main(list(argv))
        return code, out.getvalue()

    def test_search_stays_within_budget_as_history_grows(self):
        turns = ''.join(f'> cache question {n}\n\n' + 'cache detail ' * 500 + '\n\n' for n in range(50))
        self.write('raw/2026-01-01-a.md', '---\ntype: Session Transcript\n---\n\n## LOG\n\n' + turns)
        for limit in (200, 1000, 4000):
            out = kb.search([str(self.sessions)], ['cache'], limit, 800)
            self.assertLessEqual(len(out), limit)
        self.assertIn('more matching passages', out)

    def test_best_match_is_shown_even_when_larger_than_the_budget(self):
        self.write('2026-01-01-a.md', '# one\n' + 'word ' * 1000)
        out = kb.search([str(self.sessions)], ['word'], 300, 800)
        self.assertIn('word word', out)
        self.assertLessEqual(len(out), 300)

    def test_long_passage_is_shown_where_the_words_cluster(self):
        body = ('why is context costly?\n' + 'filler ' * 300
                + '\nthe context is costly because it is read back\n' + 'filler ' * 300)
        self.write('2026-01-01-a.md', '# one\n' + body)
        out = kb.search([str(self.sessions)], ['context', 'costly', 'read'], 1000, 300)
        self.assertIn('because it is read back', out)

    def test_search_returns_the_matching_exchange_with_its_line(self):
        self.write('raw/2026-01-01-a.md', '## LOG\n\n> about fonts\n\nserif\n\n> about ports\n\nuse 8080\n')
        out = kb.search([str(self.sessions)], ['8080'], 1000, 500)
        self.assertIn(':7\n> about ports', out)
        self.assertNotIn('serif', out)

    def test_passage_matching_more_words_ranks_first(self):
        self.write('2026-01-02-b.md', '# one\nalpha alpha alpha\n# two\nalpha beta\n')
        out = kb.search([str(self.sessions)], ['alpha', 'beta'], 1000, 500)
        self.assertLess(out.index('# two'), out.index('# one'))

    def test_repeated_passage_is_shown_once(self):
        for name in ('2026-01-01-a.md', '2026-01-02-b.md'):
            self.write(name, '# same\nrepeated words\n')
        out = kb.search([str(self.sessions)], ['repeated'], 1000, 500)
        self.assertEqual(out.count('repeated words'), 1)

    def test_list_leaves_out_transcripts_unless_asked(self):
        self.write('2026-01-01-a.md', '---\ntype: Session\n---\n')
        self.write('raw/2026-01-01-a.md', '---\ntype: Session Transcript\n---\n')
        self.assertNotIn('raw', self.run_kb('list', str(self.sessions))[1])
        self.assertIn('raw', self.run_kb('list', str(self.sessions), '--all')[1])

    def test_add_type_keeps_the_modification_time(self):
        path = self.write('2026-01-01-a.md', 'text\n')
        os.utime(path, (1000, 1000))
        self.run_kb('add-type', str(self.sessions), '--write')
        self.assertEqual(path.stat().st_mtime, 1000)

    def test_no_match_says_so(self):
        self.assertEqual(kb.search([str(self.sessions)], ['zzz'], 500, 500), 'No matches.')

    def test_tail_is_bounded(self):
        path = self.write('raw/long.md', 'x' * 10000 + 'THE END')
        _, out = self.run_kb('tail', str(path), '--max-chars', '200')
        self.assertIn('THE END', out)
        self.assertLess(len(out), 300)

    def test_add_type_makes_the_bundle_conform_and_is_idempotent(self):
        old = self.write('2026-01-01-old.md', '---\nsession_id: abc\n---\n\n## LOG\n')
        bare = self.write('raw/bare.md', 'no frontmatter\n')
        self.write('index.md', '# reserved, needs no type\n')
        self.assertEqual(self.run_kb('check', str(self.sessions))[0], 1)

        self.run_kb('add-type', str(self.sessions))
        self.assertNotIn('type:', old.read_text())  # dry run

        self.run_kb('add-type', str(self.sessions), '--write')
        self.assertIn('type: Session\nsession_id: abc', old.read_text())
        self.assertIn('type: Session Transcript', bare.read_text())
        self.assertEqual(self.run_kb('check', str(self.sessions))[0], 0)
        before = old.read_text()
        self.run_kb('add-type', str(self.sessions), '--write')
        self.assertEqual(old.read_text(), before)

    def test_index_lists_files_and_keeps_a_hand_written_one(self):
        self.write('2026-01-01-a b.md', '---\ntype: Session\ndescription: did a thing\n---\n')
        (self.sessions / 'raw' / 'index.md').write_text('mine\n')
        self.run_kb('index', str(self.sessions))
        index = (self.sessions / 'index.md').read_text()
        self.assertIn('(2026-01-01-a%20b.md) - did a thing', index)
        self.assertEqual((self.sessions / 'raw' / 'index.md').read_text(), 'mine\n')

    def test_extractor_writes_a_conformant_transcript_without_printing_it(self):
        log = self.root / 'abc.jsonl'
        log.write_text(json.dumps({'type': 'user', 'message': {'content': 'SECRET-WORDS'}}) + '\n')
        target = self.sessions / 'raw' / 'new.md'
        run = subprocess.run([sys.executable, str(ROOT / 'sync' / 'extract-session.py'), str(log), str(target)],
                             capture_output=True, text=True, check=True, env=dict(os.environ, HOME=str(self.root)))
        self.assertIn('type: Session Transcript', target.read_text())
        self.assertIn('SECRET-WORDS', target.read_text())
        self.assertNotIn('SECRET-WORDS', run.stdout + run.stderr)


if __name__ == '__main__':
    unittest.main()
