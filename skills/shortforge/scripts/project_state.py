"""Local, versioned ShortForge project state."""

from contextlib import closing, contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sqlite3
from uuid import uuid4

from configuration import load_json, patch_resolved, resolve_platform, resolve_with_layers
from creative import CreativeError, KINDS, has_speech, required_domains, validate_creative
from production import PRODUCTION, validate_production


SCHEMA_VERSION = 2
STAGES = ("brief", "research", "script", "direction", "storyboard", "post", "package", "render_qc")
OPTIONAL_SCOPES = {"research": {"evidence"}, "storyboard": {"continuity"}}
ACTIONS = ("approve", "request_changes", "reject", "skip")
IDENTIFIER = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
WINDOWS_RESERVED = {"con", "prn", "aux", "nul"} | {f"{p}{i}" for p in ("com", "lpt") for i in range(1, 10)}

TABLES = (
    """CREATE TABLE snapshots (
        snapshot_id INTEGER PRIMARY KEY, domain_versions TEXT NOT NULL, layers TEXT NOT NULL,
        created_at TEXT NOT NULL, reviewer TEXT, reason TEXT)""",
    """CREATE TABLE project (
        project_id TEXT PRIMARY KEY, revision INTEGER NOT NULL, created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL, snapshot_id INTEGER NOT NULL REFERENCES snapshots)""",
    """CREATE TABLE domains (
        domain TEXT NOT NULL, version INTEGER NOT NULL, value TEXT NOT NULL,
        PRIMARY KEY (domain, version))""",
    """CREATE TABLE artifacts (
        artifact_id TEXT NOT NULL, version INTEGER NOT NULL, kind TEXT NOT NULL,
        stage_id TEXT NOT NULL, relative_path TEXT NOT NULL UNIQUE, sha256 TEXT NOT NULL,
        created_at TEXT NOT NULL, dependencies TEXT NOT NULL, configuration_dependencies TEXT NOT NULL,
        PRIMARY KEY (artifact_id, version))""",
    """CREATE TABLE decisions (
        decision_id INTEGER PRIMARY KEY, stage_id TEXT NOT NULL, action TEXT NOT NULL,
        scope TEXT, reviewer TEXT NOT NULL, reason TEXT, decided_at TEXT NOT NULL,
        project_revision INTEGER NOT NULL, artifact_versions TEXT NOT NULL)""",
    """CREATE TABLE manual_tasks (
        task_id TEXT PRIMARY KEY, stage_id TEXT NOT NULL, capability TEXT NOT NULL,
        reason TEXT NOT NULL, next_action TEXT NOT NULL, status TEXT NOT NULL,
        output_versions TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""",
)
V2_ADDITIONS = (
    "ALTER TABLE manual_tasks ADD COLUMN blocking INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE manual_tasks ADD COLUMN requires_output INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE manual_tasks ADD COLUMN completion_note TEXT",
    """CREATE TABLE manual_task_history (
        event_id INTEGER PRIMARY KEY, task_id TEXT NOT NULL REFERENCES manual_tasks,
        project_revision INTEGER NOT NULL, recorded_at TEXT NOT NULL, reviewer TEXT,
        origin TEXT NOT NULL, record TEXT NOT NULL)""",
    """CREATE TABLE retirements (
        artifact_id TEXT NOT NULL, version INTEGER NOT NULL, reviewer TEXT NOT NULL,
        reason TEXT NOT NULL, retired_at TEXT NOT NULL, project_revision INTEGER NOT NULL,
        PRIMARY KEY (artifact_id, version),
        FOREIGN KEY (artifact_id, version) REFERENCES artifacts(artifact_id, version))""",
)


class StateError(ValueError):
    """A requested operation would violate the project contract."""


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _id(value, label):
    if not isinstance(value, str) or len(value) > 64 or not IDENTIFIER.fullmatch(value):
        raise StateError(f"{label} must use lowercase letters, digits and single hyphens (1–64 characters)")
    return value


def _references(values, label):
    result = []
    for value in values:
        match = re.fullmatch(r"([^@]+)@([1-9][0-9]*)", value)
        if not match:
            raise StateError(f"{label} must be provided as id@version: {value!r}")
        _id(match[1], label)
        result.append(value)
    if len(set(result)) != len(result):
        raise StateError(f"{label} cannot contain duplicate references")
    return sorted(result)


def _records(db, sql, json_fields=()):
    records = [dict(row) for row in db.execute(sql)]
    for record in records:
        for field in json_fields:
            record[field] = json.loads(record[field])
    return records


def _configuration(*, preset_id=None, preset_file=None, channel=None, video=None):
    config, layers = resolve_with_layers(
        preset_id=preset_id,
        preset=load_json(preset_file) if preset_file is not None else None,
        channel=load_json(channel) if channel is not None else None,
        video=load_json(video) if video is not None else None,
    )
    return config, {
        name: {"id": layer.get("id"), "sha256": hashlib.sha256(_encode(layer).encode("utf-8")).hexdigest()}
        for name, layer in layers.items() if layer is not None
    }


class Project:
    def __init__(self, workspace, project_id):
        self.project_id = _id(project_id, "project ID")
        if project_id in WINDOWS_RESERVED:
            raise StateError(f"project ID {project_id!r} is reserved on Windows")
        self.workspace = Path(workspace).resolve()
        if not self.workspace.is_dir():
            raise StateError("workspace must be an existing directory")
        self.root = self.workspace / ".shortforge" / "projects" / project_id
        self.artifacts = self.root / "artifacts"
        self.database = self.root / "state.sqlite3"

    def _check_paths(self):
        for path in (self.root, self.artifacts, self.database):
            if path.resolve() != path:
                raise StateError(f"unsafe workspace path: {path.relative_to(self.workspace).as_posix()}")
        if self.root.is_relative_to(Path(__file__).resolve().parents[1]):
            raise StateError("choose a workspace outside the installed skill bundle")

    @contextmanager
    def _open(self, *, write=False, create=False, legacy=False):
        self._check_paths()
        if not create and not self.database.is_file():
            raise StateError(f"project {self.project_id!r} not found; run init first")
        mode = "rwc" if create else "rw" if write else "ro"
        with closing(sqlite3.connect(f"{self.database.as_uri()}?mode={mode}", uri=True, timeout=10)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            with db:
                schema_version = db.execute("PRAGMA user_version").fetchone()[0]
                supported = 0 if create else 1 if legacy else SCHEMA_VERSION
                if schema_version != supported:
                    if schema_version == 1 and not create:
                        revision = self._metadata(db)["revision"]
                        raise StateError(f"project schema 1 requires migrate --expected-revision {revision}; "
                                         "copy the closed project before upgrading")
                    if legacy and schema_version == SCHEMA_VERSION:
                        raise StateError(f"project already uses schema {SCHEMA_VERSION}")
                    raise StateError(f"unsupported project schema version {schema_version}; "
                                     "open a copy with a compatible ShortForge bundle")
                yield db

    def initialize(self, expected, *, creative=True, **layers):
        if type(expected) is not int or expected != 0:
            raise StateError("init requires expected revision 0")
        self._check_paths()
        config, identities = _configuration(**layers)
        try:
            self.root.mkdir(parents=True)
        except FileExistsError as error:
            raise StateError(f"project {self.project_id!r} already exists") from error
        try:
            self.artifacts.mkdir()
            with self._open(write=True, create=True) as db:
                for table in TABLES + V2_ADDITIONS:
                    db.execute(table)
                db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
                now = _now()
                snapshot_id = self._snapshot(db, config, identities)
                db.execute("INSERT INTO project VALUES (?, 1, ?, ?, ?)",
                           (self.project_id, now, now, snapshot_id))
                if creative:
                    self._install_creative_contract(db, 0)
        except Exception:
            self.database.unlink(missing_ok=True)
            if self.artifacts.is_dir():
                self.artifacts.rmdir()
            self.root.rmdir()
            raise
        return {"project_id": self.project_id, "revision": 1, "snapshot_id": snapshot_id}

    @staticmethod
    def _install_creative_contract(db, revision):
        db.execute("CREATE TABLE creative_contract (activation_revision INTEGER NOT NULL)")
        db.execute("INSERT INTO creative_contract VALUES (?)", (revision,))

    @staticmethod
    def _creative_revision(db):
        present = db.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'creative_contract'").fetchone()
        return db.execute("SELECT activation_revision FROM creative_contract").fetchone()[0] if present else None

    def enable_creative(self, expected):
        with self._mutation(expected) as (db, _):
            if self._creative_revision(db) is not None:
                raise StateError("creative contract is already enabled")
            self._install_creative_contract(db, expected)
        return {"revision": expected + 1, "creative_contract": 1}

    @staticmethod
    def _snapshot(db, config, identities, reviewer=None, reason=None):
        versions = {}
        for domain, value in config.items():
            current = db.execute(
                "SELECT version, value FROM domains WHERE domain = ? ORDER BY version DESC LIMIT 1", (domain,)
            ).fetchone()
            encoded = _encode(value)
            if current is not None and current["value"] == encoded:
                versions[domain] = current["version"]
            else:
                versions[domain] = 1 if current is None else current["version"] + 1
                db.execute("INSERT INTO domains VALUES (?, ?, ?)", (domain, versions[domain], encoded))
        return db.execute(
            "INSERT INTO snapshots(domain_versions, layers, created_at, reviewer, reason) VALUES (?, ?, ?, ?, ?)",
            (_encode(versions), _encode(identities), _now(), reviewer, reason),
        ).lastrowid

    def _metadata(self, db):
        row = db.execute("SELECT * FROM project").fetchone()
        if row is None or row["project_id"] != self.project_id:
            raise StateError("project metadata is missing or does not match the directory")
        return dict(row)

    @contextmanager
    def _mutation(self, expected, *, legacy=False):
        with self._open(write=True, legacy=legacy) as db:
            metadata = self._metadata(db)
            if type(expected) is not int or expected != metadata["revision"]:
                raise StateError(f"stale project revision {expected}; current revision is {metadata['revision']}; run status")
            yield db, metadata
            self._advance(db)

    def migrate(self, expected):
        """Upgrade a closed v1 project with one transactional, revision-checked write."""
        with self._mutation(expected, legacy=True) as (db, _):
            for statement in V2_ADDITIONS:
                db.execute(statement)
            for task in _records(db, "SELECT * FROM manual_tasks ORDER BY task_id", ("output_versions",)):
                task["requires_output"] = bool(task["output_versions"])
                if task["status"] == "done" and not task["requires_output"]:
                    task["completion_note"] = task["reason"]
                db.execute("UPDATE manual_tasks SET requires_output = ?, completion_note = ? WHERE task_id = ?",
                           (task["requires_output"], task["completion_note"], task["task_id"]))
                self._task_history(db, task, expected, task["updated_at"], origin="migration")
            db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        return {"revision": expected + 1, "schema_version": SCHEMA_VERSION}

    @staticmethod
    def _advance(db):
        db.execute("UPDATE project SET revision = revision + 1, updated_at = ?", (_now(),))

    @staticmethod
    def _confirmation(reviewer, confirmed, reason=None, *, needs_reason=False):
        if confirmed is not True or not reviewer or not reviewer.strip():
            raise StateError("explicit human confirmation and a reviewer name are required")
        if needs_reason and (not reason or not reason.strip()):
            raise StateError("a reason is required for this decision")

    def reconfigure(self, expected, reviewer, reason, *, confirmed=False, **layers):
        self._confirmation(reviewer, confirmed, reason, needs_reason=True)
        with self._mutation(expected) as (db, _):
            config, identities = _configuration(**layers)
            snapshot_id = self._snapshot(db, config, identities, reviewer, reason)
            db.execute("UPDATE project SET snapshot_id = ?", (snapshot_id,))
        return {"revision": expected + 1, "snapshot_id": snapshot_id}

    def patch_configuration(self, expected, reviewer, reason, patch_file, *, confirmed=False):
        self._confirmation(reviewer, confirmed, reason, needs_reason=True)
        with self._mutation(expected) as (db, metadata):
            active, _, _ = self._configuration_history(db, metadata)
            patch = load_json(patch_file)
            config = patch_resolved(active["base"], patch)
            origin = {"source": Path(patch_file).name,
                      "sha256": hashlib.sha256(_encode(patch).encode("utf-8")).hexdigest()}
            identities = {**active["layers"], "patches": [*active["layers"].get("patches", []), origin]}
            snapshot_id = self._snapshot(db, config, identities, reviewer, reason)
            db.execute("UPDATE project SET snapshot_id = ?", (snapshot_id,))
        return {"revision": expected + 1, "snapshot_id": snapshot_id}

    @staticmethod
    def _configuration_history(db, metadata):
        snapshots = _records(db, "SELECT * FROM snapshots ORDER BY snapshot_id", ("domain_versions", "layers"))
        domains = _records(db, "SELECT * FROM domains ORDER BY domain, version", ("value",))
        values = {f"{row['domain']}@{row['version']}": row["value"] for row in domains}
        for snapshot in snapshots:
            try:
                snapshot["base"] = {
                    name: values[f"{name}@{version}"] for name, version in snapshot["domain_versions"].items()
                }
            except KeyError as error:
                raise StateError(f"snapshot depends on a missing configuration domain: {error}") from error
        try:
            active = next(row for row in snapshots if row["snapshot_id"] == metadata["snapshot_id"])
        except StopIteration as error:
            raise StateError("project configuration snapshot is missing") from error
        return {**active}, snapshots, values

    def _artifact_path(self, path):
        relative = PurePosixPath(path)
        if (len(relative.parts) != 2 or relative.parts[0] != "artifacts"
                or relative.parts[1] == ".." or relative.as_posix() != path or any(c in path for c in "\\:")):
            raise StateError("registered paths must be relative files inside artifacts/")
        candidate = self.root.joinpath(*relative.parts)
        if candidate.resolve() != candidate:
            raise StateError("registered artifact points through a symlink or outside the project")
        return candidate

    def _integrity(self, artifact):
        try:
            path = self._artifact_path(artifact["relative_path"])
            if not path.is_file():
                return "missing"
            with path.open("rb") as source:
                if hashlib.file_digest(source, "sha256").hexdigest() != artifact["sha256"]:
                    return "modified"
        except (StateError, RuntimeError):
            return "unsafe_path"
        except OSError:
            return "unreadable"
        return None

    @staticmethod
    def _stages(mode, heads, decisions, stale, retired_revisions, open_tasks):
        result = {}
        for stage in STAGES:
            current = sorted(ref for ref, artifact in heads.items() if artifact["stage_id"] == stage)
            ready = [ref for ref in current if ref not in stale]
            primary = [ref for ref in ready if heads[ref]["kind"] == stage]
            history = [decision for decision in decisions if decision["stage_id"] == stage]
            prior = next((decision for decision in reversed(history) if decision["scope"] is None), None)
            waivers = {
                decision["scope"]: decision["decision_id"] for decision in history
                if decision["action"] == "skip" and decision["artifact_versions"] == ready
                and current == ready and retired_revisions.get(stage, 0) < decision["project_revision"]
            }
            required = [stage]
            if stage == "research" and "evidence" not in waivers:
                required.append("evidence")
            missing = sorted(set(required) - {heads[ref]["kind"] for ref in ready})
            if stage == "render_qc" and mode != "full":
                status = "inapplicable"
            elif current != ready or (prior and (
                prior["artifact_versions"] != ready
                or retired_revisions.get(stage, 0) >= prior["project_revision"]
            )):
                status = "stale"
            elif prior:
                status = {"approve": "approved", "reject": "rejected", "request_changes": "changes_requested"}[prior["action"]]
                if status == "approved" and missing:
                    status = "stale"
            elif primary:
                status = "pending_review"
            else:
                status = "pending_artifact"
            blockers = [task["task_id"] for task in open_tasks
                        if status != "inapplicable" and task["stage_id"] == stage and task["blocking"]]
            result[stage] = {"status": "blocked" if blockers else status,
                             "review_status": status, "blocking_tasks": blockers, "artifact_versions": ready,
                             "missing_kinds": missing, "waivers": waivers, "last_decision": prior}
        return result

    def _report(self, db, metadata):
        config, snapshots, domain_values = self._configuration_history(db, metadata)
        config["effective_platforms"] = {target: resolve_platform(config["base"], target)
                                         for target in config["base"]["platform"]["targets"]}
        artifacts = _records(db, "SELECT * FROM artifacts ORDER BY rowid",
                             ("dependencies", "configuration_dependencies"))
        decisions = _records(db, "SELECT * FROM decisions ORDER BY decision_id", ("artifact_versions",))
        tasks = _records(db, "SELECT * FROM manual_tasks ORDER BY task_id", ("output_versions",))
        task_history = _records(db, "SELECT * FROM manual_task_history ORDER BY event_id", ("record",))
        retirements = {f"{row['artifact_id']}@{row['version']}": row
                       for row in _records(db, "SELECT * FROM retirements")}
        retired_revisions = {}
        latest = {row["artifact_id"]: row["version"] for row in artifacts}
        heads, failures, known, invalid, missing = {}, [], set(), set(), []
        active_domains = {f"{name}@{version}" for name, version in config["domain_versions"].items()}
        for row in artifacts:
            ref = f"{row['artifact_id']}@{row['version']}"
            row["ref"] = ref
            if retirement := retirements.get(ref):
                row["retirement"] = retirement
                stage = row["stage_id"]
                retired_revisions[stage] = max(retired_revisions.get(stage, 0), retirement["project_revision"])
            if problem := self._integrity(row):
                failures.append({"artifact": ref, "path": row["relative_path"], "problem": problem})
            if ref not in retirements and row["version"] == latest[row["artifact_id"]]:
                heads[ref] = row
            absent = (set(row["dependencies"]) - known) | (set(row["configuration_dependencies"]) - domain_values.keys())
            if absent:
                missing.append({"artifact": ref, "dependencies": sorted(absent)})
            if problem or absent or ref not in heads or set(row["dependencies"]) & invalid or not (
                set(row["configuration_dependencies"]) <= active_domains
            ):
                invalid.add(ref)
            known.add(ref)
        eligible = {ref: artifact["stage_id"] for ref, artifact in heads.items() if ref not in invalid}
        mode = config["base"]["production"]["mode"]
        for task in tasks:
            task["applicable"] = task["stage_id"] != "render_qc" or mode == "full"
            task["blocking"] = bool(task["blocking"])
            task["requires_output"] = bool(task["requires_output"])
            task["invalid_outputs"] = [ref for ref in task["output_versions"]
                                       if eligible.get(ref) != task["stage_id"]]
            task["effective_status"] = task["status"]
            if task["status"] == "done" and task["requires_output"] and (
                task["invalid_outputs"] or not task["output_versions"]
            ):
                task["effective_status"] = "output_invalid"
        open_tasks = [task for task in tasks if task["effective_status"] in ("open", "output_invalid")]
        stages = self._stages(mode, heads, decisions, invalid, retired_revisions, open_tasks)
        creative_revision = self._creative_revision(db)
        if creative_revision is not None:
            for stage in set(KINDS.values()):
                entry = stages[stage]
                decision = entry["last_decision"]
                if decision and decision["project_revision"] < creative_revision and entry["review_status"] == "approved":
                    entry["review_status"] = "stale"
                    if entry["status"] == "approved":
                        entry["status"] = "stale"
            board_stage = stages["storyboard"]
            ready = set(board_stage["artifact_versions"])
            board = next((row for ref, row in heads.items() if ref in ready and row["kind"] == "storyboard"), None)
            if board and not any(heads[ref]["kind"] == "voice" for ref in ready):
                script = next((heads[ref] for ref in board["dependencies"] if ref in heads
                               and heads[ref]["kind"] == "script"), None)
                if script and script["ref"] not in invalid:
                    try:
                        spoken = has_speech(load_json(self._artifact_path(script["relative_path"])))
                    except (ValueError, KeyError, TypeError, OSError):
                        spoken = False
                    if spoken:
                        board_stage["missing_kinds"].append("voice")
        registered = {row["relative_path"] for row in artifacts}
        unregistered = sorted(f"artifacts/{path.name}" for path in self.artifacts.iterdir()
                              if f"artifacts/{path.name}" not in registered) if self.artifacts.is_dir() else []
        report = {
            **metadata, "schema_version": SCHEMA_VERSION, "configuration": config,
            "creative_contract": 1 if creative_revision is not None else None,
            "configuration_history": snapshots, "artifacts": artifacts, "decisions": decisions, "stages": stages,
            "stale_artifacts": sorted(invalid & heads.keys()),
            "rejected_artifacts": sorted(ref for stage in stages.values() if stage["review_status"] == "rejected"
                                         for ref in stage["artifact_versions"]),
            "integrity_failures": failures, "missing_dependencies": missing,
            "manual_tasks": tasks, "open_manual_tasks": open_tasks, "manual_task_history": task_history,
            "retired_artifacts": sorted(retirements),
            "unregistered_files": unregistered,
        }
        report["production_errors"] = {}
        report["render_technical"] = None
        if creative_revision is not None:
            for stage in PRODUCTION:
                approved = stages[stage]["status"] == "approved"
                preview = stage == "render_qc" and stages[stage]["status"] == "pending_review"
                if not (approved or preview):
                    continue
                try:
                    comparison = self._check_production_gate(stage, report, approving=approved)
                    if stage == "render_qc":
                        report["render_technical"] = comparison
                except StateError as error:
                    if approved:
                        stages[stage]["status"] = stages[stage]["review_status"] = "stale"
                    report["production_errors"][stage] = str(error)
        return report

    @staticmethod
    def _next(report):
        for stage, entry in report["stages"].items():
            status = entry["status"]
            if status == "blocked":
                return {"stage": stage, "action": "manual_task", "task_id": entry["blocking_tasks"][0]}
            if status in ("approved", "inapplicable"):
                continue
            if status == "pending_review" and entry["missing_kinds"]:
                action = "supply_required_artifacts"
            else:
                action = {"pending_review": "review", "pending_artifact": "create_artifact",
                          "stale": "repair_or_review", "rejected": "revise", "changes_requested": "revise"}[status]
            return {"stage": stage, "action": action, "missing_kinds": entry["missing_kinds"]}
        return {"action": "checkpoints_complete"}

    def status(self, *, validate=False):
        with self._open() as db:
            if validate:
                if db.execute("PRAGMA quick_check").fetchone()[0] != "ok" or db.execute("PRAGMA foreign_key_check").fetchone():
                    raise StateError("SQLite project failed integrity checks")
            report = self._report(db, self._metadata(db))
            return {**report, "next": self._next(report)}

    @staticmethod
    def _check_stage(report, stage):
        if stage not in STAGES:
            raise StateError(f"unknown stage {stage!r}")
        if report["stages"][stage]["status"] == "inapplicable":
            raise StateError(f"stage {stage} is inapplicable in this production mode")
        for current, entry in report["stages"].items():
            if current == stage:
                return entry
            if entry["status"] not in ("approved", "inapplicable"):
                raise StateError(f"stage {current} must be approved before {stage}")

    def _check_creative_artifact(self, source, kind, stage, dependencies, domains, report):
        if KINDS[kind] != stage:
            raise StateError(f"creative kind {kind} belongs to stage {KINDS[kind]}")
        inputs = {}
        required = {"script": {"research"}, "storyboard": {"script", "direction"}, "voice": {"script"}}
        try:
            doc = load_json(source)
            if doc.get("kind") != kind:
                raise CreativeError(f"JSON kind must match registered kind {kind}")
            for row in report["artifacts"]:
                upstream = row["kind"]
                if row["ref"] not in dependencies or upstream not in KINDS:
                    continue
                if upstream in inputs:
                    raise CreativeError(f"choose one exact {upstream} dependency")
                inputs[upstream] = load_json(self._artifact_path(row["relative_path"]))
                if inputs[upstream].get("kind") != upstream:
                    raise CreativeError(f"dependency {row['ref']} needs a creative {upstream} JSON version")
            if missing := required.get(kind, set()) - inputs.keys():
                raise CreativeError(f"declare exact dependencies for {', '.join(sorted(missing))}")
            if doc.get("schema_version") == 2 and kind == "research":
                brief = report["stages"]["brief"]
                brief_refs = {row["ref"] for row in report["artifacts"] if row["kind"] == "brief"
                              and row["ref"] in brief["artifact_versions"]}
                if brief["status"] != "approved" or not brief_refs.intersection(dependencies):
                    raise CreativeError("declare the exact approved brief dependency")
            validate_creative(doc, inputs=inputs, config=report["configuration"]["base"])
            if missing_domains := required_domains(doc) - {ref.split("@")[0] for ref in domains}:
                raise CreativeError(f"declare current domain references for {', '.join(sorted(missing_domains))}")
        except (ValueError, KeyError, TypeError) as error:
            raise StateError(f"creative {kind}: {error}") from error
        return doc

    def _check_creative_gate(self, stage, action, scope, kinds, report):
        if stage not in KINDS.values() or not report["creative_contract"]:
            return
        documents = {}
        reviewed = report["stages"][stage]["artifact_versions"]
        for row in report["artifacts"]:
            if row["ref"] in reviewed and row["kind"] in KINDS:
                kind = row["kind"]
                if kind in documents:
                    raise StateError(f"review a single current creative {kind} artifact")
                documents[kind] = self._check_creative_artifact(
                    self._artifact_path(row["relative_path"]), kind, stage, row["dependencies"],
                    row["configuration_dependencies"], report,
                )
        if stage == "research" and "research" in documents:
            factual = documents["research"]["content_type"] in ("factual", "mixed")
            if factual and action == "skip" and scope == "evidence":
                raise StateError("factual and mixed stories require evidence")
            if factual and action == "approve" and not documents.get("evidence", {}).get("claims"):
                raise StateError("factual and mixed stories require a populated evidence claim ledger")
        if stage == "storyboard" and "storyboard" in documents:
            storyboard = next(row for row in report["artifacts"] if row["ref"] in reviewed
                              and row["kind"] == "storyboard")
            script = next(row for row in report["artifacts"] if row["ref"] in storyboard["dependencies"]
                          and row["kind"] == "script")
            if action == "approve" and has_speech(load_json(self._artifact_path(script["relative_path"]))):
                if "voice" not in kinds:
                    raise StateError("storyboard approval requires a voice package for spoken scripts")
                voice = next(row for row in report["artifacts"] if row["ref"] in reviewed and row["kind"] == "voice")
                if script["ref"] not in voice["dependencies"]:
                    raise StateError("voice and storyboard must use the same exact script version")

    def _check_production_artifact(self, source, kind, dependencies, domains, report, *, approving=False):
        required = PRODUCTION[kind][1]
        if missing := required - {reference.split("@")[0] for reference in domains}:
            raise StateError(f"production {kind} requires current domains: {', '.join(sorted(missing))}")
        try:
            document = load_json(source)
            if document.get("kind") != kind:
                raise ValueError(f"JSON kind must match registered kind {kind}")
            artifacts = {artifact["ref"]: artifact for artifact in report["artifacts"]}
            stale = set(report["stale_artifacts"])
            registered = {}
            inputs = {}
            upstream = {}
            for ref in dependencies:
                row = artifacts[ref]
                if ref in stale or row.get("retirement"):
                    raise ValueError(f"unusable dependency {ref}")
                registered[ref] = row
                if row["kind"] in {"script", "storyboard", "voice", "post", "package"}:
                    if row["kind"] in inputs:
                        raise ValueError(f"choose one exact {row['kind']} dependency")
                    inputs[row["kind"]] = load_json(self._artifact_path(row["relative_path"]))
                    upstream[row["kind"]] = row
            if kind == "post" and {"script", "storyboard"} <= upstream.keys():
                script_ref = upstream["script"]["ref"]
                if script_ref not in upstream["storyboard"]["dependencies"] or (
                    "voice" in upstream and script_ref not in upstream["voice"]["dependencies"]
                ):
                    raise ValueError("post, storyboard and voice must use the same exact script")
            if kind == "render_qc" and "package" in upstream:
                post = next(artifacts[ref] for ref in upstream["package"]["dependencies"]
                            if artifacts[ref]["kind"] == "post")
                inputs["post"] = load_json(self._artifact_path(post["relative_path"]))
            tasks = {task["task_id"]: task for task in report["manual_tasks"]}
            return validate_production(document, inputs, report["configuration"]["base"], registered=registered,
                                       tasks=tasks, approving=approving)
        except (ValueError, KeyError, TypeError, OSError, StopIteration) as error:
            raise StateError(f"production {kind}: {error}") from error

    def _check_production_gate(self, stage, report, *, approving=True):
        reviewed = report["stages"][stage]["artifact_versions"]
        documents = [row for row in report["artifacts"] if row["kind"] == stage and row["ref"] in reviewed]
        if len(documents) != 1:
            raise StateError(f"review one structured production {stage} artifact")
        row = documents[0]
        return self._check_production_artifact(self._artifact_path(row["relative_path"]), stage, row["dependencies"],
                                               row["configuration_dependencies"], report, approving=approving)

    def record(self, expected, artifact_id, kind, stage, source, depends=(), domains=()):
        _id(artifact_id, "artifact ID")
        if not re.fullmatch(r"[a-z0-9]+(?:[-_][a-z0-9]+)*", kind) or len(kind) > 64:
            raise StateError("artifact kind must use lowercase letters, digits, hyphens or underscores")
        dependencies = _references(depends, "artifact dependency")
        configuration_dependencies = _references(domains, "configuration dependency")
        with self._mutation(expected) as (db, metadata):
            report = self._report(db, metadata)
            self._check_stage(report, stage)
            if report["creative_contract"] and kind in PRODUCTION and kind != stage:
                raise StateError(f"production kind {kind} belongs to stage {kind}")
            if report["creative_contract"] and (
                (kind == "media" and stage != "post") or (kind == "supplied-render" and stage != "render_qc")
            ):
                raise StateError("media belongs to post and supplied-render belongs to render_qc")
            versions = {row["ref"]: row for row in report["artifacts"]}
            heads = {row["artifact_id"]: row["ref"] for row in versions.values()}
            stale = set(report["stale_artifacts"])
            if report["creative_contract"] and kind in KINDS and any(
                row["artifact_id"] != artifact_id and row["kind"] == kind and row["stage_id"] == stage
                and heads[row["artifact_id"]] == row["ref"] and "retirement" not in row
                for row in versions.values()
            ):
                raise StateError(f"register a new version under the current creative {kind} ID or retire it first")
            prior = [row for row in versions.values() if row["artifact_id"] == artifact_id]
            if prior and (prior[-1]["stage_id"], prior[-1]["kind"]) != (stage, kind):
                raise StateError("artifact kind and stage must match its original version")
            pending = list(dependencies)
            checked = set()
            while pending:
                dependency = pending.pop()
                if dependency in checked:
                    continue
                checked.add(dependency)
                if dependency.split("@", 1)[0] == artifact_id:
                    raise StateError("self-dependency or artifact dependency cycle")
                row = versions.get(dependency)
                if row is None or "retirement" in row or dependency in stale or heads[row["artifact_id"]] != dependency:
                    raise StateError(f"artifact dependency {dependency} is missing, retired, superseded, or stale")
                if STAGES.index(row["stage_id"]) > STAGES.index(stage):
                    raise StateError(f"artifact dependency {dependency} belongs to a later checkpoint")
                pending.extend(row["dependencies"])
            current_domains = {f"{name}@{version}" for name, version in
                               report["configuration"]["domain_versions"].items()}
            if absent := set(configuration_dependencies) - current_domains:
                raise StateError(f"configuration dependency is missing or superseded: {', '.join(sorted(absent))}")
            version = len(prior) + 1
            source = Path(source)
            if not source.is_file():
                raise StateError("artifact source must be an existing file")
            suffix = source.suffix.lower()
            suffix = suffix if re.fullmatch(r"\.[a-z0-9]{1,12}", suffix) else ""
            relative_path = f"artifacts/artifact-{artifact_id}-v{version}-{uuid4().hex}{suffix}"
            target = self._artifact_path(relative_path)
            digest = hashlib.sha256()
            with source.open("rb") as input_file, target.open("xb") as output:
                for chunk in iter(lambda: input_file.read(1024 * 1024), b""):
                    digest.update(chunk)
                    output.write(chunk)
                output.flush()
                os.fsync(output.fileno())
            if report["creative_contract"] and kind in KINDS:
                try:
                    self._check_creative_artifact(target, kind, stage, dependencies, configuration_dependencies, report)
                except StateError:
                    target.unlink()
                    raise
            if report["creative_contract"] and kind in {*PRODUCTION, "media", "supplied-render"}:
                try:
                    if kind in PRODUCTION:
                        self._check_production_artifact(target, kind, dependencies, configuration_dependencies, report)
                    elif target.stat().st_size == 0:
                        raise StateError("registered media must contain an actual supplied file")
                    elif kind == "supplied-render":
                        with target.open("rb") as media:
                            header = media.read(256)
                        iso_video = target.suffix in (".mp4", ".mov") and header[4:8] == b"ftyp"
                        webm = target.suffix == ".webm" and header.startswith(b"\x1a\x45\xdf\xa3") and b"webm" in header
                        if not (iso_video or webm):
                            raise StateError("supplied render must be an MP4, MOV with ftyp, or WebM container")
                except StateError:
                    target.unlink()
                    raise
            now = _now()
            db.execute("INSERT INTO artifacts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (artifact_id, version, kind, stage, relative_path, digest.hexdigest(), now,
                        _encode(dependencies), _encode(configuration_dependencies)))
        return {"revision": expected + 1, "artifact_id": artifact_id, "version": version, "kind": kind,
                "stage_id": stage, "relative_path": relative_path, "sha256": digest.hexdigest(),
                "created_at": now, "dependencies": dependencies,
                "configuration_dependencies": configuration_dependencies}

    def retire(self, expected, artifact, reviewer, reason, *, confirmed=False):
        self._confirmation(reviewer, confirmed, reason, needs_reason=True)
        reference, = _references([artifact], "artifact version")
        artifact_id, version = reference.split("@")
        with self._mutation(expected) as (db, _):
            head = db.execute("SELECT MAX(version) FROM artifacts WHERE artifact_id = ?", (artifact_id,)).fetchone()[0]
            if head is None or str(head) != version or db.execute(
                "SELECT 1 FROM retirements WHERE artifact_id = ? AND version = ?", (artifact_id, head)
            ).fetchone():
                raise StateError(f"artifact {reference} is not an active current version")
            db.execute("INSERT INTO retirements VALUES (?, ?, ?, ?, ?, ?)",
                       (artifact_id, head, reviewer, reason, _now(), expected))
        return {"revision": expected + 1, "retired_artifact": reference}

    def decide(self, expected, stage, action, artifacts, reviewer, *, confirmed=False, reason=None, scope=None):
        if action not in ACTIONS:
            raise StateError(f"unknown decision {action!r}")
        self._confirmation(reviewer, confirmed, reason, needs_reason=action != "approve")
        reviewed = _references(artifacts, "artifact version")
        with self._mutation(expected) as (db, metadata):
            report = self._report(db, metadata)
            entry = self._check_stage(report, stage)
            if action == "approve" and entry["blocking_tasks"]:
                raise StateError(f"resolve blocking manual tasks first: {', '.join(entry['blocking_tasks'])}")
            if any(row["ref"] in report["stale_artifacts"] and row["stage_id"] == stage for row in report["artifacts"]):
                raise StateError("resolve stale artifacts or integrity failures before recording a decision")
            if not reviewed or reviewed != entry["artifact_versions"]:
                raise StateError(f"review set must match all current stage artifacts: {entry['artifact_versions']}")
            kinds = {row["kind"] for row in report["artifacts"] if row["ref"] in reviewed}
            if action == "skip":
                if scope not in OPTIONAL_SCOPES.get(stage, set()) or scope in kinds or stage not in kinds:
                    raise StateError("skip requires an applicable optional scope with a primary artifact and no artifact for that scope")
            elif scope is not None:
                raise StateError("scope is only supported for skip decisions")
            if action == "approve" and entry["missing_kinds"]:
                raise StateError(f"supply required artifacts first: {', '.join(entry['missing_kinds'])}")
            if action in ("approve", "skip"):
                self._check_creative_gate(stage, action, scope, kinds, report)
            if action == "approve" and report["creative_contract"] and stage in PRODUCTION:
                self._check_production_gate(stage, report)
            decision_id = db.execute(
                """INSERT INTO decisions(stage_id, action, scope, reviewer, reason, decided_at, project_revision,
                   artifact_versions) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (stage, action, scope, reviewer, reason, _now(), expected, _encode(reviewed)),
            ).lastrowid
        return {"revision": expected + 1, "decision_id": decision_id, "action": action,
                "artifact_versions": reviewed}

    @staticmethod
    def _task_history(db, task, revision, timestamp, *, reviewer=None, origin="user"):
        db.execute(
            """INSERT INTO manual_task_history(task_id, project_revision, recorded_at, reviewer, origin, record)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (task["task_id"], revision, timestamp, reviewer, origin, _encode(task)),
        )

    def manual_task(self, expected, task_id, stage, capability, reason, next_action, *,
                    status="open", outputs=(), blocking=None, requires_output=None,
                    completion_note=None, reviewer=None, confirmed=False):
        _id(task_id, "task ID")
        if status not in ("open", "done", "waived") or not all(
            value and value.strip() for value in (capability, reason, next_action)
        ):
            raise StateError("manual task needs a valid status, capability, reason, and next action")
        output_versions = _references(outputs, "manual task output")
        with self._mutation(expected) as (db, metadata):
            report = self._report(db, metadata)
            if stage not in STAGES or report["stages"][stage]["status"] == "inapplicable":
                raise StateError("manual task must use an applicable stage")
            existing = next((task for task in report["manual_tasks"] if task["task_id"] == task_id), None)
            if existing:
                if (stage != existing["stage_id"]
                        or blocking is not None and blocking != existing["blocking"]
                        or requires_output is not None and requires_output != existing["requires_output"]):
                    raise StateError("manual task stage and requirements are fixed after creation")
                blocking = existing["blocking"]
                requires_output = existing["requires_output"]
            else:
                blocking = bool(blocking)
                requires_output = bool(output_versions) if requires_output is None else requires_output
            if status == "waived" and blocking:
                self._confirmation(reviewer, confirmed, reason, needs_reason=True)
            if status == "done":
                if requires_output and not output_versions:
                    raise StateError("this task requires at least one registered output")
                if not requires_output and not (completion_note and completion_note.strip()):
                    raise StateError("completion without a required artifact needs a completion note")
            eligible = set(report["stages"][stage]["artifact_versions"])
            if invalid := set(output_versions) - eligible:
                raise StateError(f"invalid output versions for {stage}: {', '.join(sorted(invalid))}; "
                                 "use current, intact, non-stale versions from this stage")
            now = _now()
            task = {
                "task_id": task_id, "stage_id": stage, "capability": capability, "reason": reason,
                "next_action": next_action, "status": status, "output_versions": output_versions,
                "created_at": existing["created_at"] if existing else now, "updated_at": now,
                "blocking": blocking, "requires_output": requires_output, "completion_note": completion_note,
            }
            db.execute(
                """INSERT INTO manual_tasks (
                    task_id, stage_id, capability, reason, next_action, status, output_versions,
                    created_at, updated_at, blocking, requires_output, completion_note)
                   VALUES (:task_id, :stage_id, :capability, :reason, :next_action, :status, :output_versions,
                           :created_at, :updated_at, :blocking, :requires_output, :completion_note)
                   ON CONFLICT(task_id) DO UPDATE SET capability=excluded.capability, reason=excluded.reason,
                   next_action=excluded.next_action, status=excluded.status, output_versions=excluded.output_versions,
                   updated_at=excluded.updated_at, completion_note=excluded.completion_note""",
                {**task, "output_versions": _encode(output_versions)},
            )
            self._task_history(db, task, expected, now, reviewer=reviewer if confirmed else None)
        return {"revision": expected + 1, "task_id": task_id, "status": status}
