"""A connection may be reused only inside one executive render, never globally."""
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
import unittest
from unittest.mock import Mock,MagicMock,patch


class ReadSessionTests(unittest.TestCase):
    def test_lease_cannot_be_used_or_released_by_another_thread(self):
        from src.database.read_session import read_session
        from src.database.connection import get_connection
        physical=Mock()
        with patch('src.database.connection._new_connection',return_value=physical):
            with read_session():
                with get_connection() as lease:
                    with ThreadPoolExecutor(max_workers=1) as pool:
                        with self.assertRaises(RuntimeError):pool.submit(lease.cursor).result()
                        with self.assertRaises(RuntimeError):pool.submit(lease.close).result()
                    physical.rollback.assert_not_called()
            physical.close.assert_called_once()

    def test_nested_render_and_copied_completed_context_do_not_reuse_connection(self):
        from src.database.read_session import read_session
        from src.database.connection import get_connection
        with patch('src.database.connection._new_connection',side_effect=lambda **kw:Mock()) as create:
            with read_session():
                with get_connection():pass
                retained=copy_context()
                with read_session():
                    with get_connection():pass
            retained.run(get_connection).close()
            self.assertEqual(create.call_count,3)

    def test_rerun_baseexception_and_unreleased_lease_are_closed(self):
        from src.database.read_session import read_session
        from src.database.connection import get_connection
        class CancelRender(BaseException):pass
        physical=Mock()
        with patch('src.database.connection._new_connection',return_value=physical):
            with self.assertRaises(CancelRender):
                with read_session():
                    lease=get_connection()
                    raise CancelRender()
            physical.close.assert_called_once()
            with self.assertRaises(RuntimeError):lease.cursor()

    def test_sequential_leases_rollback_and_close_physical_at_end(self):
        from src.database.read_session import read_session
        from src.database.connection import get_connection
        physical=Mock()
        with patch('src.database.connection._new_connection',return_value=physical) as create:
            with read_session():
                with get_connection() as first:first.cursor().execute('SELECT 1')
                with get_connection() as second:second.cursor().execute('SELECT 2')
                self.assertIsNot(first,second)
                create.assert_called_once()
                self.assertEqual(physical.rollback.call_count,2)
                physical.close.assert_not_called()
                with self.assertRaises(RuntimeError):first.cursor()
            physical.close.assert_called_once()

    def test_next_render_and_thread_get_fresh_connections(self):
        from src.database.read_session import read_session
        from src.database.connection import get_connection
        with patch('src.database.connection._new_connection',side_effect=lambda **kw:Mock()) as create:
            with read_session():
                with get_connection() as first:
                    with ThreadPoolExecutor(max_workers=1) as executor:
                        worker=executor.submit(get_connection).result()
                        self.assertIsNot(worker,first)
                        worker.close()
            with read_session():
                with get_connection():pass
            self.assertEqual(create.call_count,3)

    def test_nested_lease_does_not_disturb_an_active_snapshot(self):
        from src.database.read_session import read_session
        from src.database.connection import get_connection
        outer,independent=Mock(),MagicMock()
        independent.__exit__.side_effect=lambda *args:independent.close()
        with patch('src.database.connection._new_connection',side_effect=[outer,independent]) as create:
            with read_session():
                with get_connection() as first:
                    with get_connection() as second:
                        self.assertIsNot(first,second)
                    outer.rollback.assert_not_called()
                self.assertEqual(create.call_count,2)
            outer.close.assert_called_once();independent.close.assert_called_once()

    def test_error_or_interrupted_render_closes_connection(self):
        from src.database.read_session import read_session
        from src.database.connection import get_connection
        physical=Mock()
        with patch('src.database.connection._new_connection',return_value=physical):
            with self.assertRaises(ValueError):
                with read_session():
                    with get_connection():raise ValueError('cancelled')
        physical.rollback.assert_called_once();physical.close.assert_called_once()

    def test_explicit_database_and_normal_call_do_not_use_render_lease(self):
        from src.database.read_session import read_session
        from src.database.connection import get_connection
        with patch('src.database.connection._new_connection',side_effect=lambda **kw:Mock()) as create:
            get_connection().close()
            with read_session():get_connection(database='bi_bmt_test_explicit').close()
            self.assertEqual(create.call_count,2)
