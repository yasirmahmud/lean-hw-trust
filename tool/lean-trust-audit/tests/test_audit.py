"""Offline end-to-end tests. Run with: python -m unittest discover -s tests -v"""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import subprocess
import tempfile
import unittest

from lean_trust_audit import cli, engine

ROOT = Path(__file__).resolve().parents[1]


class LeanIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = Path(os.environ.get('LEAN_TRUST_AUDIT_TEST_TMPDIR', str(ROOT / '.validation')))
        scratch.mkdir(exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(prefix='unittest-', dir=str(scratch))
        cls.base = Path(cls.temp.name)
        cls.project = cls.base / 'fixture'
        shutil.copytree(str(ROOT / 'tests/fixture'), str(cls.project), ignore=shutil.ignore_patterns('.lake', 'lake-manifest.json'))
        cls.args = cli.parser().parse_args(['audit', str(cls.project), '--out', str(cls.base / 'audit'), '--jobs', '2'])
        compiler, env = engine.lean_environment(cls.project, [], 2)
        cls.kernel_project = cls.base / 'kernel-fixture'
        shutil.copytree(str(ROOT / 'tests/kernel-fixture'), str(cls.kernel_project))
        built = subprocess.run([str(Path(compiler).parent / 'lake'), 'build', 'Kernel'], cwd=str(cls.kernel_project), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, timeout=180)
        if built.returncode: raise AssertionError(built.stdout)
        proc = subprocess.run([str(Path(compiler).parent / 'lake'), 'build', 'Fixture'], cwd=str(cls.project), env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, timeout=180)
        if proc.returncode:
            raise AssertionError(proc.stdout)
        with contextlib.redirect_stdout(io.StringIO()):
            cls.summary = cli.audit(cls.args)
        cls.rows = {r['theorem'].split('.')[-1]: r for r in cls.summary['theorems']}

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_empty_documented_selection(self):
        args = cli.parser().parse_args(['audit', str(self.kernel_project),
            '--out', str(self.base / 'supplemental'), '--documented', '--jobs', '2'])
        with contextlib.redirect_stdout(io.StringIO()):
            summary = cli.audit(args)
        self.assertEqual(summary['documented_modules'], [])
        self.assertTrue(summary['theorems'])
        self.assertTrue(all(r['kind'] == 'supplemental' for r in summary['theorems']))

    def test_kernel(self):
        self.assertEqual(self.rows['kernelOnly']['profile'], 'C3')

    def test_sorry(self):
        self.assertEqual(self.rows['unfinished']['profile'], 'C0')
        self.assertIn('sorryAx', self.rows['unfinished']['axioms'])

    def test_proposition_axiom(self):
        self.assertEqual(self.rows['propAxiom']['profile'], 'C0')
        self.assertEqual(self.rows['propAxiom']['axiom_types']['Fixture.propClaim'], 'proposition')

    def test_uninterpreted_constant(self):
        self.assertEqual(self.rows['uninterpreted']['profile'], 'C3')
        self.assertEqual(self.rows['uninterpreted']['uninterpreted_constants'], ['Fixture.primitive'])

    def test_arbitrary_sort(self):
        self.assertEqual(self.rows['arbitrarySort']['profile'], 'C0')
        self.assertEqual(self.rows['arbitrarySort']['axiom_types']['Fixture.arbitrary'], 'arbitrary_sort')

    def test_native(self):
        self.assertEqual(self.rows['native']['profile'], 'C2')
        self.assertFalse(self.rows['native']['native_overrides'])

    def test_generated_ctor_idx_is_not_an_override(self):
        row = self.rows['nativeCtorIdx']
        self.assertEqual(row['profile'], 'C2')
        self.assertFalse(row['native_overrides'])

    def test_bitvector(self):
        self.assertEqual(self.rows['bitvector']['category'], 'bv_decide')
        self.assertEqual(self.rows['bitvector']['profile'], 'C2')

    def test_override_and_proved_override(self):
        row = dict(self.rows['nativeOverride'])
        self.assertEqual(row['profile'], 'C1')
        self.assertEqual(row['native_overrides'], ['Fixture.evaluated'])
        cli.apply_profiles([row], {}, self.summary['native_impl_findings'], ['Fixture.evaluated'])
        self.assertEqual(row['profile'], 'C2')

    def test_kernel_bypass(self):
        self.assertEqual(self.rows['skipped']['profile'], 'C0')
        self.assertEqual(self.rows['skippedDependent']['profile'], 'C0')

    def test_crosscheck_and_outputs(self):
        self.assertGreater(self.summary['crosschecks']['count'], 0)
        self.assertEqual(self.summary['crosschecks']['mismatches'], 0)
        for name in ('theorems.tsv', 'summary.json', 'summary.md', 'source_scan.json'):
            self.assertTrue((self.args.out / name).is_file())

    def test_policy(self):
        self.assertIn('Fixture.propAxiom', cli.policy(self.summary, 'C0', []))
        self.assertNotIn('Fixture.propAxiom', cli.policy(self.summary, 'C0', ['Fixture.propClaim']))
        self.assertIn('Fixture.unfinished', cli.policy(self.summary, 'C0', ['sorryAx']))
        self.assertIn('Fixture.nativeOverride', cli.policy(self.summary, 'C1', []))
        self.assertIn('Fixture.native', cli.policy(self.summary, 'C2', []))
        self.assertNotIn('Fixture.uninterpreted', cli.policy(self.summary, 'C0', []))

    def test_statement(self):
        args = cli.parser().parse_args(['statement', str(self.project), '--out', str(self.args.out), '--theorem', 'Fixture.kernelOnly', '--boundary', 'T', '--translator', 'example emitter', '--scope', 'functional behavior'])
        args.theorem = ['Fixture.kernelOnly']
        text = cli.statement(args)
        self.assertEqual(len(text.splitlines()), 5)
        self.assertIn('C3/T', text)
        self.assertIn('example emitter', text)
        args.format = 'tex'
        self.assertIn('\\textbf{Profile:}', cli.statement(args))

    def test_ci_command_and_required_replay(self):
        command = [sys.executable, '-m', 'lean_trust_audit', 'ci', str(self.kernel_project),
                   '--out', str(self.base / 'ci'), '--fail-on', 'C2', '--require-replay', '--self-test', '--jobs', '2']
        proc = subprocess.run(command, cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              universal_newlines=True, timeout=300)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        result = json.loads((self.base / 'ci/replay.json').read_text())
        self.assertTrue(cli.replay_ok(result))
        # The broad fixture must fail the default C0 policy.
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            status = cli.main(['ci', str(self.project), '--out', str(self.base / 'ci-negative'), '--jobs', '2'])
        self.assertEqual(status, 1)

    def test_replay_backends(self):
        args = cli.parser().parse_args(['replay', str(self.project), '--out', str(self.base / 'replay'), '--self-test', '--jobs', '2'])
        with contextlib.redirect_stdout(io.StringIO()):
            result = cli.replay(args)
        self.assertTrue(cli.replay_ok(result), json.dumps(result))
        self.assertTrue(result['self_test']['Good']['valid'])
        self.assertTrue(result['self_test']['Bad']['valid'])
        args.out = self.base / 'adapter'
        with contextlib.redirect_stdout(io.StringIO()):
            adapter = cli.replay(args, force_adapter=True)
        self.assertTrue(cli.replay_ok(adapter), json.dumps(adapter))
        self.assertEqual(adapter['backend'], 'adapter')


class InputTests(unittest.TestCase):
    def test_scanner_comments_and_strings(self):
        text = engine.strip_comments('/- sorry /- nested -/ -/\n"native_decide"\n-- axiom X\ntheorem ok : True := by trivial')
        self.assertNotIn('sorry', text)
        self.assertNotIn('native_decide', text)
        self.assertIn('theorem ok', text)

    def test_module_validation(self):
        for name in ('../X', 'X;false', 'X\\Y', ''):
            with self.assertRaises(ValueError):
                engine.clean_module(name)

    def test_resource_bounds(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                cli.parser().parse_args(['audit', '.', '--jobs', '17'])

    def test_tex_escaping(self):
        self.assertEqual(cli.tex_escape('a_b%'), r'a\_b\%')


if __name__ == '__main__':
    unittest.main()
