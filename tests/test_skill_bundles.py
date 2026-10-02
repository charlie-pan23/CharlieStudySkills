import re
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SkillBundleTests(unittest.TestCase):
    def test_all_skill_bundles_have_valid_frontmatter_and_local_references(self):
        expected = {
            'charlie-setup-vault',
            'charlie-setup-module',
            'charlie-update-module-files',
            'teach-me-charlie',
            'grill-me-charlie',
        }
        found = {p.name for p in (ROOT / 'skills').iterdir() if p.is_dir()}
        self.assertTrue(expected <= found)
        for name in expected:
            skill = ROOT / 'skills' / name
            text = (skill / 'SKILL.md').read_text(encoding='utf-8-sig')
            self.assertTrue(text.startswith('---\n'))
            header = text.split('---\n', 2)[1]
            self.assertRegex(header, r'(?m)^name: ' + re.escape(name) + r'\s*$')
            self.assertRegex(header, r'(?m)^description: .+')
            for relative in re.findall(r'\]\(([^)]+)\)', text):
                self.assertFalse(relative.startswith(('http:', 'https:', 'file:')))
                self.assertTrue((skill / relative).is_file(), (name, relative))

    def test_readme_lists_all_five_skill_entrypoints(self):
        readme = (ROOT / 'README.md').read_text(encoding='utf-8-sig')
        expected = (
            '$charlie-setup-vault',
            '$charlie-setup-module',
            '$charlie-update-module-files',
            '$teach-me-charlie',
            '$grill-me-charlie',
        )
        for name in expected:
            self.assertEqual(readme.count('`' + name + '`'), 1, name)
    def test_module_context_and_assignment_boundaries_are_documented(self):
        teach = (ROOT / 'skills/teach-me-charlie/SKILL.md').read_text(encoding='utf-8')
        grill = (ROOT / 'skills/grill-me-charlie/SKILL.md').read_text(encoding='utf-8')
        update = (ROOT / 'skills/charlie-update-module-files/SKILL.md').read_text(encoding='utf-8')
        for text in (teach, grill):
            self.assertIn('module code', text)
            self.assertIn('source scope', text)
            self.assertIn('Preserve', text)
        self.assertIn('preview-import', update)
        self.assertIn('Source status: not-provided', update)
        self.assertIn('do not create an Overview', update)

    def test_teach_and_grill_rules_keep_evidence_boundaries_explicit(self):
        teach = (ROOT / 'skills/teach-me-charlie/references/interaction-rules.md').read_text(encoding='utf-8')
        grill = (ROOT / 'skills/grill-me-charlie/references/interaction-rules.md').read_text(encoding='utf-8')
        for phrase in ('explicitly asks to save', '**Attempt**', 'not itself mastery evidence'):
            self.assertIn(phrase, teach)
        for phrase in ('Wait for the learner', 'hint-supported', 'Not tested', 'never rewrite the module lifecycle'):
            self.assertIn(phrase, grill)


if __name__ == '__main__':
    unittest.main()


