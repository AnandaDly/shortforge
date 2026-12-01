"""Reproduce the bundled Blueprint packages with synthetic fixture approvals."""

import argparse
import json
from pathlib import Path
import sys


BUNDLE = Path(__file__).resolve().parents[1] / "skills" / "shortforge"
sys.path.insert(0, str(BUNDLE / "scripts"))

from configuration import load_json, resolve
from production_export import export_package, validate_manifest, validate_project_package
from project_state import Project


EXAMPLES = BUNDLE / "assets" / "examples"


def fixture(name):
    directory = EXAMPLES / name
    docs = {path.stem: load_json(path) for path in directory.glob("*.json")}
    return directory, docs, resolve(video=docs.pop("video", None))


class GuidedProject:
    def __init__(self, directory, name, mode="blueprint"):
        self.workspace = Path(directory)
        self.example, self.docs, _ = fixture(name)
        video = self.workspace / "settings.json"
        overrides = self.example / "video.json"
        settings = load_json(overrides) if overrides.is_file() else {"config": {}}
        settings["config"]["production"] = {"mode": mode}
        video.write_text(json.dumps(settings), encoding="utf-8")
        self.project = Project(directory, "demo")
        self.project.initialize(0, video=video)
        source = self.workspace / "brief.txt"
        source.write_text((self.example / "BRIEF.md").read_text(encoding="utf-8"), encoding="utf-8")
        self.record("brief", source=source)
        self.approve("brief", "brief")
        self.record("research", deps=["brief@1"], domains=["content", "audience"])
        research = ["research"]
        if "evidence" in self.docs:
            self.record("evidence", "research")
            research.append("evidence")
        else:
            self.project.decide(self.revision, "research", "skip", ["research@1"], "Synthetic Blueprint fixture",
                                confirmed=True, reason="Non-factual premise", scope="evidence")
        self.approve("research", *research)
        self.record("script", deps=[f"{name}@1" for name in research],
                    domains=["content", "audience", "editing", "platform", "voice"])
        self.approve("script", "script")
        self.record("direction", domains=["visual"])
        self.approve("direction", "direction")
        storyboard = ["script@1", "direction@1"]
        approved = ["storyboard", "voice"]
        if "continuity" in self.docs:
            self.record("continuity", "storyboard", domains=["visual"])
            approved.append("continuity")
            storyboard.append("continuity@1")
        self.record("storyboard", deps=storyboard, domains=["editing", "platform", "visual"])
        self.record("voice", "storyboard", deps=["script@1"], domains=["voice"])
        self.approve("storyboard", *approved)

    @property
    def revision(self):
        return self.project.status()["revision"]

    def record(self, kind, stage=None, *, deps=(), domains=(), source=None, id_=None):
        self.project.record(self.revision, id_ or kind, kind, stage or kind, source or self.example / f"{kind}.json",
                            deps, [f"{domain}@1" for domain in domains])

    def approve(self, stage, *ids):
        self.project.decide(self.revision, stage, "approve", [f"{id_}@1" for id_ in ids],
                            "Synthetic Blueprint fixture", confirmed=True)

    def post(self, *, source=None, media=()):
        self.record("post", source=source, deps=["script@1", "storyboard@1", "voice@1", *media],
                    domains=["audio", "captions", "editing", "platform", "production", "visual"])

    def package(self, source=None):
        self.record("package", source=source, deps=["post@1"], domains=["captions", "editing", "platform", "visual"])

    def save(self, name, record):
        path = self.workspace / f"{name}.json"
        path.write_text(json.dumps(record), encoding="utf-8")
        return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("example", choices=("science-documentary", "stickman-explainer", "horror-storytelling"))
    parser.add_argument("--output", required=True, type=Path, help="fresh directory for the synthetic demo")
    args = parser.parse_args()
    output = args.output.absolute()
    try:
        if ".." in output.parts or output.resolve() != output or output.is_relative_to(BUNDLE):
            raise ValueError("choose a fresh directory outside the installed bundle, without symlinks or traversal")
        output.mkdir()
        workflow = GuidedProject(output, args.example)
        workflow.post()
        workflow.approve("post", "post")
        workflow.package()
        workflow.approve("package", "package")
        resolved = workflow.project.status()["configuration"]["base"]
        (output / "resolved.json").write_text(json.dumps(resolved, indent=2) + "\n", encoding="utf-8")
        handoff = output / "handoff"
        export_package(workflow.project, handoff)
        manifest = validate_manifest(handoff)
        validate_project_package(workflow.project, manifest)
    except (OSError, ValueError) as error:
        parser.exit(1, f"ShortForge example: {error}\n")
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"Synthetic Blueprint fixture: {len(manifest['files'])} exported files in {handoff}")


if __name__ == "__main__":
    main()
