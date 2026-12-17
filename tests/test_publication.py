from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
import importlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from latest import Pipe


class PublicationTests(TestCase):
    def test_all_bundled_configs_find_sources(self):
        for path in (ROOT / 'latest').glob('config*.json'):
            with self.subTest(config=path.name):
                selected = Pipe.select_source_files(ROOT / 'latest', json.loads(path.read_text()))
                self.assertTrue(selected)

    def test_config_check_needs_no_key_or_api(self):
        result = subprocess.run([sys.executable, str(ROOT / 'latest/Pipe.py'), '--check-config'],
                                cwd=ROOT.parent, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('source', result.stdout.lower())

    def test_environment_key(self):
        with patch.dict('os.environ', {'OPENROUTER_API_KEY': 'test-local-key'}):
            self.assertEqual(Pipe.load_key(Path('does-not-exist')), 'test-local-key')

    def test_explicit_context_does_not_ingest_other_files(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'guide.md').write_text('Guide')
            (root / 'private.txt').write_text('Do not send')
            files = Pipe.gather_context_files(root, {'context_include_paths': ['guide.md'], 'context_extensions': ['.md', '.txt']})
            self.assertEqual(files, [root / 'guide.md'])

    def test_native_docker_command_handles_spaces_without_shell(self):
        command = Pipe.build_validation_command(ROOT / 'space directory', 'input name.prm', 'image', backend='docker')
        self.assertEqual(command[0], 'docker')
        self.assertEqual(command[-2:], ['aspect', 'input name.prm'])
        self.assertIn('/workspace', command)
        self.assertNotIn('bash', command)

    def test_timeout_with_partial_bytes_is_reported(self):
        timeout = subprocess.TimeoutExpired(['docker'], 1, output=b'partial stdout', stderr=b'partial stderr')
        with patch.object(Pipe.subprocess, 'run', side_effect=timeout):
            result = Pipe.validate_with_aspect(ROOT, 'input.prm', 1, 'image', 1)
        self.assertFalse(result.success)
        self.assertIsNone(result.returncode)
        self.assertEqual(result.stdout, 'partial stdout')
        self.assertIn('timed out', result.stderr)

    def test_timeout_removes_named_container(self):
        timeout = subprocess.TimeoutExpired(['docker'], 1)
        with patch.object(Pipe.subprocess, 'run', side_effect=[timeout, subprocess.CompletedProcess([], 0, '', '')]) as run:
            result = Pipe.validate_with_aspect(ROOT, 'input.prm', 1, 'image', 1, backend='docker')
        self.assertFalse(result.success)
        self.assertEqual(run.call_count, 2)
        command = run.call_args_list[0].args[0]
        name = command[command.index('--name') + 1]
        self.assertEqual(run.call_args_list[1].args[0], ['docker', 'rm', '-f', name])

    def test_metrics_import_without_external_workspace(self):
        metrics = importlib.import_module('latest.comprehensive_metrics.metrics')
        example = ROOT / 'examples/annulus'
        row = metrics.regenerated_prm_metrics(example / 'source.prm', example / 'regenerated.prm')
        self.assertIsNone(row['baseline_prm_parse_error'])
        self.assertIsNone(row['physics_baseline_error'])
        self.assertIsInstance(row['physics_baseline_pps'], float)

    def test_metrics_resolve_run_relative_files_and_catalog(self):
        evaluate = importlib.import_module('latest.comprehensive_metrics.evaluate_pipe_run')
        example = ROOT / 'examples/annulus'
        with TemporaryDirectory() as temp:
            run = Path(temp)
            for name in ['source.prm', 'regenerated.prm', 'reverse_prompt.txt']:
                (run / name).write_bytes((example / name).read_bytes())
            (run / 'summary.json').write_text(json.dumps([{
                'source_file': 'source.prm', 'reverse_prompt_file': 'reverse_prompt.txt',
                'regenerated_prm_file': 'regenerated.prm', 'model': 'saved-qwen',
            }]))
            rows = evaluate.evaluate_run(run)
            self.assertEqual(len(rows), 1)
            self.assertGreater(rows[0]['structural_retention'], 0.9)
            result = subprocess.run([sys.executable, str(ROOT / 'latest/comprehensive_metrics/evaluate_pipe_run.py'), '--run-dir', str(run)],
                                    cwd=ROOT.parent, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads((run / 'comprehensive_aggregate.json').read_text())['rows'], 1)
            self.assertTrue((run / 'comprehensive_summary.csv').is_file())
        metadata = evaluate.find_metadata(ROOT / 'source_prm_dataset/files/2d_annulus_visualization__2d_annulus_example.prm', evaluate.build_source_index())
        self.assertEqual(metadata['prompt_id'], 'SRC001')

    def test_each_metrics_cli_help(self):
        for name in ['evaluate_pipe_run', 'evaluate_run', 'run_evaluate']:
            with self.subTest(name=name):
                result = subprocess.run([sys.executable, '-m', f'latest.comprehensive_metrics.{name}', '--help'],
                                        cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_direct_metrics_scripts(self):
        for name in ['evaluate_pipe_run', 'evaluate_run', 'run_evaluate']:
            with self.subTest(name=name):
                result = subprocess.run([sys.executable, str(ROOT / f'latest/comprehensive_metrics/{name}.py'), '--help'],
                                        cwd=ROOT.parent, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_simulation_statistics_keep_initial_numeric_row(self):
        metrics = importlib.import_module('latest.comprehensive_metrics.run_metrics')
        result = metrics._read_statistics(ROOT / 'examples/annulus/expected/source/statistics')
        self.assertEqual(len(result['rows']), 1)
        self.assertIn('RMS velocity (m/year)', result['series'])
        self.assertAlmostEqual(result['series']['RMS velocity (m/year)'][0], 4.04338862e-4)
        self.assertIn('rms_velocity', metrics._canonicalize_stats(result))

    def test_legacy_simulation_timeout_keeps_partial_logs(self):
        metrics = importlib.import_module('latest.comprehensive_metrics.run_metrics')
        timeout = subprocess.TimeoutExpired(['aspect'], 1, output=b'partial', stderr=b'stopped')
        with TemporaryDirectory() as temp, patch.object(metrics.subprocess, 'run', side_effect=timeout):
            case = Path(temp)
            result = metrics.run_aspect_case('aspect', ROOT / 'examples/annulus/source.prm', case, 1)
            self.assertTrue(result['timed_out'])
            self.assertEqual((case / 'stdout.txt').read_text(), 'partial')

    def test_pipeline_writes_outputs_and_resumes_without_new_requests(self):
        with TemporaryDirectory() as temp:
            base = Path(temp)
            config = json.loads((ROOT / 'latest/config.one_file_annulus.json').read_text())
            config.update(models=['offline-test'], output_dir=str(base), run_name='resume-test',
                          request_delay_seconds=0)
            config_path = base / 'config.json'
            config_path.write_text(json.dumps(config))
            validation = Pipe.ValidationResult(True, 1, 0, 'ok', '', ['test'])
            with patch.dict('os.environ', {'OPENROUTER_API_KEY': 'offline-test-key'}), \
                 patch.object(sys, 'argv', ['Pipe.py', '--config', str(config_path)]), \
                 patch.object(Pipe.OpenRouterClient, 'complete', side_effect=['reverse description', 'set Dimension = 2']) as complete, \
                 patch.object(Pipe, 'validate_with_aspect', return_value=validation) as validate:
                self.assertEqual(Pipe.main(), 0)
                self.assertEqual(Pipe.main(), 0)
                self.assertEqual(complete.call_count, 2)
                self.assertEqual(validate.call_count, 1)
                self.assertIn('Important source-aligned reference file:', complete.call_args_list[1].args[2])
            run = base / 'resume-test'
            rows = json.loads((run / 'summary.json').read_text())
            self.assertEqual(len(rows), 1)
            self.assertTrue(rows[0]['parse_valid'])
            self.assertTrue(Path(rows[0]['regenerated_prm_file']).is_file())


if __name__ == '__main__':
    main()
