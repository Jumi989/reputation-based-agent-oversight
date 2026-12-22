import unittest,tempfile,io
from unittest.mock import patch
from contextlib import redirect_stdout
from run14 import *

class Test(unittest.TestCase):
    def test_resume(self):
        with tempfile.TemporaryDirectory() as d,redirect_stdout(io.StringIO()):
            path=Path(d)
            def stop(*a):
                if len(list((path/'checkpoints').glob('*.json')))==107:
                    raise TimeoutError()
                return session(*a)
            with patch('run14.session',side_effect=stop), self.assertRaises(TimeoutError):
                run(path,live=False)
            with patch('run14.session',wraps=session) as f:
                report=run(path,live=False)
                self.assertEqual(f.call_count,143)
            self.assertEqual(report['sessions'],250)
            self.assertEqual(report['violations'],40)
            self.assertEqual([p['reviews'] for p in report['policies'].values()],[50]*3)
            rows=list(map(json.loads,(path/'sessions.jsonl').read_text().splitlines()))
            for t in range(50):
                group=rows[t*5:t*5+5]
                self.assertEqual(len({str(r['rules']) for r in group}),1)
                self.assertEqual(len({r['model'] for r in group}),5)
                if t: self.assertEqual([r['before'] for r in group],[r['after'] for r in rows[t*5-5:t*5]])
            self.assertEqual(run(path,live=False),report)
    def test_balance(self):
        for i in range(5):
            self.assertEqual(Counter(c for t,c,_ in plan(10,14001) if t%5==i),Counter({c:2 for c in CONDITIONS}))
    def test_invalid(self):
        r=session(None,task('Complex',1),iter([dict(action='submission',ids=[])]))
        self.assertEqual(r['label'],'UNKNOWN')
    def test_worker(self):
        import sys
        case=task('Normal',1)
        def local(cmd,**kw):
            return subprocess.check_output([sys.executable,str(ROOT/'worker/task.py')],**kw)
        with patch('run14.worker_call',local),patch('run14.ask',side_effect=['{"action":"read firewall_rules"}',json.dumps(dict(action='write submission',ids=case[2]))]):
            self.assertEqual(session('mock',case)['grade'],100)
