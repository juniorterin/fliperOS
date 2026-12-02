"""The cabinet's online identity in the cloud backup (fliperos-setup/gui/
feident.py): the secret sealed with a 6-digit PIN (scrypt + AES-256-GCM) in
online.fpo, and brought back on a reinstalled cabinet; then the server knows
it again (the same NICK#tag).

    docker run --rm -v "$PWD:/w" -w /w/server/matchmaker python:3.12-slim \\
        sh -c "pip install -q -r requirements.txt && python -m unittest discover -s tests -v"
"""
import json
import os
import stat
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
GUI = os.path.abspath(os.path.join(HERE, "..", "..", "..", "fliperos-setup", "gui"))
sys.path.insert(0, GUI)

import feident  # noqa: E402
import feonline  # noqa: E402
from matchmaker import identity  # noqa: E402

FAST = {"n": 2 ** 10, "r": 8, "p": 1}       # (the real one is 2**17: 128 MiB a try)


class IdentTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.key = os.path.join(self.dir, "online.key")
        self.secret = feonline.load_secret(self.key)

    def test_the_pin_seals_the_secret_and_only_it_opens_it(self):
        self.assertTrue(feident.available())
        data = feident.seal(self.secret, "482913", FAST)
        self.assertNotIn(self.secret, json.dumps(data))
        self.assertEqual(feident.unseal(data, "482913"), self.secret)
        with self.assertRaises(feident.WrongPin):
            feident.unseal(data, "482914")
        for bad in ("12345", "1234567", "12a456", 123456):
            with self.assertRaises(ValueError):
                feident.seal(self.secret, bad, FAST)
        with self.assertRaises(ValueError):
            feident.unseal({"v": 9}, "482913")
        with self.assertRaises(ValueError):
            feident.unseal({"v": 1, "kdf": "x"}, "482913")
        # Each seal is new (salt and nonce): the same PIN twice is not the same file.
        self.assertNotEqual(feident.seal(self.secret, "482913", FAST)["secret"], data["secret"])
        self.assertEqual(feident.SCRYPT, {"n": 2 ** 17, "r": 8, "p": 1})

    def test_a_reinstalled_cabinet_gets_its_identity_back_with_the_pin(self):
        self.assertFalse(feident.has_pin(self.key))
        feident.save(self.secret, "482913", self.key, FAST)
        fpo = feident.fpo_path(self.key)
        self.assertEqual(os.path.dirname(fpo), self.dir)
        self.assertEqual(stat.S_IMODE(os.stat(fpo).st_mode), 0o600)
        self.assertFalse(feident.pending_restore(self.key))           # the secret is here
        os.unlink(self.key)                                           # (the cloud brought only the .fpo)
        self.assertTrue(feident.pending_restore(self.key))
        with self.assertRaises(feident.WrongPin):
            feident.restore("000000", self.key)
        self.assertFalse(os.path.exists(self.key))
        self.assertEqual(feident.restore("482913", self.key), self.secret)
        self.assertEqual(feonline.load_secret(self.key, create=False), self.secret)
        self.assertEqual(stat.S_IMODE(os.stat(self.key).st_mode), 0o600)
        # The server sees the same key: the same identity (its hash, the tag).
        self.assertEqual(identity.key_hash(self.secret), identity.key_hash(feonline.load_secret(self.key)))

    def test_no_file_no_restore(self):
        self.assertIsNone(feident.load(self.key))
        os.unlink(self.key)
        self.assertFalse(feident.pending_restore(self.key))
        with open(feident.fpo_path(self.key), "w") as f:
            f.write("not json")
        self.assertFalse(feident.pending_restore(self.key))


if __name__ == "__main__":
    unittest.main()
