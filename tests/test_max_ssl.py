import ssl
import unittest

from max_api import _ssl_context


class SslContextTests(unittest.TestCase):
    def test_ssl_context_loads(self):
        ctx = _ssl_context()
        self.assertIsInstance(ctx, ssl.SSLContext)
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)
