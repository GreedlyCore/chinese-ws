"""Check that publication is tied to the reviewed build and explicit approval."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('book', Path(__file__).resolve().parents[1] / 'book.py')
book = importlib.util.module_from_spec(spec)
spec.loader.exec_module(book)


class ReviewWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        workspace = Path(self.temp.name)
        root = workspace / 'chinese-handbook'
        build = root / 'build'
        offline = build / 'offline'
        for filename, content in {
            'AGENTS.md': 'Review before publishing.',
            '.github/workflows/pages.yml': 'workflow',
            'chinese-handbook/main.tex': 'book source',
            'hanzi-graph/dist/index.html': 'graph',
            'chinese-handbook/build/main.pdf': 'PDF',
            'chinese-handbook/build/offline/handbook/handbook.pdf': 'PDF',
            'chinese-handbook/build/offline/handbook/index.html': 'webpage',
        }.items():
            target = workspace / filename
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)
        for name, value in {'WORKSPACE': workspace, 'ROOT': root, 'BUILD': build,
                            'OFFLINE': offline, 'REVIEW': build / 'review.json'}.items():
            patcher = patch.object(book, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        book.REVIEW.write_text(json.dumps({'sources': book.sources(), 'artifacts': book.artifacts()}))

    def git(self, dirty='', branch='main'):
        def result(command, **kwargs):
            if command[:3] == ['git', 'status', '--porcelain']:
                return SimpleNamespace(stdout=dirty)
            if command[:3] == ['git', 'branch', '--show-current']:
                return SimpleNamespace(stdout=branch)
            if command[:2] == ['git', 'push']:
                return SimpleNamespace(stdout='')
            raise AssertionError(command)
        return patch.object(book, 'run', side_effect=result)

    def test_unchanged_review_validates(self):
        book.verify_review()

    def test_source_edit_requires_new_review(self):
        (book.ROOT / 'main.tex').write_text('changed source')
        with self.assertRaisesRegex(RuntimeError, 'Rebuild and review'):
            book.verify_review()

    def test_output_edit_requires_new_review(self):
        (book.OFFLINE / 'handbook/index.html').write_text('changed webpage')
        with self.assertRaisesRegex(RuntimeError, 'Rebuild and review'):
            book.verify_review()

    def test_replaced_pdf_requires_rebuild(self):
        (book.ROOT / 'build/main.pdf').write_text('different PDF')
        with self.assertRaisesRegex(RuntimeError, 'PDF differs'):
            book.verify_review()

    def test_missing_approval_never_pushes(self):
        with self.git() as git:
            with self.assertRaisesRegex(RuntimeError, 'explicitly approve'):
                book.publish(False, False)
            self.assertFalse(any(call.args[0][:2] == ['git', 'push'] for call in git.call_args_list))

    def test_dry_run_never_pushes_even_when_approved(self):
        with self.git() as git:
            book.publish(True, True)
            self.assertFalse(any(call.args[0][:2] == ['git', 'push'] for call in git.call_args_list))

    def test_dirty_worktree_never_pushes(self):
        with self.git(dirty=' M unrelated-file') as git:
            with self.assertRaisesRegex(RuntimeError, 'worktree'):
                book.publish(True, False)
            self.assertFalse(any(call.args[0][:2] == ['git', 'push'] for call in git.call_args_list))

    def test_other_branch_never_pushes(self):
        with self.git(branch='draft') as git:
            with self.assertRaisesRegex(RuntimeError, 'main only'):
                book.publish(True, False)
            self.assertFalse(any(call.args[0][:2] == ['git', 'push'] for call in git.call_args_list))

    def test_approved_clean_review_pushes_only_main(self):
        # The Git call is mocked: this test makes no network requests.
        with self.git() as git:
            book.publish(True, False)
            pushes = [call.args[0] for call in git.call_args_list if call.args[0][:2] == ['git', 'push']]
            self.assertEqual(pushes, [['git', 'push', 'origin', 'HEAD:main']])


if __name__ == '__main__':
    unittest.main()
