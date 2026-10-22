"""No CUDA imports: execute production lock functions with deterministic worker doubles."""
import ast
from pathlib import Path
import threading
import types
import unittest
from genie3d_api.hardware_arbiter import HardwareArbiter

class LockOwnershipTests(unittest.TestCase):
    def test_real_job_constructor_accepts_single_and_unordered_photo_inputs(self):
        tree = ast.parse((Path(__file__).resolve().parents[1]/'genie3d_api/gen_runner.py').read_text(encoding='utf-8'))
        job_class = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'GenerationJob')
        constructor = next(node for node in job_class.body if isinstance(node, ast.FunctionDef) and node.name == '__init__')
        isolated = ast.ClassDef(name='GenerationJob', bases=[], keywords=[], body=[constructor], decorator_list=[])
        env = {'Optional': __import__('typing').Optional, 'threading': threading}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[isolated], type_ignores=[])), 'gen_runner.py', 'exec'), env)
        single = env['GenerationJob']('single', input_path='front.png')
        self.assertIsNone(single.photo_paths)
        photos = ['angle-a.png', 'angle-b.png']
        multi = env['GenerationJob']('multi', model_version='da3-base', photo_paths=photos)
        self.assertEqual(multi.photo_paths, photos)
        self.assertIsNone(multi.mask_paths)
        self.assertFalse(multi.done.is_set())

    def runtime(self):
        tree=ast.parse((Path(__file__).resolve().parents[1]/'genie3d_api/gen_runner.py').read_text(encoding='utf-8'))
        names={'is_busy','force_reset_hardware','release_hardware_lock','acquire_hardware_lock'}
        nodes=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in names]
        lock=HardwareArbiter();lock.acquire_exclusive('current')
        cancelled=[];unloaded=[]
        job=types.SimpleNamespace(request_cancel=lambda:cancelled.append(True))
        env={'Optional':__import__('typing').Optional,'arbiter':lock,'_hardware_lock':lock,'_current_active_job_id':'current',
             '_hardware_state_lock':threading.RLock(),
             '_active_worker_thread':types.SimpleNamespace(is_alive=lambda:True),'get_job':lambda _:job,
             'unload_pipeline':lambda:unloaded.append(True),'print':lambda *a,**kw:None}
        exec(compile(ast.Module(body=nodes,type_ignores=[]),'gen_runner.py','exec'),env)
        return env,cancelled,unloaded
    def test_reset_cancels_without_releasing_live_resources(self):
        env,cancelled,unloaded=self.runtime()
        result=env['force_reset_hardware']()
        self.assertTrue(result['busy']);self.assertEqual(cancelled,[True]);self.assertEqual(unloaded,[])
        self.assertTrue(env['_hardware_lock'].locked())
        self.assertTrue(env['is_busy']())
    def test_stale_job_cannot_unlock_successor(self):
        env,_,_=self.runtime()
        env['release_hardware_lock']('old')
        self.assertTrue(env['_hardware_lock'].locked())
        self.assertEqual(env['_current_active_job_id'],'current')
        env['release_hardware_lock']('current')
        self.assertFalse(env['_hardware_lock'].locked())
    def test_poll_does_not_steal_prestart_reservation(self):
        env,_,unloaded=self.runtime();env['_active_worker_thread']=None
        self.assertTrue(env['is_busy']())
        self.assertTrue(env['force_reset_hardware']()['busy'])
        self.assertTrue(env['_hardware_lock'].locked());self.assertEqual(unloaded,[])

    def test_concurrent_stale_reclamation_keeps_only_one_successor(self):
        from concurrent.futures import ThreadPoolExecutor
        env,_,_=self.runtime()
        env['_active_worker_thread']=types.SimpleNamespace(is_alive=lambda:False)
        with ThreadPoolExecutor(8) as pool:
            results=list(pool.map(lambda i:env['acquire_hardware_lock'](f'new-{i}'),range(8)))
        self.assertEqual(sum(results),1)
        self.assertEqual(len(env['arbiter'].reservations()),1)

if __name__=='__main__': unittest.main()
