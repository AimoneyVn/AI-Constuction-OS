import unittest

from src.portable import local_connections


class OfflineTests(unittest.TestCase):
    def test_loopback_only(self):
        for host in ("localhost", "127.0.0.1", "::1"):
            local_connections("socket.connect", (None, (host, 8765)))
        for host in ("example.org", "192.0.2.1", "127.0.0.1.example.org"):
            for event, args in (("socket.getaddrinfo", (host, 80)),
                                ("socket.connect", (None, (host, 80))),
                                ("socket.sendto", (None, (host, 80)))):
                with self.assertRaises(PermissionError):
                    local_connections(event, args)
