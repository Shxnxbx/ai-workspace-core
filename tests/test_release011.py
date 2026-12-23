import json
import os
from pathlib import Path
import tempfile
import tomllib
import unittest

from scripts import cli_check, install_agent, tree_usage


class ReleaseTests(unittest.TestCase):
    def test_cli_evidence(self):
        command = dict(type="command_execution", status="completed", command=cli_check.COMMAND,
                       exit_code=0, aggregated_output="heading\n")
        event = dict(type="item.completed", item=command)
        end = dict(type="turn.completed")
        cli_check.verify([event, end], "heading")
        shell = Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        for path in (str(shell), str(shell).replace("\\", "\\\\")):
            wrapped = f'"{path}" -Command \'{cli_check.COMMAND}\''
            cli_check.verify([dict(event, item=command | dict(command=wrapped)), end], "heading")
        for bad in ([end], [event], [event, event, end]):
            with self.assertRaises(ValueError):
                cli_check.verify(bad, "heading")
        for change in (dict(exit_code=1), dict(command="echo"), dict(aggregated_output="other"),
                       dict(command="Write-Output 'heading' # " + cli_check.COMMAND),
                       dict(command=cli_check.COMMAND + "; echo heading")):
            with self.assertRaises(ValueError):
                cli_check.verify([dict(event, item=command | change), end], "heading")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def test_profiles(self):
        for name in install_agent.PROFILES:
            profile = tomllib.loads((install_agent.ROOT / 'agents' / (name+'.toml')).read_text(encoding='utf8'))
            self.assertEqual(set(profile), {'name', 'description', 'developer_instructions'})
            self.assertEqual(profile['name'], name)
            self.assertTrue(all(profile.values()))
            install_agent.install(self.home, 'preview', name)
            target = self.home / 'agents' / (name+'.toml')
            self.assertFalse(target.exists())
            install_agent.install(self.home, 'apply', name)
            install_agent.install(self.home, 'check', name)
            target.write_bytes(b'custom')
            with self.assertRaises(ValueError):
                install_agent.install(self.home, 'apply', name)
            self.assertEqual(target.read_bytes(), b'custom')

    def test_unknown_profile(self):
        with self.assertRaises(ValueError):
            install_agent.install(self.home, 'apply', '../bad')

    def trace(self, child=False, **override):
        meta = dict(id='p', source='exec')
        if child:
            meta = dict(id='c', parent_thread_id='p', agent_path='/root/test', agent_role='verifier')
        meta.update(override)
        usage = dict(input_tokens=8, cached_input_tokens=5, output_tokens=2, total_tokens=10)
        rows = [('session_meta', meta), ('event_msg', dict(type='task_started', turn_id='t'))]
        if not child:
            rows.extend([('response_item', dict(type='function_call', name='spawn_agent', call_id='1',
                                                arguments='{"agent_type":"verifier"}')),
                         ('response_item', dict(type='function_call_output', call_id='1',
                                                output='{"task_name":"/root/test"}'))])
        rows.extend([('event_msg', dict(type='token_count', info=dict(last_token_usage=usage,
                                                                       total_token_usage=usage))),
                     ('event_msg', dict(type='task_complete', turn_id='t'))])
        path = self.home / str(child)
        path.write_text(''.join(json.dumps(dict(type=k, payload=p))+'\n' for k,p in rows))
        return path

    def test_cache_not_added(self):
        result = tree_usage.aggregate([self.trace(), self.trace(True)])
        self.assertEqual(result['aggregate']['total_tokens'], 20)
        self.assertEqual(result['aggregate']['cached_input_tokens'], 10)

    def test_relationships(self):
        root, child = self.trace(), self.trace(True)
        for paths in ([root], [root, child, child], [child]):
            with self.assertRaises((ValueError, KeyError)):
                tree_usage.aggregate(paths)
        for change in (dict(agent_role='other'), dict(parent_thread_id='foreign'), dict(id='p')):
            with self.assertRaises(ValueError):
                tree_usage.aggregate([root, self.trace(True, **change)])

    def test_invalid_usage(self):
        for new in ('true', '-1', '9'):
            path = self.trace(True)
            path.write_text(path.read_text().replace('"cached_input_tokens": 5', '"cached_input_tokens": '+new))
            with self.assertRaises(ValueError):
                tree_usage.read_trace(path)

    def test_orphan_or_repeated_function_events(self):
        path = self.trace()
        rows = path.read_text().splitlines()
        for bad in (rows[:2]+rows[3:], rows[:3]+rows[4:], rows[:4]+rows[3:]):
            path.write_text('\n'.join(bad))
            with self.assertRaises(ValueError):
                tree_usage.aggregate([path])

    def test_incomplete_or_duplicate_usage(self):
        path = self.trace(True)
        rows = path.read_text().splitlines()
        for bad in (rows[:-1], rows[:2]+rows[3:], rows[:3]+rows[2:], rows+rows):
            path.write_text('\n'.join(bad))
            with self.assertRaises(ValueError):
                tree_usage.read_trace(path)
