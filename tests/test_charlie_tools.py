import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shared'))
import charlie_tools as c


class CharlieTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.vault = self.base / 'Study Vault'
        c.init_vault(self.vault, self.vault)
        c.add_module(self.vault, 'ELEC362', 'Digital Electronics I', ['数字电路1', '数字电路', '数电'])

    def tearDown(self):
        self.temp.cleanup()

    def source(self, name='brief.md', text='# Submission\nDue 2026-11-10, 17:00 UTC.\n'):
        path = self.base / 'inbox' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path

    def sources(self):
        return c.load_sources(self.vault, c.resolve(c.load_vault(self.vault)[2], 'ELEC362'))

    def snapshot(self):
        return {p.relative_to(self.vault).as_posix(): p.read_bytes()
                for p in self.vault.rglob('*') if p.is_file()}

    def test_confirmation_and_others_leave_no_files(self):
        target = self.base / 'new'
        with self.assertRaisesRegex(ValueError, 'confirm'):
            c.init_vault(target, self.base / 'different')
        self.assertFalse(target.exists())
        with self.assertRaisesRegex(ValueError, 'not implemented'):
            c.init_vault(target, target, 'others')
        self.assertFalse(target.exists())

    def test_retry_initialization_and_duplicate_module_preserve_user_files(self):
        personal = self.vault / 'elec362/Personal/attempt.md'
        personal.write_text('My own work', encoding='utf-8')
        before = self.snapshot()
        with self.assertRaises(ValueError):
            c.init_vault(self.vault, self.vault)
        with self.assertRaises(ValueError):
            c.add_module(self.vault, 'elec362', 'Another Course', ['另一个'])
        self.assertEqual(before, self.snapshot())

    def test_aliases_processing_only_and_ambiguity(self):
        rows = c.load_vault(self.vault)[2]
        for q in ['elec362', '362', '数电', 'digital electronics i']:
            self.assertEqual(c.resolve(rows, q)['code'], 'ELEC362')
        c.add_module(self.vault, 'COMP362', 'Computer Systems', ['数电'])
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            c.resolve(c.load_vault(self.vault)[2], '362')
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            c.resolve(c.load_vault(self.vault)[2], '数电')
        c.change_module(self.vault, 'COMP362', 'status', 'finished')
        self.assertEqual(c.resolve(c.load_vault(self.vault)[2], '数电')['code'], 'ELEC362')
        c.change_module(self.vault, 'ELEC362', 'status', 'finished')
        with self.assertRaises(ValueError):
            c.resolve(c.load_vault(self.vault)[2], '数电')
        self.assertEqual(c.resolve(c.load_vault(self.vault)[2], 'elec362')['status'], 'finished')

    def test_finished_import_warns_without_changes(self):
        c.change_module(self.vault, 'ELEC362', 'status', 'finished')
        before = self.snapshot()
        script = ROOT / 'shared/charlie_tools.py'
        run = subprocess.run([sys.executable, str(script), 'import-files', '--vault', str(self.vault),
                              '--module', 'ELEC362', '--source', str(self.source()),
                              '--kind', 'lecture', '--unit', 'L1'], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(run.returncode, 3, run.stderr)
        self.assertTrue(run.stderr.startswith('[WARNING]'))
        self.assertEqual(before, self.snapshot())

    def test_lecture_parts_shared_code_and_review_are_separate(self):
        self.source('L1a.md', '# Gates\nAND/OR gates.\n')
        self.source('L1b.md', '# Boolean identities\nProof and examples.\n')
        self.source('example.py', "raise RuntimeError('course programs must never execute')\n")
        result = c.import_files(self.vault, '362', self.base / 'inbox', 'lecture', 'L1')
        self.assertEqual(len(result['changed']), 3)
        self.assertTrue((self.vault / 'elec362/Sources/Original/LectureSlides/L1/example.py').is_file())
        self.assertFalse((self.vault / 'elec362/Sources/Original/LectureSlides/L1a').exists())
        self.assertTrue(all(s['versions'][-1]['review'] == 'pending' for s in self.sources()['sources']))
        self.assertIn('Unassessed', c.resolve(c.load_vault(self.vault)[2], '362')['summary'])
        self.assertTrue(c.check(self.vault)['ok'])

    def test_revisions_idempotence_and_renamed_identical_identity(self):
        src = self.source('L1.md', '# Logic\nOld text.\n')
        c.import_files(self.vault, 'ELEC362', src, 'lecture', 'L1')
        repeated = c.import_files(self.vault, 'ELEC362', src, 'lecture', 'L1')
        self.assertEqual(repeated['changed'], [])
        src.write_text('# Logic\nRevised condition.\n', encoding='utf-8')
        c.import_files(self.vault, 'ELEC362', src, 'lecture', 'L1')
        entry = self.sources()['sources'][0]
        self.assertEqual(len(entry['versions']), 2)
        self.assertIn('Old text', (self.vault / entry['versions'][0]['path']).read_text())
        renamed = self.source('renamed.md', src.read_text())
        c.import_files(self.vault, 'ELEC362', renamed, 'lecture', 'L1')
        self.assertEqual(len(self.sources()['sources']), 1)
        self.assertEqual(len(self.sources()['sources'][0]['keys']), 2)

    def test_changed_registered_original_stops_update(self):
        c.import_files(self.vault, 'ELEC362', self.source(), 'assignment', 'A1')
        original = self.vault / self.sources()['sources'][0]['versions'][0]['path']
        original.write_text('overwritten by a person', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'missing/changed'):
            c.import_files(self.vault, 'ELEC362', self.source('new.md'), 'assignment', 'A1')
        self.assertFalse(c.check(self.vault)['ok'])

    def test_rescan_group_with_historical_versions_and_new_file(self):
        src = self.source('L1.md', 'old')
        c.import_files(self.vault, 'ELEC362', src, 'lecture', 'L1')
        src.write_text('new')
        c.import_files(self.vault, 'ELEC362', src, 'lecture', 'L1')
        group = self.vault / 'elec362/Sources/Original/LectureSlides/L1'
        (group / 'extra.md').write_text('additional material')
        result = c.import_files(self.vault, 'ELEC362', group, 'lecture', 'L1')
        self.assertEqual(result['changed'], ['S0002'])
        self.assertEqual(len(self.sources()['sources'][0]['versions']), 2)

    def test_distinct_identical_files_in_one_batch_keep_required_paths(self):
        self.source('examples/a.py', '# shared text')
        self.source('examples/b.py', '# shared text')
        c.import_files(self.vault, 'ELEC362', self.base / 'inbox', 'lecture', 'L1')
        for name in ['a.py', 'b.py']:
            self.assertTrue((self.vault / 'elec362/Sources/Original/LectureSlides/L1/examples' / name).exists())
        self.assertEqual(len(self.sources()['sources']), 2)

    def test_import_new_file_already_in_original_group(self):
        src = self.vault / 'elec362/Sources/Original/LectureSlides/L1/handout.md'
        src.parent.mkdir(parents=True)
        src.write_text('# Handout\nOriginal input.\n', encoding='utf-8')
        c.import_files(self.vault, 'ELEC362', src, 'lecture', 'L1')
        self.assertEqual(len(self.sources()['sources']), 1)
        self.assertEqual(src.read_text(), '# Handout\nOriginal input.\n')

    def test_assignment_partition_dates_and_completion_preserved(self):
        c.import_files(self.vault, 'ELEC362', self.source(), 'assignment', 'A1')
        ai = self.vault / 'elec362/Assignments/A1/Overview.md'
        self.assertTrue(ai.is_file())
        self.assertFalse((ai.parent / 'brief.md').exists())
        payload = dict(id='a1', kind='assignment', title='ELEC362 A1 submission', due='2026-11-10T17:00:00+00:00',
                       source='elec362/Sources/Original/Assignments/A1/brief.md#Submission',
                       steps=[dict(id='plan', title='Prepare a plan')])
        c.record_assessment(self.vault, 'ELEC362', payload)
        todo = self.vault / 'Todo.md'
        todo.write_text(todo.read_text(encoding='utf-8').replace('- [ ]', '- [x]'), encoding='utf-8')
        payload['due'] = '2026-11-12'
        payload['steps'].append(dict(id='test', title='Check the results'))
        c.record_assessment(self.vault, 'ELEC362', payload)
        body = todo.read_text(encoding='utf-8')
        self.assertIn('- [x] Prepare a plan', body)
        self.assertIn('- [ ] Check the results', body)
        self.assertIn('- [x] ELEC362 A1', body)
        self.assertEqual(body.count('charlie:event elec362-a1 -->'), 2)  # opening + closing
        course = (self.vault / 'elec362/Course.md').read_text(encoding='utf-8')
        self.assertNotIn('2026-11-12', course)
        self.assertIn('Todo#^event-elec362-a1', course)
        self.assertTrue(c.check(self.vault)['ok'], c.check(self.vault))

    def test_shared_lecture_group_merges_l2_l3_into_one_source(self):
        first = self.source('lecture2.md', '# Shared lecture\n')
        second = self.source('lecture2.md', '# Shared lecture\n')
        first_result = c.import_files(self.vault, 'ELEC362', first, 'lecture', 'L2', ['L3'])
        second_result = c.import_files(self.vault, 'ELEC362', second, 'lecture', 'L3', ['L2'])
        self.assertEqual(first_result['source_ids'], ['S0001'])
        self.assertEqual(second_result['source_ids'], ['S0001'])
        registry = self.sources()['sources']
        self.assertEqual(len(registry), 1)
        self.assertEqual(registry[0]['shared_units'], ['L2', 'L3'])
        self.assertTrue((self.vault / 'elec362/Sources/Original/LectureSlides/L2/lecture2.md').exists())
        sources_view = (self.vault / 'elec362/Maintenance/Sources.md').read_text(encoding='utf-8')
        self.assertIn('lecture (shared: L2–L3)', sources_view)

    def test_preview_import_is_read_only_and_reports_plan(self):
        src = self.source('preview.md', '# Preview\n')
        before = self.snapshot()
        result = c.import_files(self.vault, 'ELEC362', src, 'lecture', 'L2', ['L3'], preview=True)
        self.assertTrue(result['preview'])
        self.assertEqual(result['source_ids'], ['S0001'])
        self.assertIn('elec362/Sources/Original/LectureSlides/L2/preview.md', result['targets'])
        self.assertEqual(before, self.snapshot())

    def test_assignment_without_official_source_is_minimal(self):
        result = c.record_assessment(self.vault, 'ELEC362', dict(
            id='a1', kind='assignment', title='A1', description='Short user-provided outline',
            due=None, source='not-provided', source_status='not-provided'))
        self.assertEqual(result['source_status'], 'not-provided')
        todo = (self.vault / 'Todo.md').read_text(encoding='utf-8')
        self.assertIn('Source status: not-provided', todo)
        self.assertIn('Description: Short user-provided outline', todo)
        self.assertFalse((self.vault / 'elec362/Assignments/A1/Overview.md').exists())
        with self.assertRaisesRegex(ValueError, 'Do not infer'):
            c.record_assessment(self.vault, 'ELEC362', dict(
                id='a2', kind='assignment', title='A2', source='not-provided',
                source_status='not-provided', steps=[dict(id='guess', title='Guessed step')]))

    def test_exam_quiz_have_no_dedicated_directories(self):
        for kind in ['exam', 'quiz']:
            c.import_files(self.vault, 'ELEC362', self.source(kind + '.md', '# Notice\nDate unknown.\n'), kind)
            c.record_assessment(self.vault, 'ELEC362', dict(id=kind, kind=kind, title=kind.title(),
                                due=None, source='elec362/Sources/Original/' + kind + '.md'))
            self.assertFalse((self.vault / ('elec362/' + kind.title() + 's')).exists())
        self.assertEqual(len(c.event_records((self.vault / 'Todo.md').read_text())), 2)
        course = self.vault / 'elec362/Course.md'
        course.write_text(c.block(course.read_text(encoding='utf-8'), 'assessments', 'Deleted list'), encoding='utf-8')
        self.assertFalse(c.check(self.vault)['ok'])

    def test_clock_requires_offset_and_traversal_rejected(self):
        c.import_files(self.vault, 'ELEC362', self.source(), 'assignment', 'A1')
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'offset'):
            c.record_assessment(self.vault, 'ELEC362', dict(id='a1', kind='assignment', title='A1',
                due='2026-11-10T17:00:00', source='elec362/Sources/Original/Assignments/A1/brief.md'))
        self.assertEqual(before, self.snapshot())
        with self.assertRaises(ValueError):
            c.import_files(self.vault, 'ELEC362', self.source(), 'lecture', '../L1')
        with self.assertRaises(ValueError):
            c.safe_path(self.vault, '../outside')

    def test_source_directory_cannot_contain_vault(self):
        with self.assertRaisesRegex(ValueError, 'contains the vault'):
            c.import_files(self.vault, 'ELEC362', self.base, 'lecture', 'L1')

    def test_collision_preflight_does_not_partly_import_batch(self):
        self.source('a.md', 'first')
        self.source('z.md', 'incoming')
        existing = self.vault / 'elec362/Sources/Original/LectureSlides/L1/z.md'
        existing.parent.mkdir(parents=True)
        existing.write_text('different unregistered original')
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'different bytes'):
            c.import_files(self.vault, 'ELEC362', self.base / 'inbox', 'lecture', 'L1')
        self.assertEqual(before, self.snapshot())

    def test_course_identity_tracks_status_and_summary(self):
        course = self.vault / 'elec362/Course.md'
        initial = course.read_text(encoding='utf-8')
        self.assertIn('**Module code:** `ELEC362`', initial)
        self.assertIn('**Status:** `processing`', initial)
        c.change_module(self.vault, 'ELEC362', 'summary', 'Boolean logic and sequential circuits')
        c.change_module(self.vault, 'ELEC362', 'status', 'finished')
        updated = course.read_text(encoding='utf-8')
        self.assertIn('**Knowledge summarize:** Boolean logic and sequential circuits', updated)
        self.assertIn('**Status:** `finished`', updated)
        self.assertTrue(c.check(self.vault)['ok'])

    def test_summary_preserves_surrounding_prose_and_personal_note(self):
        content = self.vault / 'CONTENT.md'
        content.write_text(content.read_text(encoding='utf-8') + '\nMy personal index notes.\n', encoding='utf-8')
        personal = self.vault / 'elec362/Personal/attempt.md'
        personal.write_bytes(b'My independent answer')
        c.change_module(self.vault, 'ELEC362', 'summary', 'Logic gates; combinational logic（组合逻辑） & conditions.')
        self.assertIn('My personal index notes.', content.read_text(encoding='utf-8'))
        self.assertEqual(personal.read_bytes(), b'My independent answer')

    def test_review_requires_report_and_records_current_version_only(self):
        src = self.source('L1.md', '# First\nSome material.')
        c.import_files(self.vault, 'ELEC362', src, 'lecture', 'L1')
        with self.assertRaises(ValueError):
            c.complete_review(self.vault, 'ELEC362', ['S0001'], 'missing.md')
        report = 'elec362/Maintenance/Review-01.md'
        (self.vault / report).write_text('Actual review evidence and remaining limitations.')
        c.complete_review(self.vault, 'ELEC362', ['S0001'], report)
        src.write_text('# Revision\nNew material.')
        c.import_files(self.vault, 'ELEC362', src, 'lecture', 'L1')
        versions = self.sources()['sources'][0]['versions']
        self.assertEqual([v['review'] for v in versions], ['checked', 'pending'])

    def test_unique_todo_and_unextractable_originals_visible(self):
        src = self.source('scan.bin', 'not a supported format')
        result = c.import_files(self.vault, 'ELEC362', src, 'other')
        self.assertEqual(result['extraction'][0]['status'], 'needs-reader')
        (self.vault / 'elec362/Todo.md').write_text('duplicate')
        self.assertFalse(c.check(self.vault)['ok'])

    def test_isolated_installed_bundle_has_no_checkout_dependency(self):
        bundle = self.base / 'installed-skill'
        shutil.copytree(ROOT / 'skills/charlie-setup-vault', bundle)
        dest = self.base / 'portable-vault'
        run = subprocess.run([sys.executable, str(bundle / 'scripts/charlie_tools.py'), 'init-vault',
                              '--vault', str(dest), '--confirmed-path', str(dest)],
                             cwd=self.base, capture_output=True, encoding='utf-8')
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue((dest / 'CONTENT.md').exists())


if __name__ == '__main__':
    unittest.main()
