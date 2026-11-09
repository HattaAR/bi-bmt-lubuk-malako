"""TLS verification tests use ephemeral certificates and memory BIOs, no DB writes."""
import datetime as dt
import os
from pathlib import Path
import ssl
import tempfile
import unittest
from unittest.mock import patch

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from src.database import connection as db


def handshake(client_context, server_context, hostname):
    client_in, client_out, server_in, server_out = (ssl.MemoryBIO() for _ in range(4))
    client = client_context.wrap_bio(client_in, client_out, server_hostname=hostname)
    server = server_context.wrap_bio(server_in, server_out, server_side=True)
    complete = set()
    for _ in range(20):
        for name, endpoint in (('client', client), ('server', server)):
            if name in complete:
                continue
            try:
                endpoint.do_handshake()
                complete.add(name)
            except ssl.SSLWantReadError:
                pass
        for source, destination in ((client_out, server_in), (server_out, client_in)):
            if source.pending:
                destination.write(source.read())
        if len(complete) == 2:
            return client.version()
    raise AssertionError('TLS handshake did not finish')


class ConnectionTLSTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='bmt-tls-test-')
        cls.addClassCleanup(cls.temp.cleanup)
        root = Path(cls.temp.name)
        ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        server_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'Ephemeral test CA')])
        server_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'localhost')])

        def builder(subject, issuer, key):
            return (x509.CertificateBuilder().subject_name(subject).issuer_name(issuer)
                    .public_key(key.public_key()).serial_number(x509.random_serial_number())
                    .not_valid_before(dt.datetime(2020, 1, 1, tzinfo=dt.timezone.utc))
                    .not_valid_after(dt.datetime(2040, 1, 1, tzinfo=dt.timezone.utc)))

        ca = (builder(ca_name, ca_name, ca_key)
              .add_extension(x509.BasicConstraints(ca=True, path_length=0), True)
              .add_extension(x509.KeyUsage(True, False, False, False, False, True, True, False, False), True)
              .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), False)
              .sign(ca_key, hashes.SHA256()))
        server = (builder(server_name, ca_name, server_key)
                  .add_extension(x509.BasicConstraints(ca=False, path_length=None), True)
                  .add_extension(x509.SubjectAlternativeName([x509.DNSName('localhost')]), False)
                  .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), False)
                  .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), False)
                  .sign(ca_key, hashes.SHA256()))
        cls.ca = root / 'ca.pem'
        cls.ca.write_bytes(ca.public_bytes(serialization.Encoding.PEM))
        cert_path, key_path = root / 'server.pem', root / 'server-key.pem'
        cert_path.write_bytes(server.public_bytes(serialization.Encoding.PEM))
        key_path.write_bytes(server_key.private_bytes(serialization.Encoding.PEM,
                            serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        cls.server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        cls.server.load_cert_chain(cert_path, key_path)

    def configured(self):
        with patch.dict(os.environ, {'DB_SSL_CA': str(self.ca)}):
            return db._configured_tls_context()

    def test_configured_ca_requires_tls_and_validates_certificate_and_hostname(self):
        context = self.configured()
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)
        connection = db.DashboardConnection(ssl=context, defer_connect=True)
        self.assertIs(connection.ctx, context)
        self.assertTrue(connection._ssl_required)  # No plaintext fallback.
        self.assertIn(handshake(connection.ctx, self.server, 'localhost'), ('TLSv1.2', 'TLSv1.3'))

    def test_wrong_hostname_and_untrusted_certificate_are_rejected(self):
        with self.assertRaises(ssl.SSLCertVerificationError):
            handshake(self.configured(), self.server, 'wrong.invalid')
        untrusted = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        connection = db.DashboardConnection(ssl=untrusted, defer_connect=True)
        with self.assertRaises(ssl.SSLCertVerificationError):
            handshake(connection.ctx, self.server, 'localhost')

    def test_missing_configured_ca_fails_before_attempting_database_connection(self):
        with patch.dict(os.environ, {'DB_SSL_CA': str(self.ca.parent / 'missing.pem')}), \
             patch.object(db, 'DashboardConnection') as connect:
            with self.assertRaises(OSError):
                db.get_connection(database='bi_bmt_test_tls_unit')
            connect.assert_not_called()

    def test_connection_factory_passes_verified_context_without_changing_default(self):
        with patch.dict(os.environ, {'DB_SSL_CA': str(self.ca)}), \
             patch.object(db, 'DashboardConnection') as connect:
            db.get_connection(database='bi_bmt_test_tls_unit')
            context = connect.call_args.kwargs['ssl']
            self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
            self.assertTrue(context.check_hostname)
        with patch.dict(os.environ, {'DB_SSL_CA': ''}):
            self.assertIsNone(db._configured_tls_context())

    def test_unknown_driver_version_uses_driver_context_factory(self):
        with patch.object(db.pymysql, 'VERSION_STRING', 'future'), \
             patch.object(db.pymysql.connections.Connection, '_create_ssl_ctx', return_value=object()) as base:
            db.DashboardConnection(defer_connect=True)
            base.assert_called_once_with({})
