# =============================================================================
# HYDRA-UMC-DETECTION-HEF - src/hydra_umc_detection_hef/api.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Plain JSON/HTTP surface (stdlib http.server) - same convention as this
family's other api.py files. Registry and models directory are configured
ONCE at server startup (`--registry`/`--models-dir`), unlike the CLI's own
`registry validate/latest/load` subcommands, which each take their own
`--registry` path per invocation - a real deployed registry server has one
registry to serve, not an arbitrary path chosen per request. The registry
file is re-read from disk on every request (same "always fresh, no cache
to go stale" reasoning as HYDRA-UMC-PRODUCTION-REPORTS' own api.py), since
this is real, occasionally-updated bookkeeping, not a hot path.
"""
from __future__ import annotations

import json
import threading
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .health_route import HealthRouteMixin
from .service_metrics import MetricsHandlerMixin
from .access import authorized, bind_problem, reject
from .compatibility import model_identity, safe_load
from .loaded import LoadedModels, ReportError
from .settings_file import RuntimeSettings
from .registry import AmbiguousModelError, ChecksumCache, RegistryError, duplicate_versions, find_latest, load_registry
from .host_guard import HostGuardMixin


def _write_json(handler: BaseHTTPRequestHandler, status: int, payload: object) -> None:
    def default(o: object) -> object:
        if hasattr(o, "__dataclass_fields__"):
            return asdict(o)  # type: ignore[call-overload]
        if hasattr(o, "value"):  # enum
            return o.value
        return str(o)
    body = json.dumps(payload, default=default).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def _write_error(handler: BaseHTTPRequestHandler, status: int, message: str) -> None:
    _write_json(handler, status, {"error": message})


def _query_params(handler: BaseHTTPRequestHandler) -> dict[str, str]:
    parsed = urlparse(handler.path)
    values = parse_qs(parsed.query, keep_blank_values=True)
    repeated = sorted(key for key, value in values.items() if len(value) != 1)
    if repeated:
        raise ValueError(f"query parameters must occur exactly once: {repeated}")
    return {key: value[0] for key, value in values.items()}


# largest body of POST /models/loaded (a node name and the identity of one model)
REPORT_BODY_BYTES = 2048


def _reject_constant(name: str) -> float:
    raise ValueError(f"{name} is not a valid JSON number")


class Handler(HostGuardMixin, HealthRouteMixin, MetricsHandlerMixin, BaseHTTPRequestHandler):
    server: "RegistryServer"
    metrics_service = "hydra-umc-detection-hef"

    # Seconds a client may stay silent on its connection before the server
    # drops it, so a client that connects and sends nothing cannot hold a
    # handler thread forever. Socket I/O only; never the time a request takes.
    timeout = 15.0

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass  # quiet by default, same reasoning as this family's other api.py files

    def _load_registry(self):
        try:
            return load_registry(self.server.registry_path, self.server.public_key_file, self.server.require_io_contract), None
        except RegistryError as e:
            _write_error(self, 502, f"could not read registry: {e}")
            return None, "handled"

    def do_GET(self) -> None:  # noqa: N802
        if self.serve_health(self.server.token):
            return
        if not authorized(self, self.server.token, self.server.identity_key) and self.server.identity_key is not None:
            reject(self)  # with the identity of HYDRA-UMC-SERVER on, nothing is open, /stats and /metrics included
            return
        if self.serve_metrics():
            return
        path = urlparse(self.path).path
        try:
            params = _query_params(self)
        except ValueError as error:
            _write_error(self, 400, str(error))
            return

        if path == "/registry":
            self._handle_list()
        elif path == "/registry/latest":
            self._handle_latest(params)
        elif path == "/registry/load":
            self._handle_load(params)
        elif path == "/models/loaded" and self.server.reports() is not None:
            self._handle_loaded_list()
        elif path == "/stats":
            # File names only unless the server was started with --stats-full-paths: absolute paths tell a caller
            # where the host keeps its models.
            shown = (lambda p: str(p)) if self.server.show_paths else (lambda p: p.name or str(p))
            _write_json(self, 200, {
                "registry": shown(self.server.registry_path),
                "modelsDir": shown(self.server.models_dir) if self.server.models_dir else None,
            })
        else:
            _write_error(self, 404, "not found")

    def _handle_list(self) -> None:
        entries, handled = self._load_registry()
        if handled:
            return
        dupes = duplicate_versions(entries)
        _write_json(self, 200, {
            "entries": [asdict(e) for e in entries],
            "duplicateVersions": [{"name": n, "version": v} for n, v in dupes],
        })

    def _handle_latest(self, params: dict[str, str]) -> None:
        if "name" not in params:
            _write_error(self, 400, "missing required param: name")
            return
        entries, handled = self._load_registry()
        if handled:
            return
        try:
            entry = find_latest(entries, params["name"], params.get("task"), params.get("version"), params.get("channel"))
        except AmbiguousModelError as e:
            _write_error(self, 409, str(e))
            return
        except RegistryError as e:
            _write_error(self, 400, str(e))
            return
        if entry is None:
            _write_error(self, 404, f"no model named {params['name']!r}")
            return
        _write_json(self, 200, asdict(entry))

    def _handle_load(self, params: dict[str, str]) -> None:
        missing = {"name", "target_arch"} - params.keys()
        if missing:
            _write_error(self, 400, f"missing required params: {sorted(missing)}")
            return
        if self.server.models_dir is None:
            _write_error(self, 503, "this server was not started with --models-dir, cannot safe-load")
            return
        entries, handled = self._load_registry()
        if handled:
            return
        try:
            entry = find_latest(entries, params["name"], params.get("task"), params.get("version"), params.get("channel"))
        except AmbiguousModelError as e:
            _write_error(self, 409, str(e))
            return
        except RegistryError as e:
            _write_error(self, 400, str(e))
            return
        if entry is None:
            _write_error(self, 404, f"no model named {params['name']!r}")
            return
        # verify_checksum (reached through safe_load) raises
        # RegistryError when a registry entry's own hef_path resolves
        # outside models_dir - a real, deliberate defense against a
        # corrupt/tampered registry, not a client input error. Left
        # uncaught, it would propagate straight out of this handler as an
        # unhandled exception instead of the same controlled error every
        # other registry-integrity failure in this file gets
        # (_load_registry()'s own 502, right above).
        try:
            result = safe_load(entry, self.server.models_dir, params["target_arch"],
                               require_io_contract=self.server.require_io_contract, min_accuracy_ratio=self.server.min_accuracy_ratio,
                               checksum_cache=self.server.checksum_cache)
        except RegistryError as e:
            _write_error(self, 502, f"could not safe-load model: {e}")
            return
        _write_json(self, 200, {
            "outcome": result.outcome.value,
            "isReady": result.is_ready,
            "detail": result.detail,
            "entry": asdict(result.entry),
            "identity": model_identity(result.entry),
        })

    def _handle_loaded_list(self) -> None:
        if not authorized(self, self.server.token, self.server.identity_key):
            reject(self)
            return
        loaded = self.server.reports()
        if loaded is None:  # the settings file turned the reports off between the routing and here
            _write_error(self, 404, "not found")
            return
        _write_json(self, 200, {"nodes": loaded.snapshot()})

    def do_POST(self) -> None:  # noqa: N802
        loaded = self.server.reports()
        if urlparse(self.path).path != "/models/loaded" or loaded is None:
            _write_error(self, 404, "not found")
            return
        if not authorized(self, self.server.token, self.server.identity_key):
            reject(self)
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= REPORT_BODY_BYTES:
                raise ValueError(f"the body must hold 1 to {REPORT_BODY_BYTES} bytes")
            body = json.loads(self.rfile.read(length), parse_constant=_reject_constant)
        except ValueError as error:
            _write_error(self, 400, str(error))
            return
        entries, handled = self._load_registry()
        if handled:
            return
        try:
            item = loaded.record(entries, body)
        except ReportError as error:
            _write_error(self, 400, str(error))
            return
        _write_json(self, 200, item)


class RegistryServer(ThreadingHTTPServer):
    health_open: bool = False  # GET /health answers only when the operator opens it (health_route.py)
    identity_key: bytes | None = None  # the signing key of HYDRA-UMC-SERVER, when the operator turned its identity on (server_identity.py)
    loaded: LoadedModels | None
    token: str
    _reports_lock: threading.Lock
    checksum_cache: ChecksumCache | None = None  # `serve --checksum-cache`: the hashes of model files that did not change (registry.py); None hashes the file on every load
    settings: RuntimeSettings | None = None  # the settings file that switches the reports while the service runs (settings_file.py)

    def reports(self) -> LoadedModels | None:
        """The store of loaded-model reports when they are on right now, else None (the routes then answer 404).

        Without a settings file this is the store made at start. With one, the file decides on every call: turning the reports off forgets what was
        reported, and turning them on away from loopback is refused unless a token or the identity of the SERVER protects the routes."""
        if self.settings is None:
            return self.loaded
        with self._reports_lock:
            on = self.settings.accept_loaded_reports() and not (bind_problem(str(self.server_address[0]), self.token) and self.identity_key is None)
            if not on:
                self.loaded = None
            elif self.loaded is None:
                self.loaded = LoadedModels()
            return self.loaded

    def __init__(
        self, address: tuple[str, int], registry_path: Path, models_dir: Path | None, show_paths: bool = False,
        public_key_file: Path | None = None, require_io_contract: bool = False, min_accuracy_ratio: float | None = None,
        loaded: LoadedModels | None = None, token: str = "",
    ) -> None:
        super().__init__(address, Handler)
        # an entry without an io_contract is an error (registry) and a reason to refuse a load (safe_load); off by default
        self.require_io_contract = require_io_contract
        # a model whose quantized score is below this share of its reference is refused (None: no such gate)
        self.min_accuracy_ratio = min_accuracy_ratio
        # the models nodes say they loaded (loaded.py); None leaves GET and POST /models/loaded answering 404
        self.loaded = loaded
        self._reports_lock = threading.Lock()
        self.token = token
        self.registry_path = registry_path
        self.models_dir = models_dir
        self.show_paths = show_paths
        self.public_key_file = public_key_file
