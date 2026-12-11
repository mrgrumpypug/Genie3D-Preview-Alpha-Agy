"""Behavioral tests for NotificationStore, ScheduleStore, ScheduleEngine, and HTTP routes."""
from __future__ import annotations

import tempfile
import time
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from genie3d_api.batch_scheduler import BatchScheduler
from genie3d_api.batch_store import BatchStore
from genie3d_api.hardware_arbiter import HardwareArbiter
from genie3d_api.notifications_routes import router as notifications_router
from genie3d_api.notifications_store import NotificationStore
from genie3d_api.schedule_engine import ONCE_MISSED_GRACE_SEC, ScheduleEngine
from genie3d_api.schedule_routes import router as schedule_router
from genie3d_api.schedule_store import ScheduleStore, compute_next_run_at


class NotificationStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / 'notifications.sqlite3'
        self.store = NotificationStore(self.db_path, max_items=5)

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def test_crud_dedupe_and_pruning(self):
        first = self.store.create(
            title='Batch ready',
            message='2 completed.',
            category='batch',
            severity='success',
            action_kind='open_batch',
            action_target='group-1',
            dedupe_key='batch:group-1',
        )
        dup = self.store.create(
            title='Batch ready',
            message='3 completed.',
            category='batch',
            severity='success',
            action_kind='open_batch',
            action_target='group-1',
            dedupe_key='batch:group-1',
        )
        self.assertEqual(first['id'], dup['id'])
        self.assertEqual(dup['message'], '3 completed.')
        self.assertEqual(self.store.unread_count(), 1)

        for index in range(6):
            self.store.create(title=f'Item {index}', category='system')

        listed = self.store.list(limit=20)
        self.assertEqual(listed['total'], 5)
        self.assertEqual(listed['unread_count'], 5)

        read_item = self.store.mark_read(listed['items'][0]['id'])
        self.assertTrue(read_item['read'])
        self.assertEqual(self.store.unread_count(), 4)

        all_res = self.store.mark_all_read()
        self.assertEqual(all_res['unread_count'], 0)
        self.assertEqual(all_res['updated'], 4)

        del_res = self.store.delete(listed['items'][1]['id'])
        self.assertTrue(del_res['deleted'])
        self.assertEqual(self.store.list()['total'], 4)

        self.store.clear()
        self.assertEqual(self.store.list()['total'], 0)

    def test_pubsub_and_close_sentinel(self):
        sub_id, q = self.store.subscribe()
        try:
            self.store.create(title='Ping', category='system')
            event = q.get(timeout=1)
            self.assertEqual(event['type'], 'notification')
            self.assertEqual(event['item']['title'], 'Ping')
            self.assertEqual(event['unread_count'], 1)
            self.store.close()
            self.assertIsNone(q.get(timeout=1))
        finally:
            self.store.unsubscribe(sub_id)


class ScheduleStoreAndEngineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = ScheduleStore(self.root / 'schedules.sqlite3')
        self.notifications = NotificationStore(self.root / 'notifications.sqlite3')
        self.batch_store = BatchStore(self.root / 'Groups')
        self.scheduler = BatchScheduler(
            self.batch_store,
            execute=lambda *_: {'phase': 'full'},
            snapshot=lambda: {'ram_free_mb': 64000, 'devices': [{'id': '0', 'free_mb': 32000, 'total_mb': 32000, 'name': 'fixture'}]},
            hardware=HardwareArbiter(),
            background=False,
            cleanup=lambda: None,
            validate=lambda _: None,
        )
        self.now = 1_800_000_000.0

    def tearDown(self):
        self.scheduler.close()
        self.notifications.close()
        self.temp.cleanup()

    def _notify(self, **kwargs):
        return self.notifications.create(**kwargs)

    def test_compute_next_run_at_daily_and_weekly(self):
        local_tz = datetime.now().astimezone().tzinfo
        base = datetime(2026, 12, 7, 10, 0, tzinfo=local_tz).timestamp()  # Monday
        same_day = compute_next_run_at(recurrence='daily', time_of_day='14:30', now=base)
        self.assertEqual(datetime.fromtimestamp(same_day, tz=local_tz).day, 7)
        next_day = compute_next_run_at(recurrence='daily', time_of_day='09:15', now=base)
        self.assertEqual(datetime.fromtimestamp(next_day, tz=local_tz).day, 8)

        # Weekly on Wed (2) and Fri (4) at 08:00 from Mon 10:00 -> Wed Dec 9
        weekly = compute_next_run_at(recurrence='weekly', time_of_day='08:00', days_of_week=[2, 4], now=base)
        weekly_dt = datetime.fromtimestamp(weekly, tz=local_tz)
        self.assertEqual(weekly_dt.weekday(), 2)
        self.assertEqual(weekly_dt.day, 9)

    def test_prompt_batch_dispatch_and_completion_sync(self):
        engine = ScheduleEngine(
            self.store,
            batch_manager_getter=lambda: self.scheduler,
            notify=self._notify,
            background=False,
            clock=lambda: self.now,
        )
        sched = self.store.create(
            name='Nightly owls',
            kind='prompt_batch',
            recurrence='once',
            run_at=self.now + 60,
            payload={
                'prompts': [{'prompt': 'A stylized owl', 'count': 2}],
                'settings': {'steps': 20, 'guidance': 6.0, 'octree_res': 256, 'generate_texture': False, 'cadfit': False, 'surface_finish': False, 'surface_finish_options': {}, 'concept_model': 'flux2-klein-4b'},
                'mode': 'tandem',
                'workers': 1,
                'stop_after_concepts': False,
            },
            now=self.now,
        )
        # Reopen store from disk to verify persistence
        reopened = ScheduleStore(self.root / 'schedules.sqlite3')
        self.assertEqual(len(reopened.list()), 1)

        # Not due yet
        self.assertEqual(engine.tick(self.now + 30), [])

        # Due now -> creates batch group and starts it
        dispatched = engine.tick(self.now + 65)
        self.assertEqual(len(dispatched), 1)
        group_id = dispatched[0]['group_id']
        self.assertIsNotNone(group_id)
        updated = self.store.get(sched['id'])
        self.assertEqual(updated['status'], 'RUNNING')
        self.assertFalse(updated['enabled'])
        self.assertIsNone(updated['next_run_at'])
        self.assertEqual(self.store.list_runs(sched['id'])[0]['status'], 'STARTED')

        # Notification emitted
        notes = self.notifications.list()['items']
        self.assertTrue(any(n['category'] == 'schedule' and n['action_target'] == group_id for n in notes))

        # Drain fake batch scheduler -> syncs schedule to COMPLETED
        for _ in range(50):
            self.scheduler.tick()
            if self.batch_store.summary(group_id)['status'] == 'COMPLETED':
                break
            time.sleep(0.005)
        engine.tick(self.now + 70)
        self.assertEqual(self.store.get(sched['id'])['status'], 'COMPLETED')

    def test_batch_group_dispatch_and_run_now(self):
        group = self.batch_store.create(
            'Robot pack',
            'prompts',
            {'steps': 20, 'guidance': 6.0, 'octree_res': 256, 'generate_texture': False, 'cadfit': False, 'surface_finish': False, 'surface_finish_options': {}, 'concept_model': 'flux2-klein-4b'},
            'tandem',
            1,
            False,
        )
        self.batch_store.add_prompts(group['id'], [('A tiny robot', 1)])
        sched = self.store.create(
            name='Daily robot',
            kind='batch_group',
            recurrence='daily',
            time_of_day='03:00',
            payload={'group_id': group['id'], 'group_action': 'start'},
            now=self.now,
        )
        engine = ScheduleEngine(
            self.store,
            batch_manager_getter=lambda: self.scheduler,
            notify=self._notify,
            background=False,
            clock=lambda: self.now,
        )
        res = engine.run_now(sched['id'], now=self.now)
        self.assertEqual(res['group_id'], group['id'])
        self.assertEqual(self.store.get(sched['id'])['status'], 'RUNNING')
        self.assertIsNotNone(self.store.get(sched['id'])['next_run_at'])

    def test_startup_recovery_missed_and_grace(self):
        missed_once = self.store.create(
            name='Old once',
            kind='prompt_batch',
            recurrence='once',
            run_at=self.now + 10,
            payload={'prompts': [{'prompt': 'A', 'count': 1}], 'settings': {}},
            now=self.now,
        )
        grace_once = self.store.create(
            name='Grace once',
            kind='prompt_batch',
            recurrence='once',
            run_at=self.now + 1000,
            payload={'prompts': [{'prompt': 'B', 'count': 1}], 'settings': {}},
            now=self.now,
        )
        engine = ScheduleEngine(
            self.store,
            batch_manager_getter=lambda: self.scheduler,
            notify=self._notify,
            background=False,
        )
        # Advance clock past grace window for missed_once, within grace for grace_once
        boot_now = self.now + 10 + ONCE_MISSED_GRACE_SEC + 60
        engine.recover_startup(now=boot_now)
        self.assertEqual(self.store.get(missed_once['id'])['status'], 'MISSED')
        self.assertFalse(self.store.get(missed_once['id'])['enabled'])
        self.assertEqual(self.store.get(grace_once['id'])['status'], 'SCHEDULED')
        self.assertTrue(self.store.get(grace_once['id'])['enabled'])

        notes = self.notifications.list()['items']
        self.assertTrue(any(n['severity'] == 'warning' and n['action_target'] == missed_once['id'] for n in notes))


class HttpRoutesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.notif_store = NotificationStore(self.root / 'notifications.sqlite3')
        self.sched_store = ScheduleStore(self.root / 'schedules.sqlite3')
        self.batch_store = BatchStore(self.root / 'Groups')
        self.scheduler = BatchScheduler(
            self.batch_store,
            execute=lambda *_: {'phase': 'full'},
            snapshot=lambda: {'ram_free_mb': 64000, 'devices': [{'id': '0', 'free_mb': 32000, 'total_mb': 32000, 'name': 'fixture'}]},
            hardware=HardwareArbiter(),
            background=False,
            cleanup=lambda: None,
            validate=lambda _: None,
        )
        self.engine = ScheduleEngine(
            self.sched_store,
            batch_manager_getter=lambda: self.scheduler,
            notify=lambda **kw: self.notif_store.create(**kw),
            background=False,
        )
        app = FastAPI()
        app.include_router(notifications_router)
        app.include_router(schedule_router)
        self.client = TestClient(app)

    def tearDown(self):
        self.engine.close()
        self.scheduler.close()
        self.notif_store.close()
        self.temp.cleanup()

    def test_notifications_http_flow(self):
        with patch('genie3d_api.notifications_routes.get_notification_store', return_value=self.notif_store):
            res = self.client.post('/notifications', json={'title': 'Hello', 'message': 'World', 'severity': 'info'})
            self.assertEqual(res.status_code, 201)
            nid = res.json()['id']

            listed = self.client.get('/notifications').json()
            self.assertEqual(listed['unread_count'], 1)
            self.assertEqual(listed['items'][0]['id'], nid)

            self.assertEqual(self.client.post(f'/notifications/{nid}/read').status_code, 200)
            self.assertEqual(self.client.get('/notifications').json()['unread_count'], 0)
            self.assertEqual(self.client.post('/notifications/missing/read').status_code, 404)
            self.assertEqual(self.client.delete(f'/notifications/{nid}').status_code, 200)
            self.assertEqual(self.client.delete('/notifications').status_code, 200)

    def test_schedules_http_flow(self):
        with (
            patch('genie3d_api.schedule_routes.get_schedule_engine', return_value=self.engine),
            patch('genie3d_api.schedule_routes.get_manager', return_value=self.scheduler),
        ):
            # Reject past once timestamp
            bad = self.client.post(
                '/schedules',
                json={
                    'kind': 'prompt_batch',
                    'recurrence': 'once',
                    'run_at': time.time() - 120,
                    'prompts': [{'prompt': 'A castle', 'count': 1}],
                },
            )
            self.assertEqual(bad.status_code, 422)

            # Create valid schedule
            created = self.client.post(
                '/schedules',
                json={
                    'kind': 'prompt_batch',
                    'recurrence': 'once',
                    'run_at': time.time() + 3600,
                    'prompts': [{'prompt': 'A stylized fox', 'count': 2}],
                },
            )
            self.assertEqual(created.status_code, 201)
            sid = created.json()['id']
            self.assertEqual(created.json()['name'], 'A stylized fox')

            listed = self.client.get('/schedules').json()
            self.assertEqual(listed['active_count'], 1)

            toggled = self.client.post(f'/schedules/{sid}/toggle', json={'enabled': False})
            self.assertEqual(toggled.status_code, 200)
            self.assertFalse(toggled.json()['enabled'])

            patched = self.client.patch(f'/schedules/{sid}', json={'name': 'Foxes', 'enabled': True})
            self.assertEqual(patched.status_code, 200)
            self.assertEqual(patched.json()['name'], 'Foxes')

            run_now = self.client.post(f'/schedules/{sid}/run-now')
            self.assertEqual(run_now.status_code, 200)
            self.assertIsNotNone(run_now.json()['group_id'])

            # Running schedule cannot be edited
            conflict = self.client.patch(f'/schedules/{sid}', json={'name': 'New'})
            self.assertEqual(conflict.status_code, 409)

            self.assertEqual(self.client.delete(f'/schedules/{sid}').status_code, 200)
            self.assertEqual(self.client.get(f'/schedules/{sid}').status_code, 404)


if __name__ == '__main__':
    unittest.main()
