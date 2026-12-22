# =============================================================================
# HYDRA-UMC-DETECTION-HEF - tests/test_bundle_signing_limits.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Limits and failures of the bundle reader, the helpers of the update journal and the key and signature readers. Deterministic, no network."""
from __future__ import annotations

import json
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path
from unittest import mock

from hydra_umc_detection_hef import bundle, signing
from hydra_umc_detection_hef.bundle import BundleError, _forget_kept_models, _journal_path, _read_bundle, _read_serial, _restore_models
from hydra_umc_detection_hef.registry import RegistryError


def _manifest(files: dict[str, bytes], **extra: object) -> bytes:
    body = {"format": 1, "files": {name: bundle._sha256(data) for name, data in files.items()}}
    body.update(extra)
    return json.dumps(body).encode("utf-8")


def _write_zip(path: Path, members: list[tuple[str, bytes]]) -> Path:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")    # zipfile warns about a repeated name; the test wants that archive on purpose
        with zipfile.ZipFile(path, "w") as archive:
            for name, data in members:
                archive.writestr(name, data)
    return path


class ReadBundleFailureTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        self.core = {"registry.json": b"{}", "registry.json.sig": b"00"}

    def _bundle(self, manifest: bytes, extra: list[tuple[str, bytes]] | None = None, name: str = "b.zip") -> Path:
        members = [("bundle.json", manifest)] + list(self.core.items()) + (extra or [])
        return _write_zip(self.dir / name, members)

    def _refused(self, path: Path, fragment: str, limit: int = 10_000) -> None:
        with self.assertRaises(BundleError) as caught:
            _read_bundle(path, limit)
        self.assertIn(fragment, str(caught.exception))

    def test_a_good_bundle_is_read(self) -> None:
        members, listed = _read_bundle(self._bundle(_manifest(self.core)), 10_000)
        self.assertEqual(set(members), set(self.core))
        self.assertEqual(set(listed), set(self.core))

    def test_a_file_that_is_not_a_zip_is_refused(self) -> None:
        path = self.dir / "junk.zip"
        path.write_bytes(b"this is not a zip")
        self._refused(path, "not a readable bundle")

    def test_a_missing_file_is_refused(self) -> None:
        self._refused(self.dir / "absent.zip", "not a readable bundle")

    def test_too_many_members_are_refused(self) -> None:
        path = self._bundle(_manifest(self.core))
        with mock.patch.object(bundle, "MAX_MEMBERS", 2):
            self._refused(path, "at most 2 members")

    def test_a_total_size_over_the_limit_is_refused_and_the_limit_itself_passes(self) -> None:
        path = self._bundle(_manifest(self.core))
        total = sum(len(d) for d in self.core.values()) + len(_manifest(self.core))
        self._refused(path, "more than", limit=total - 1)
        _read_bundle(path, total)

    def test_a_repeated_member_name_is_refused(self) -> None:
        path = _write_zip(self.dir / "dup.zip", [("bundle.json", b"{}"), ("registry.json", b"a"), ("registry.json", b"b")])
        self._refused(path, "repeats a member name")

    def test_member_names_that_could_escape_are_refused(self) -> None:
        for bad in ("../evil", "/abs", "models/../x", "models//x", "a\\b", "x" * 301, "models/./x"):
            path = self._bundle(_manifest(self.core), [(bad, b"x")], name="bad.zip")
            self._refused(path, "not allowed")

    def test_a_bundle_without_its_manifest_is_refused(self) -> None:
        path = _write_zip(self.dir / "nomanifest.zip", list(self.core.items()))
        self._refused(path, "no bundle.json")

    def test_a_manifest_that_is_not_json_is_refused(self) -> None:
        for raw in (b"{not json", b"\xff\xfe\x00"):
            self._refused(self._bundle(raw, name="m.zip"), "not valid JSON")

    def test_a_manifest_of_the_wrong_shape_is_refused(self) -> None:
        for raw in (b"[]", b'{"format": 2, "files": {}}', b'{"format": 1}', b'{"format": 1, "files": []}', b'"text"'):
            self._refused(self._bundle(raw, name="m.zip"), "must have format")

    def test_a_serial_that_is_not_a_whole_number_above_zero_is_refused(self) -> None:
        for serial in (0, -3, True, 1.5, "7", [1]):
            self._refused(self._bundle(_manifest(self.core, serial=serial), name="s.zip"), "serial of the bundle")

    def test_a_valid_serial_goes_to_the_details(self) -> None:
        details: dict[str, object] = {}
        _read_bundle(self._bundle(_manifest(self.core, serial=5)), 10_000, details)
        self.assertEqual(details["serial"], 5)
        self.assertIsNone(details["manifest_signature"])

    def test_a_member_the_manifest_does_not_list_is_refused(self) -> None:
        self._refused(self._bundle(_manifest(self.core), [("models/extra.hef", b"x")]), "differ at 'models/extra.hef'")

    def test_a_file_the_manifest_lists_but_the_zip_lacks_is_refused(self) -> None:
        listed = dict(self.core, **{"models/gone.hef": b"x"})
        self._refused(self._bundle(_manifest(listed)), "differ at 'models/gone.hef'")

    def test_a_member_that_does_not_match_its_checksum_is_refused(self) -> None:
        tampered = dict(self.core, **{"registry.json": b"{\"changed\": true}"})
        members = [("bundle.json", _manifest(self.core))] + list(tampered.items())
        self._refused(_write_zip(self.dir / "t.zip", members), "does not match the SHA-256")

    def test_a_bundle_without_the_registry_signature_is_refused(self) -> None:
        only_registry = {"registry.json": b"{}"}
        path = _write_zip(self.dir / "nosig.zip", [("bundle.json", _manifest(only_registry)), ("registry.json", b"{}")])
        self._refused(path, "has no registry.json.sig")


class UpdateJournalHelpersTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        self.registry = self.dir / "registry.json"

    def test_the_serial_file_is_read_or_ignored(self) -> None:
        serial = self.dir / "registry.json.serial"
        self.assertIsNone(_read_serial(serial))
        for text, expected in (("7\n", 7), (" 12 ", 12), ("0", None), ("-4", None), ("abc", None), ("", None)):
            serial.write_text(text, encoding="ascii")
            self.assertEqual(_read_serial(serial), expected, text)

    def test_the_serial_file_with_bytes_that_are_not_ascii_is_ignored(self) -> None:
        serial = self.dir / "registry.json.serial"
        serial.write_bytes(b"\xff\xfe")
        self.assertIsNone(_read_serial(serial))

    def test_no_journal_means_nothing_to_forget(self) -> None:
        _forget_kept_models(self.registry)
        self.assertFalse(_journal_path(self.registry).exists())

    def test_a_journal_that_cannot_be_read_is_dropped_and_the_copies_stay(self) -> None:
        kept = self.dir / "a.hef.prev"
        kept.write_bytes(b"old")
        for text in ("{broken", json.dumps({"models_dir": str(self.dir)}), json.dumps([1, 2]), json.dumps({"models_dir": str(self.dir), "overwritten": 5})):
            _journal_path(self.registry).write_text(text, encoding="utf-8")
            _forget_kept_models(self.registry)
            self.assertFalse(_journal_path(self.registry).exists(), text)
            self.assertTrue(kept.is_file(), text)

    def test_a_good_journal_removes_the_copies_it_names_and_only_those(self) -> None:
        (self.dir / "a.hef.prev").write_bytes(b"old")
        (self.dir / "b.hef.prev").write_bytes(b"other")
        _journal_path(self.registry).write_text(json.dumps({"models_dir": str(self.dir), "overwritten": ["a.hef", "missing.hef"]}), encoding="utf-8")
        _forget_kept_models(self.registry)
        self.assertFalse((self.dir / "a.hef.prev").exists())
        self.assertTrue((self.dir / "b.hef.prev").exists())
        self.assertFalse(_journal_path(self.registry).exists())

    def test_the_way_back_restores_only_the_files_that_kept_a_copy(self) -> None:
        (self.dir / "a.hef").write_bytes(b"new")
        (self.dir / "a.hef.prev").write_bytes(b"old")
        (self.dir / "b.hef").write_bytes(b"new-b")
        restored = _restore_models(self.dir, ["a.hef", "b.hef", "never.hef"])
        self.assertEqual(restored, ["a.hef"])
        self.assertEqual((self.dir / "a.hef").read_bytes(), b"old")
        self.assertFalse((self.dir / "a.hef.prev").exists())
        self.assertEqual((self.dir / "b.hef").read_bytes(), b"new-b")


class KeyAndSignatureReaderTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)

    def test_a_key_is_read_raw_or_as_hexadecimal(self) -> None:
        raw = self.dir / "raw.key"
        raw.write_bytes(bytes(range(32)))
        self.assertEqual(signing.read_key(raw), bytes(range(32)))
        hexa = self.dir / "hex.key"
        hexa.write_text(bytes(range(32)).hex() + "\n", encoding="ascii")
        self.assertEqual(signing.read_key(hexa), bytes(range(32)))

    def test_a_key_that_cannot_be_used_is_refused_without_printing_it(self) -> None:
        marker = "zz" * 32
        bad_hex = self.dir / "bad.key"
        bad_hex.write_text(marker, encoding="ascii")
        with self.assertRaises(RegistryError) as caught:
            signing.read_key(bad_hex)
        self.assertIn("not valid hexadecimal", str(caught.exception))
        self.assertNotIn(marker, str(caught.exception))
        short = self.dir / "short.key"
        short.write_text("ab" * 10, encoding="ascii")
        with self.assertRaises(RegistryError) as caught:
            signing.read_key(short)
        self.assertIn("must be 32 bytes", str(caught.exception))

    def test_a_missing_key_file_is_refused(self) -> None:
        with self.assertRaises(RegistryError) as caught:
            signing.read_key(self.dir / "absent.key")
        self.assertIn("could not read the key file", str(caught.exception))

    def test_a_signature_of_the_wrong_size_or_alphabet_is_refused(self) -> None:
        for text, fragment in (("ab" * 10, "must be 64 bytes"), ("not hex at all", "not valid hexadecimal"), ("", "must be 64 bytes")):
            with self.assertRaises(RegistryError) as caught:
                signing._decode_hex(text, 64, "signature of x")
            self.assertIn(fragment, str(caught.exception))

    def test_signing_without_the_optional_package_says_how_to_get_it(self) -> None:
        blocked = {"cryptography": None, "cryptography.exceptions": None, "cryptography.hazmat.primitives.asymmetric": None}
        with mock.patch.dict("sys.modules", blocked):
            with self.assertRaises(RegistryError) as caught:
                signing._ed25519()
        self.assertIn("pip install cryptography", str(caught.exception))

    def test_a_signature_checks_exactly_the_bytes_it_signed(self) -> None:
        try:
            import cryptography  # noqa: F401
        except ImportError:
            self.skipTest("the optional cryptography package is not installed")
        private, public = self.dir / "k.priv", self.dir / "k.pub"
        signing.generate_keypair(private, public)
        signature = signing.sign_bytes(b"manifest", private)
        signing.verify_bytes(b"manifest", signature, public, "bundle.json")
        with self.assertRaises(RegistryError) as caught:
            signing.verify_bytes(b"manifest!", signature, public, "bundle.json")
        self.assertIn("does not match its content", str(caught.exception))
        # Flip the last byte so the altered signature always differs from the real one.
        altered = signature[:-2] + format(int(signature[-2:], 16) ^ 0x01, "02x")
        self.assertNotEqual(altered, signature)
        with self.assertRaises(RegistryError):
            signing.verify_bytes(b"manifest", altered, public, "bundle.json")
        with self.assertRaises(RegistryError):
            signing.verify_bytes(b"manifest", "zz", public, "bundle.json")

    def test_a_key_pair_is_never_written_over_an_existing_file(self) -> None:
        try:
            import cryptography  # noqa: F401
        except ImportError:
            self.skipTest("the optional cryptography package is not installed")
        private, public = self.dir / "k.priv", self.dir / "k.pub"
        public.write_text("keep", encoding="ascii")
        with self.assertRaises(RegistryError):
            signing.generate_keypair(private, public)
        self.assertEqual(public.read_text(encoding="ascii"), "keep")
        self.assertFalse(private.exists())

    def test_a_registry_without_a_readable_signature_is_refused(self) -> None:
        key = self.dir / "k.pub"
        key.write_bytes(bytes(32))
        registry = self.dir / "registry.json"
        with self.assertRaises(RegistryError) as caught:
            signing.verify_registry_bytes(b"{}", registry, key)
        self.assertIn("no readable signature", str(caught.exception))

    def test_the_public_key_comes_from_the_flag_then_the_environment(self) -> None:
        with mock.patch.dict("os.environ", {signing.PUBLIC_KEY_ENV: "/from/env"}):
            self.assertEqual(signing.resolve_public_key("/flag"), Path("/flag"))
            self.assertEqual(signing.resolve_public_key(None), Path("/from/env"))
        with mock.patch.dict("os.environ", {signing.PUBLIC_KEY_ENV: "  "}):
            self.assertIsNone(signing.resolve_public_key(None))


if __name__ == "__main__":
    unittest.main()
