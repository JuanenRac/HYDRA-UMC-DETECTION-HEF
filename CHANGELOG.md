# Changelog

All notable changes to this project are documented here.

## [Unreleased]

- Repository structure: the number of automated tests shown in the tree and in the picture is the current one (464).
### Added

- A screenshot of the command line in the README, in the eight languages, from a real run with made-up sample data.

- READMEs: the safety note says which real machines motion commands have moved (a 3D printer and a pick and place machine, not a CNC or a laser).

## [0.2.5] - Reliable signature test and limits of the update bundle reader

### Fixed

- The signature test no longer fails at random: the altered signature now always differs from the real one, instead of using a fixed last byte that matched the real signature about once in 256 runs.

### Changed

- The README files in the eight languages state the current number of automated tests, 464.

### Added

- Tests for the limits and failures of the update bundle reader (not a zip, too many members, size over the limit, repeated or escaping member names, missing or malformed `bundle.json`, bad serial, listed and packed files that differ, checksum mismatch, missing registry signature), of the update journal helpers (unreadable serial file, corrupt journal, way back of replaced models) and of the key and signature readers (missing, malformed and wrong-size keys that are never printed, tampered signed bytes, missing optional package).

### Changed

- The lock of the shared tools records the current text of `tools/status_lights.py` and `tools/universal_readme_check.py`.
- The name and e-mail of the author are now in the file headers.

## [0.2.4] - Current shared tools and README, no scheduled workflows

- **The shared project tool is refreshed:** `doctor` counts a CHANGELOG note written right under the version heading, and the ecosystem release check reports a clear problem when `repositories` is not a list.
- **The README is regenerated from its source:** the iOS app is listed as SwiftUI in the related repositories, in the eight languages.

- **The shared tool lock no longer names the removed workflow:** `tools/shared_tools.lock.json` drops `dashboard-dispatch.yml`, which is not part of the repository any more.

- **No workflow runs on a timer any more:** the scheduled triggers (and the notice sent to the central dashboard, where there was one) are removed, so GitHub Actions only works on the software of this repository when it changes or when a person starts it.

## [0.2.3] - Hardening and fixes

- **A web page can no longer use this service through the browser of its own machine:** with no token configured, a page opened on the same computer could point its domain at 127.0.0.1 (DNS rebinding) and read from and post to the API. While the service listens on loopback with no token, a request whose `Host` or `Origin` header does not name this machine now gets `421`; `HYDRA_UMC_DETECTION_HEF_ALLOWED_HOSTS` lists other names to accept (comma separated). A service with a token is not affected.

- **A number too large for a float is refused instead of failing with an overflow:** every check of a finite number now goes through one helper, and a test keeps `math.isfinite` from being called anywhere else in the package.

## [0.2.2] - Token and password files saved with a byte order mark are read

- **Token and password files saved with a byte order mark are read:** a file written by an editor of Windows as "UTF-8 with BOM" kept the mark in front of the secret, so the credential was refused or could not be sent in a header. The mark is dropped now; a file in another encoding (UTF-16) is refused with a clear message. The same holds for the identity key file of the server (shared module of the SDK).
- **A bundle can carry a signed serial, and a node can refuse a bundle that is not newer than the last one it applied (`--require-bundle-serial`, off):** `registry make-bundle --serial N --sign-with KEY` writes the serial into `bundle.json` and signs it (`bundle.json.sig`); `registry apply-bundle --require-bundle-serial` refuses a bundle without a serial, with a signature that does not verify, or with a serial that is not higher than the one kept in `<registry>.serial` (`--allow-downgrade` lets it through, as for versions). Bundles without a serial keep being accepted when the option is off. Tests cover the repeat of an old bundle, a changed serial, a missing signature and the cut of an update.
- **An update that stops half way leaves the node as it was, and the way back puts the replaced model files back:** `apply_bundle` keeps a copy (`.prev`) of every `.hef` it is going to replace and writes a journal (`<registry>.apply.journal`) before it replaces the first one; if it stops before the registry is in place (a full disk, a signal) the replaced files come back and the added ones are removed, and `rollback_registry` restores the replaced files besides the registry and its signature. A new update forgets the copies of the one before. Tests cut the update at the first file, at the last file and at the registry.
- **The service can remember the hash of a model file that did not change (`serve --checksum-cache`, off):** `GET /registry/load` then checks a large `.hef` once and not on every call, as long as the file keeps its path, size and modification time to the nanosecond; at most 64 files are remembered and the cache forgets an older state of a file when it sees a new one. It is off by default, and the load that returns the bytes (`keep_bytes`) always hashes the bytes it hands over. Tests cover the hit, the change of size and of time, the limit and the switch.

## [0.2.1]

- **Comments describe what the code does, not what it used to do:** the notes in the source and the tests say the present behaviour and the reason for it. Comments only: no behaviour changes.
- **The SDK pin and the shared tools are up to date:** the SDK dependency names the newest release tag, and the shared tools are the canonical copies again.
- **A simulation bench for the detection service:** `tests/test_simulation_bench.py` runs the real decoder, the real mAP measure, the real registry, the reports of loaded models and the signed update over the air against a simulated accelerator (a seeded tensor in the `hailo_nms_by_class` format with chosen jitter, misses, invented objects and garbage rows, in five frame sizes, both resize modes and every box order and unit) and a simulated fleet (old, tampered and unknown models, a flood of nodes, bundles cut short anywhere, older bundles and a rollback). The workflow "Simulation bench" runs it on every change and `docs/SIMULATION.md` describes it. The manifest now declares the evidence level `simulator`.
- **The coverage of the tests is measured on every change:** the workflow "Coverage floor" runs the whole suite under line and branch coverage and fails when it falls under 92 %.

- **README: the platform statement:** a note says that where the README speaks of the CM5 it means the pilot bench that runs today, and that the target platform of HYDRA-UMC, an NVIDIA Jetson Orin NX 16 GB, is a design that has not been built or tested.
- **22 more tests for the refusals of the HTTP API:** `tests/test_api_error_paths.py` runs a real server and checks a query parameter given twice, a missing parameter, a model that does not exist, a name that is two models (409), a server started without a folder of models (503), a registry that cannot be read or is not a list of entries (502 on every route that reads it), an entry that points outside the folder of models, the routes that do not exist and a post to a route that takes none. Line coverage of `api.py` goes from 85 % to 93 % and of the whole package from 93 % to 94 %.

- **120 more tests for the identity of the server, the bearer token and the metrics:** `tests/test_server_identity_edges.py` (60) covers every reason a token of the SERVER is refused, the key files, the choice of key by flag or environment, the decision of `accepts` for a handler without a network, and the probe and its command line against a real local service; `tests/test_access_and_metrics_edges.py` (60) covers what counts as loopback, where the token comes from and how short it may be, what a request must present, the 401 that is given, the labels that can never carry free text (with a seeded walk of names), the counters by class of status and the answer of `GET /metrics`. Line coverage of `server_identity.py` goes from 74 % to 98 %, `access.py` from 81 % to 100 %, `service_metrics.py` from 84 % to 99 % and the whole package from 90 % to 93 %.

- **The loaded-model reports can be switched while the service runs (`serve --settings-file FILE`, or `HYDRA_UMC_DETECTION_HEF_SETTINGS_FILE`, off by default):** the server writes a small JSON file `{"acceptLoadedReports": true}` and the service looks at it again when it changes, so turning `POST` and `GET /models/loaded` on or off no longer needs a restart. A missing file leaves `--accept-loaded-reports` in force; a file that cannot be trusted (not a regular file, over 4096 bytes, not JSON, not an object, a value that is not a true boolean) turns the reports off, and a `true` away from loopback is refused without a token or the identity of the server. Turning the reports off forgets what was reported.

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.0] - The build test of the repository compiles only on CI or when allowed: for the stacks that compile (rust, go, android, flutter, firmware-c), tools/buildtest.py prints BUILDTEST=SKIPPED with exit status 2 on a plain PC, never a... (and 2 more changes)

- **The build test of the repository compiles only on CI or when allowed:** for the stacks that compile (`rust`, `go`, `android`, `flutter`, `firmware-c`), `tools/build_test.py` prints `BUILD_TEST=SKIPPED` with exit status 2 on a plain PC, never a pass; `ALLOW_LOCAL_BUILD=1` allows it and a CI runner always may. The `python` and `node` stacks are not locked.

- **The identity of HYDRA-UMC-SERVER, off by default (`serve --identity-key-file FILE`, or `HYDRA_UMC_DETECTION_HEF_IDENTITY_KEY_FILE`):** the service verifies the signed token (HS256 JWT with `exp`, `username` and `role`) that the server issues at login and accepts it next to its own token. A viewer may read but not change, and a request with no credential is refused even on loopback, `GET /health` and `GET /stats` included: nothing is open. An address that is not loopback no longer needs a token of the service. The key is the signing key of the server, read from a file that only the group of the service may read, at least 32 characters; without the switch nothing changes. `server_identity.py` is the canonical copy of the SDK, and `python -m hydra_umc_detection_hef.server_identity probe --port PORT` is the probe of a container, which signs a short-lived token of its own with the same key file.

- **The manifest declares the uniform `GET /health` route:** `service.health_path` is `/health` now. The route stays closed (404) until the service switch opens it, and the health checks of the server and of the family ask `/stats` after a 404 on `/health`.

## [0.1.9] - Sign the registry as it is written: registry add and registry record-accuracy take --sign-with PRIVATEKEY (or HYDRAUMCDETECTIONHEFSIGNINGKEYFILE) and write <registry>.sig right after the registry changes, so the model build... (and 2 more changes)

- **Sign the registry as it is written:** `registry add` and `registry record-accuracy` take `--sign-with PRIVATE_KEY` (or `HYDRA_UMC_DETECTION_HEF_SIGNING_KEY_FILE`) and write `<registry>.sig` right after the registry changes, so the model build flow never leaves a stale signature. Off unless a key is given; a key that cannot be read is an error.

- **A uniform `GET /health`, closed by default:** `serve --health-open` (or `HYDRA_UMC_DETECTION_HEF_HEALTH_OPEN=1`) makes the service answer `GET /health` with `{"status": "ok", "service": ..., "version": ...}`, the same body in every service of the family, so a watchdog reads the health of any of them the same way. Without the switch the route answers `404` like a route that does not exist. A caller that is not on loopback must present the bearer token of the service (a service started without a token never answers one). The body carries no path, configuration or secret; the health path the manifest declares does not change.

- **Bench test script:** `docs/BENCH_TESTS.md` lists the checks of the measured accuracy and the signed bundles that need a compiled model and an accelerator, all marked not executed.

## [0.1.8] - The decoded detections as the DetectionFrame of the SDK, an io_contract required when a model is added, channels and a trace of the loaded model, accuracy measured after compilation and signed bundles of models for an update over the air, the last two off by default

- **The decoded detections as the `DetectionFrame` of the SDK contract:** `decoder.detection_frame(detections, frame_id=..., capture_ts_utc=..., frame_size=(w, h), model=..., session_id=..., box_unit="pixel"|"normalized")` builds the closed message (`schema_version` "1.0", boxes by `x_min`, `y_min`, `x_max`, `y_max` with the origin at the top left, one `class_id`, `label` and `score` each, the identity of the model when given). `Detection.as_dict`, with its camelCase names, is unchanged for whoever reads it. A test runs the SDK validator over the message when the SDK checkout is next to this repository.
- **The `io_contract` is required when a model is added, and can be required when it is read (off by default for reading):** `registry add` now needs `--io-contract FILE` (checked with the same rules as a registry entry) and refuses to add a model without one unless `--no-io-contract` says so. `--require-io-contract` (or `HYDRA_UMC_DETECTION_HEF_REQUIRE_IO_CONTRACT=1`) on `registry validate`, `latest`, `load` and `serve` makes an entry without a contract an error, and `safe_load` answers the new outcome `rejected_no_io_contract`. Existing registries keep loading until the switch is turned on. `GET /registry/load` also answers the identity of the model (name, version, SHA-256, architecture, and the hash of its contract).
- **Channels and a trace of the model each node loaded:** an entry may say `channel: stable` (the default, not written) or `canary`; the latest model is the latest stable one unless `--channel canary` (or `?channel=canary`) is asked for, and a pinned `--version` is taken as asked. With `serve --accept-loaded-reports` (off by default; a token when the server is not on loopback) a node posts the identity of the model it loaded to `POST /models/loaded` and gets a verdict from the registry (`current`, `outdated` with the newest version of its channel, `unknown_model`, `sha256_mismatch`, `arch_mismatch`, `io_contract_changed`); `GET /models/loaded` lists the newest report of each node (in memory, at most 256 nodes).
- **Accuracy measured after compilation, and a gate on it (off by default):** `accuracy.py` computes the mAP@0.5 (all-point interpolation, mean over the classes that have a true box) from a file with the detections of the compiled model on a validation set and a file with the true boxes; `registry record-accuracy` writes it in the `accuracy` block of the entry next to the score of the reference (a number, or the detections of the model before quantization on the same truth), the SHA-256 of the truth and the number of images. `--min-accuracy-ratio R` on `registry load` and `serve` refuses a model whose quantized score is under that share of the reference, or that has no measurement, with the outcome `rejected_accuracy`. Producing the detections of the compiled model needs the accelerator and is not done here.
- **Signed bundles of models for an update over the air (off by default):** `registry make-bundle` packs the signed registry and the `.hef` files into one zip with the SHA-256 of every member; `registry apply-bundle --public-key KEY --enable-ota` (or `HYDRA_UMC_DETECTION_HEF_OTA=1`) is the receiving end: it refuses to run without the switch and without the public key, checks the member names, their number and size, every hash, the signature of the registry and the checksum of every model, refuses a downgrade or a dropped model unless `--allow-downgrade`, installs the files under temporary names and renames them, keeps the previous registry and signature as `.prev` and renames the new pair over the old ones under the lock of `registry add`; `registry rollback` puts the previous pair back. Pushing a bundle to the nodes is the job of the updater of the ecosystem and is not wired to it yet.
- **`GET /metrics` in the text format of Prometheus:** the version, the uptime, the responses by class of status (2xx to 5xx) and the health, the aggregate of the checks of the service; only numbers about the service, never a path, an address, a token or a body. Open like `/stats`. The code is the canonical `service_metrics.py` of HYDRA-UMC-SDK, copied byte for byte. 3 tests against a real server.

## [0.1.7] - A reference decoder, a signed registry, the classes hash of a registry entry, a guide to compile a HEF and the input shape as height, width and channels

- **Reference decoder** (`decoder.py`, pure Python): `decode_nms_by_class()` turns the NMS-by-class output of a Hailo model into detections in the pixels of the original frame, undoing what the registry's `io_contract` says was done to it (box order, normalized or pixel boxes, letterbox or stretch). Rows that cannot be real detections (not five finite numbers, score outside 0 to 1 or under the threshold, no area once clipped) are dropped, never repaired; boxes are clipped to the frame, capped per class by `max_detections_per_class` and sorted by score. Tested with gold boxes for both box orders, both resizes and a wide and a tall frame.

- **The registry can be signed:** `registry keygen`, `registry sign` and `registry verify` make and check an Ed25519 signature of the registry file (`<registry>.sig`), and `validate`, `latest`, `load` and `serve` accept `--public-key` (or `HYDRA_UMC_DETECTION_HEF_PUBLIC_KEY_FILE`) to refuse a registry that is unsigned, changed after signing or signed with another key. Off until a key is configured; the optional `cryptography` package (extra `signing`) is only needed for it.
- **`registry add --classes-sha256`:** an optional check that the labels given are the class list of the dataset the model was trained on (the hash that the synthetic dataset manifest publishes); a different label or order is refused before the registry is written.
- **`docs/COMPILING_A_HEF.md`:** the manual steps for compiling a HEF with Hailo's Dataflow Compiler (parse, optimize with a calibration set, compile) and registering it with `registry add`, and a note that the script that automates them waits for a Dataflow Compiler licence.
- **`input_shape` must be height, width, channels:** a registry entry whose input shape is not three numbers with 1, 3 or 4 channels is rejected with an error when the registry loads (and by `registry add`).

## [0.1.6] - File names instead of paths in the statistics, an optional io contract and the verified bytes of a model

- **`GET /stats` shows file names, not absolute paths:** a caller no longer learns where the host keeps its registry and models; `serve --stats-full-paths` brings the full paths back.
- **Optional `io_contract` on a registry entry:** how to feed the model (layout, colour order, dtype, normalisation, letterbox or stretch, pad value) and how to read its output (NMS format, box order, normalised boxes, thresholds). It is validated when the registry loads, kept when the registry is rewritten, and `model_identity()` adds `io_contract_sha256` when the entry has one. An entry without the block loads as before; the contract is documented in the CLI reference.
- **`safe_load(..., keep_bytes=True)` returns the verified bytes:** the file is read once, hashed and kept in `LoadResult.data`, so a consumer that builds the model from those bytes cannot be handed a file that changed (or a symlink that was repointed) between the check and the use. The default call and the HTTP/CLI output are unchanged; `registry.read_verified` is the same single read for other callers.
- **The notes of the project manifest no longer carry a hand-written test count:** the counts went out of date at every change; the number of tests is stated by the README, which is checked against the code.
- **README in the universal layout:** the README and its seven translations follow the layout that the four families share (22 sections in a fixed order), with an architecture picture and a repository-structure picture drawn from `docs/architecture.json` and `docs/structure.json`; the CI validator checks both pictures and the file tree. Where the repository has a service or an MQTT transport, the README now says how to start it and which environment variables it reads.

- **The layout of the README is checked in the CI:** the validator runs `tools/universal_readme_check.py` and lists, as a warning, what differs from the universal layout of the README.

## [0.1.5] - Building no longer changes the version; raising it is the explicit `bu

- Building no longer changes the version; raising it is the explicit `bump` command (`python tools/hydra_project_tool.py bump`). The build scripts only report the version they built, and CI fails if a build script runs a bump.
- The build and run scripts use the Python of the `.venv` directly instead of an activate script, and create the venv with the `py` launcher when there is one; CI fails if a script activates a venv.
- The manifest declares the role `service`, as the deployed systemd unit and the sibling services do (it said `library`), and its test count is the real one (70).
- The manifest declares the health route of the service (`/stats`), so the service registry, the ecosystem status of the server and the watchdog know where to probe it.
- The banner follows the animated style of the ecosystem banners, with the name, the kind and the technologies of the project.
- Added `tools/hydra_project_tool.py`: the same `validate`, `test`, `version`, `status` and `bump` commands in every repository. The checks run with `HYDRA_UMC_CI=1` and fail if the version changes; only `bump` changes it.

## [0.1.4]

- Maturity is functional: nothing here has been verified on real hardware yet.
- The READMEs say, in the eight languages, what is planned and what has only been tested against fakes, emulators or fixtures, and carry a short safety and security status note.

## [0.1.3]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.
- The licence is written as GPL-3.0-or-later in every header and in the package metadata.

## [0.1.2]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.
- Every SPDX identifier, file header, the package metadata, the service units and the README licence line now say GPL-3.0-or-later consistently (the LICENSE file keeps the full GPL-3.0 text).

## [0.1.1] - Ambiguous registries refused, architecture case, version pinning, safer writes

- **Ambiguous registries are refused:** two entries with the same name and version but different files made `registry load` and `GET /registry/load` pick the first one and answer "verified". They now fail (`409` over HTTP) with a message naming both files.
- **No tracebacks from the CLI:** a `hef_path` that escapes the models folder is rejected when the registry is read (`..` segments are not allowed) and, if one gets through, `registry load` reports `REJECTED` instead of a traceback.
- **Architecture as the device reports it:** `--target-arch HAILO8` (as `hailortcli` prints it) now matches `hailo8`.
- **Pin a version:** `registry load --version` and `GET /registry/load?version=` load an exact version instead of the latest, to roll back.
- **Safer registry writes:** the temporary file has a unique name, the directory is synced after the rename and `registry add` is serialised with a lock file, so concurrent adds no longer lose entries. Repeated class labels are rejected.
- **Startup warning:** `serve` says when the registry path is missing or is a directory (what a container bind mount of a missing file produces).
- **Docs:** the README (all languages) explains that compiling a model runs on an x86_64 host with the Dataflow Compiler and a calibration set, not on the accelerator, and where the models live on the board (70 tests).

## [0.1.0] - Durable registry file, idle connections dropped, Portuguese README

- **Durable registry file:** `write_registry()` (used by `registry add`) rewrote the registry in place. The registry is the trust source for every model a deployment loads (names, target architecture, sha256), so a power cut or a full disk halfway through left a truncated file and no registry at all. The new content is now written beside it, flushed and fsynced, then renamed over it, so the previous registry stays intact until the new one is complete; a failed write removes its temporary file.
- **Idle connections are dropped:** the HTTP handler had no connection timeout, so a client that opened a connection and sent nothing held a handler thread forever. A silent client is now dropped after 15 seconds; the limit covers socket I/O only.
- **Tests:** new tests cover the atomic write (round trip with no temporary file left, a write that fails midway keeps the previous registry) and the dropped idle connection (62 tests).
- **Docs:** the README test counts are corrected, it documents the atomic registry write, and a README in Portuguese (`README_por.md`) joins the other translations.

## [0.0.9] - Model identity

- Added model_identity(), which returns a registry entry's name, version, SHA-256 and Hailo architecture under the field names the vision node's compatibility record uses, so a loaded model's identity can be attached to its detections.

## [0.0.8] - boolean dimensions, an untranslated path rejection, and strict registry entry types

- `_parse_entry()`'s `input_shape` check used `isinstance(d, int)`
  to validate each dimension - bool is a subclass of int in Python, so
  `isinstance(True, int)` is `True` and `True <= 0` is `False` (`True ==
  1`), letting a dimension of `True` sail through as a "valid positive
  integer" instead of being rejected. Fixed: `isinstance(d, bool)` is now
  checked and rejected first.
- `verify_checksum()` (reached through `safe_load()`) raises
  `RegistryError` when a registry entry's own `hef_path` resolves outside
  `models_dir` - a real, deliberate defense against a corrupt/tampered
  registry (`_parse_entry` only rejects an absolute `hef_path`; a relative
  one can still climb out with enough `../` segments). Uncaught in
  `api.py`'s `_handle_load()`, this propagated straight out of the HTTP
  handler as an unhandled exception instead of the same controlled 502
  every other registry-integrity failure in this file already gets.
  Fixed: wrapped in the same try/except pattern `_load_registry()` uses.
- the worked `registry add` example (with its real command line
  and captured output) existed only in the English README - the other 6
  translations mentioned the subcommand in passing but never showed how to
  actually use it. Added the same example, translated, to all 6.
- **New `registry add` subcommand** (`add_entry()`/`write_registry()`/
  `load_registry_or_empty()` in `registry.py`) - found on code review: the registry JSON was
  hand-edited, including the `sha256` that `verify_checksum()` only ever
  checked, never generated - a real risk of a corrupted-by-hand registry
  (a typo'd hex digit never failed until someone ran `registry validate`
  against the real file). `registry add` hashes a real local `.hef` with
  the same `compute_sha256()` `verify_checksum()` itself uses, then
  validates the assembled entry through the exact same `_parse_entry()`
  gate `load_registry()` runs every entry through - no separate,
  potentially divergent rules. Rejects a duplicate `(name, version)` and
  the same path-traversal attempt `verify_checksum()` already rejects.
  Verified end to end against a real file, not just the underlying
  function: `registry add` followed by `registry validate` reports a
  real checksum match.
- **`.github/workflows/ci.yml`** - the real `tests/` pytest suite is now
  actually installed and run in CI, matching the fix already landed in
  sibling repos this session. This repo's own baseline workflow only ever
  compile-checked (`py_compile`) `.py` files - it never ran `pytest`, so a
  regression in `tests/` could be merged without CI ever failing. CI-only
  fix, no runtime code changed, no version bump.
- Registry entries now require a JSON object and strictly typed textual and
  array fields. Malformed metadata cannot reach path/version handling through
  implicit Python coercion or a raw `TypeError`.

## [0.0.7]

- **New real `Dockerfile`**, closing the real gap HYDRA-UMC-VISION-NODE's
  own `docker-compose.yml` named ("still skeleton-stage... no Dockerfile
  of their own"). Same `--addr`/`--port`/`--registry`/`--models-dir` CLI
  the real CM5 systemd unit (`systemd/hydra-umc-detection-hef.service`)
  already runs, bound to `0.0.0.0` instead of `127.0.0.1` (the container's
  own network namespace is the real isolation boundary here, not the
  loopback bind), non-root. Starts against a real, valid, empty registry
  (`[]`) - the same safely-servable default the systemd unit's own header
  comment documents. Not build-tested (no Docker runtime on this dev
  machine) - every path/flag matches the one already verified live on the
  real CM5.

## [0.0.6] - Real v0: JSON/HTTP server mode, plus CM5 deployment

- **`api.py`** (new) - `GET /registry`, `GET /registry/latest`, and
  `GET /registry/load` reach the exact same `registry.py`/
  `compatibility.py` functions the CLI's `registry validate/latest/load`
  subcommands already run. Registry path and models directory are
  configured ONCE at server startup (`--registry`/`--models-dir`), unlike
  the CLI, which takes its own `--registry` per invocation - a real
  deployed registry server has one registry to serve, not an arbitrary
  path chosen per request. Real gap this closes: this project's own
  registry/safe-load logic was only ever reachable as a one-shot CLI.
- **`main.py`** - new `serve` subcommand (`--registry`/`--models-dir`/
  `--addr`/`--port`, default `127.0.0.1:8093`).
- **`systemd/hydra-umc-detection-hef.service`** (new) - unit for
  `HYDRA-UMC-OS/provisioning/install_detection_hef.sh` (new, that repo).
  Registry config lives at `/etc/hydra-umc-detection-hef/` rather than
  the shared `/etc/hydra-umc/` tree (0750 root:hydra-umc-agent) - same
  real permission lesson learned installing HYDRA-UMC-NODE-HEALING.
  Starts against a real, valid, empty registry (`[]`) - unlike
  Node-Healing's watchdog, an empty registry here is a safely-servable
  state (`GET /registry` returns zero entries, not a startup crash), so
  this service is safe to enable/start immediately.
- 11 new tests (`tests/test_api.py`, real end-to-end HTTP, reusing this
  repo's own `tests/test_compatibility.py` fixture shapes) - 48 total.

## [0.0.5] - Fix: registry `hef_path` path-traversal escape from `models_dir`

- **`registry.py`** - found on code review: `_parse_entry()` only checked `hef_path` for being non-empty, and `verify_checksum()` joined it onto `models_dir` and read/hashed the result without ever confirming the join stayed inside `models_dir`. A registry entry with `hef_path` set to a traversal sequence (e.g. `../../../../etc/passwd`) or an absolute path could make `verify_checksum()`/`safe_load()` checksum an arbitrary local file outside the registry's own models directory. `_parse_entry()` now rejects an absolute `hef_path` outright; `verify_checksum()` resolves the joined path and `models_dir` and requires the former to actually be `models_dir` or a real descendant of it (`Path.is_relative_to()` on the resolved paths, not a `str.startswith()` prefix check, which a sibling directory like `models_dir_evil` would falsely pass) before ever touching the filesystem, raising `RegistryError` on an escape attempt the same way the rest of entry validation does.
- 4 new tests: an absolute `hef_path` is rejected at `load_registry()` time; a relative traversal `hef_path` (`../../../../outside.hef`) is rejected by `verify_checksum()`; a traversal into a sibling directory whose name merely starts with `models_dir`'s name is rejected too, proving the fix isn't a naive prefix check; a legitimate relative `hef_path` in a subdirectory still verifies correctly. Full suite (36 tests) passes.

## [0.0.4] - Real safe-load gate: Hailo-architecture compatibility + checksum

- **`registry.py`** - `ModelEntry` gains a required `hailo_arch` field, validated at load time against `KNOWN_HAILO_ARCHS` (the real Hailo NPU family identifiers a compiled `.hef` targets: `hailo8`/`hailo8r`/`hailo8l`/`hailo15h`/`hailo15m`/`hailo15l`/`hailo10h`) - a typo'd or invented architecture name is now caught at registry-validation time instead of surfacing as a mysterious load failure on real hardware later.
- **`compatibility.py`** (new) - `safe_load()`, a real, combined safe-load decision: checks Hailo-architecture compatibility FIRST (pure metadata, no I/O - a model compiled for the wrong chip is rejected before the filesystem is even touched), then verifies the registry's existing sha256 checksum against the real local file. Returns a real `LoadResult`/`LoadOutcome` (`READY`, `REJECTED_ARCH_MISMATCH`, `REJECTED_MISSING_FILE`, `REJECTED_CHECKSUM_MISMATCH`) - never reports a model ready to deploy unless every real check passes. Closes the gap between "the registry's individual checks are correct" and "there is one safe gate that actually decides whether to trust a model before it loads."
- **`main.py`** - new `registry load --registry --models-dir --name [--task] --target-arch` subcommand wraps `safe_load()`, printing `READY: ...` (exit 0) or `REJECTED_*: ...` with the specific reason (exit 1); `registry validate`/`registry latest` unchanged.
- 11 new tests (`hailo_arch` schema validation for every known architecture plus a rejected typo, all of `compatibility.py` including a test that tampers with a real file's bytes after the registry recorded its real checksum and confirms it's still rejected, plus 3 new CLI round-trips) - 32 total. Verified live: a real registry + a real `.hef` fixture file loads as `READY`; the same fixture targeted at the wrong architecture is rejected before any file is read; the same fixture with its bytes overwritten after the checksum was recorded is rejected as a checksum mismatch.

## [0.0.3] - Real v0: compiled-model registry (versioning + integrity)

- **`src/hydra_umc_detection_hef/registry.py`** - the versioning/data
  half of the intended model compilation flow, independent of the
  Hailo SDK and hardware the compiler half needs: `ModelEntry` (name,
  version, task, input shape, class list, `.hef` path, sha256),
  `load_registry()` (schema-validates a JSON array of entries),
  `duplicate_versions()` (flags a registry bug: the same name+version
  twice), `find_latest()` (highest semver-style version for a name,
  optionally filtered by task), and `verify_checksum()` (sha256 of a
  local file against the registry - returns `None`, not a failure, for
  a model the registry describes but that isn't present locally, since
  the `.hef` binaries themselves are expected to live in a separate
  object store, not this repo).
- **`main.py`** - new `registry validate --registry PATH
  [--models-dir DIR]` (structure + duplicate check always; checksum
  check only for files actually found under `--models-dir`) and
  `registry latest --registry PATH --name NAME [--task TASK]`
  subcommands.
- 21 tests (`test_registry.py`, `test_cli.py`).
- `pyproject.toml` - added a `dev` extra (`pytest`).
- `build.sh`/`build.bat` - fixed the version-bump step ordering (the
  manifest sync must run after, not before, the bump), added
  the real test-suite step, and the no-autoclose-on-double-click
  behavior common to the rest of the ecosystem's scripts.
- `run.sh`/`run.bat` - now forward CLI arguments through to the entry
  point instead of ignoring them.
- Still out of scope: the ONNX export / Hailo Dataflow Compiler /
  HAR-HEF packaging toolchain that would actually produce the models
  this registry describes - all of that needs real Hailo hardware.

## [0.0.2]

Polish pass: copyright headers normalized across `main.py`, `__init__.py`,
`bump_version.py` and `build.sh`/`build.bat`/`run.sh`/`run.bat`; "why"
comments added; this `CHANGELOG.md` added; README (5 languages) expanded
with an Advanced Technical Information section, a detailed Build & Run
walkthrough with troubleshooting, a dateless "Current Status & Next
Steps" section replacing the previous dated roadmap, and a full Related
Projects section. No behavior change - the bump is this verification
build.

## [0.0.1]

Real build verification. `build.sh`/`build.bat` run end-to-end for real:
bump, `.venv` creation, editable install, `python -m compileall`
clean across `src/`. `run.sh`/`run.bat` executed the entry point for real,
printing name + version + role. No business-logic change - the bump is the
recorded event.

## [0.0.0]

Initial skeleton: `pyproject.toml` (package metadata, no runtime
dependencies yet), `src/hydra_umc_detection_hef/` (`__init__.py` +
`main.py` entry point reading its version from installed package
metadata), `bump_version.py` (version bump),
`build.sh`/`build.bat` (venv + editable install + compile-check) and
`run.sh`/`run.bat`.
