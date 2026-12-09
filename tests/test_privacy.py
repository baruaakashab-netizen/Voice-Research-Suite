import unittest
from fastapi.testclient import TestClient
from app import app
from session_store import Workspaces

class PrivacyTests(unittest.TestCase):
    def test_browser_isolation(self):
        a, b = TestClient(app), TestClient(app)
        a.post('/demo').raise_for_status()
        self.assertEqual(len(a.get('/samples').json()), 30)
        self.assertEqual(b.get('/samples').json(), [])
        b.delete('/all').raise_for_status()
        self.assertEqual(len(a.get('/samples').json()), 30)
        self.assertEqual(a.get('/samples').headers['cache-control'], 'no-store')

    def test_cross_site_writes(self):
        c = TestClient(app)
        self.assertEqual(c.post('/demo', headers={'origin':'https://another.invalid'}).status_code, 403)

    def test_expiration_and_capacity(self):
        clock = [0]
        store = Workspaces(limit=1, ttl=10, clock=lambda: clock[0])
        key, state = store.acquire(None)
        clock[0] = 20
        with self.assertRaises(OverflowError): store.acquire(None)
        store.release(state)
        clock[0] = 31
        replacement, fresh = store.acquire(key)
        self.assertNotEqual(key, replacement)
        self.assertIsNot(state, fresh)
