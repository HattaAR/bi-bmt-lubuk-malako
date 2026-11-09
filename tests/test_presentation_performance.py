import ssl,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import pymysql


class PresentationPerformanceTests(unittest.TestCase):
    def test_asset_cache_is_versioned_and_refuses_private_paths(self):
        from src.ui.shared import assets
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/'example.css';path.write_text('first')
            with patch.object(assets,'ASSETS',root):
                self.assertEqual(assets.asset_text(path),'first')
                self.assertEqual(assets.asset_text(path),'first')
                path.write_text('new content')
                self.assertEqual(assets.asset_text(path),'new content')
                with self.assertRaises(ValueError):assets.asset_text(root.parent/'.env')

    def test_preferred_tls_policy_matches_driver_without_reloading_unused_roots(self):
        from src.database.connection import DashboardConnection
        reference=pymysql.connections.Connection(defer_connect=True)
        with patch('ssl.create_default_context',side_effect=AssertionError('Unused CA store reload')):
            first=DashboardConnection(defer_connect=True);second=DashboardConnection(defer_connect=True)
        self.assertTrue(first.ssl);self.assertFalse(first._ssl_required)
        self.assertIsNot(first.ctx,second.ctx)
        for field in ('protocol','minimum_version','maximum_version','options','verify_flags','verify_mode','check_hostname','post_handshake_auth','security_level'):
            self.assertEqual(getattr(first.ctx,field),getattr(reference.ctx,field),field)
        self.assertEqual(first.ctx.get_ciphers(),reference.ctx.get_ciphers())
        self.assertEqual(first.ctx.verify_mode,ssl.CERT_NONE)

    def test_explicit_tls_settings_still_use_driver_validation(self):
        from src.database.connection import DashboardConnection
        sentinel=object()
        connection=DashboardConnection(defer_connect=True)
        with patch.object(pymysql.connections.Connection,'_create_ssl_ctx',return_value=sentinel) as base:
            self.assertIs(connection._create_ssl_ctx({'ca':'synthetic.pem'}),sentinel)
            base.assert_called_once_with({'ca':'synthetic.pem'})
