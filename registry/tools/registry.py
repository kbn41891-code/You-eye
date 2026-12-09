#!/usr/bin/env python3
"""AI Capability Registry: validate, list, search and summarize entries.

Usage:
  registry.py validate
  registry.py summary
  registry.py list [--category C] [--capability CAP] [--access TYPE] [--role R]
                   [--hardware H] [--status S] [--commercial yes|no|conditional|unknown]
                   [--feeds CATEGORY]   (knowledge sources that help that kind of work)
  registry.py show <id>
"""
import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
ENTRIES = ROOT / "entries"

KINDS = {"model_family", "model", "agent", "tool", "service",
         "dataset", "knowledge_base", "documentation"}
CATEGORIES = {"text", "code", "image", "audio", "video", "3d", "simulation",
              "testing", "automation", "provider",
              "knowledge", "retrieval", "vision", "engine", "design",
              "storage", "database"}
ROLES = {"think_tank", "innovation", "development", "research", "testing",
         "assets", "in_game"}
ACCESS_TYPES = {"hosted_free", "hosted_paid", "open_weight", "free_software",
                "paid_software", "open_data", "trial"}
CONNECTIONS = {"api", "local_runtime", "library", "cli", "gui", "ide_extension",
               "download", "website"}
HARDWARE = {"hosted", "none", "cpu", "consumer_gpu", "high_vram_gpu", "multi_gpu",
            "varies_by_size", "unknown"}
COMMERCIAL = {"yes", "no", "conditional", "unknown"}
STATUSES = {"unverified", "passed", "unresolved"}
CAPABILITIES = {
    # text / reasoning
    "reasoning", "research", "math", "long_context", "multimodal", "tool_use",
    "retrieval", "creative_writing", "dialogue", "lightweight",
    # code
    "code_generation", "code_review", "debugging", "refactoring",
    "autonomous_coding", "repo_editing", "computer_control",
    # image
    "image_generation", "image_editing", "inpainting", "upscaling",
    "image_understanding", "workflow_automation", "character_consistency",
    "textures", "sprites",
    # audio
    "speech_recognition", "speech_alignment", "tts", "voice_cloning",
    "voice_conversion", "music_generation", "song_generation", "sfx_generation",
    "stem_separation", "noise_removal",
    # video / animation
    "text_to_video", "image_to_video", "image_animation", "facial_animation",
    "lip_sync", "frame_interpolation",
    # 3d
    "image_to_3d", "text_to_3d", "pbr_materials", "mesh_editing",
    "auto_rigging", "motion_generation", "scene_assembly", "retopology",
    "texturing_3d", "photogrammetry", "gaussian_splatting", "motion_capture",
    # more image / audio / video
    "image_conditioning", "lora_training", "background_removal", "sprite_editing",
    "vector_graphics", "procedural_materials", "video_to_audio", "audio_to_midi",
    "midi_generation", "voice_activity_detection", "audio_editing", "adaptive_audio",
    "retro_sfx", "video_processing", "video_recording",
    # knowledge (understanding that feeds other work)
    "world_facts", "reference_data", "reference_images", "history_reference",
    "mythology_folklore", "narrative_knowledge", "research_papers", "geography",
    "terrain_data", "climate_data", "species_data", "anatomy", "anthropometry",
    "mocap_data", "materials_data", "math_solving", "texture_library",
    "model_library", "asset_library", "icon_library", "fonts", "sound_library",
    "music_reference", "programming_knowledge", "api_docs", "game_design_knowledge",
    "game_database", "accessibility_guidelines", "localization", "names_data",
    # retrieval
    "web_search", "web_crawling", "document_parsing", "ocr", "embeddings",
    "reranking", "vector_search", "image_text_matching",
    # vision
    "visual_qa", "object_detection", "segmentation", "depth_estimation",
    "pose_estimation", "ui_parsing",
    # simulation / in-game intelligence / design
    "physics_simulation", "rigid_body", "navigation", "agent_based_modeling",
    "game_theory", "reinforcement_learning", "multi_agent_rl", "behavior_trees",
    "npc_ai", "procedural_generation", "noise", "narrative_scripting",
    # engines
    "game_engine", "rendering_2d", "rendering_3d", "multiplayer_networking",
    # testing
    "e2e_testing", "unit_testing", "static_analysis", "fuzzing",
    "performance_profiling", "graphics_debugging", "load_testing",
    "visual_regression", "game_automation", "code_parsing", "code_search",
    # automation / orchestration
    "browser_automation", "gui_automation", "multi_agent_orchestration",
    "workflow_orchestration", "distributed_compute", "tool_protocol",
    # storage / databases
    "file_storage", "ai_readable_memory", "dataset_hosting", "versioned", "object_storage", "s3_api", "webdav", "e2e_encryption",
    "sql_database", "document_database", "key_value", "backup",
}
REPORTS = {"official", "multiple", "single", "conflicting"}
PERMANENCE = {"permanent_free", "trial", "promotional", "conditional", "unknown"}
API_LEVELS = {"official", "unofficial", "none", "unknown"}
AUTOMATION = {"possible", "limited", "not_possible", "unknown"}
REQUIRED = ("id", "name", "kind", "category", "capabilities", "access",
            "hardware", "license", "verification")


def _yn(v):
    # YAML 1.1 reads bare yes/no as booleans; map them back.
    return {True: "yes", False: "no"}.get(v, v) if isinstance(v, bool) else v


def normalize(e):
    """Expand the compact entry forms into the full form (see SCHEMA.md)."""
    acc = []
    for a in e.get("access", []):
        if isinstance(a, str):  # "type/connection"
            t, _, c = a.partition("/")
            a = {"type": t, "connection": c}
        acc.append(a)
    e["access"] = acc
    lic = e.get("license")
    if isinstance(lic, list):  # [reported, commercial_use]
        lic = {"reported": lic[0], "commercial_use": lic[1] if len(lic) > 1 else "unknown"}
    if isinstance(lic, dict):
        lic["commercial_use"] = _yn(lic.get("commercial_use"))
        e["license"] = lic
    # Every entry starts unverified unless evidence says otherwise.
    e.setdefault("verification", {"status": "unverified", "last_checked": None, "evidence": None})
    if "roles" in e:
        e["platform_roles"] = e.pop("roles")
    return e


def load():
    entries = []
    for path in sorted(ENTRIES.glob("*.yaml")):
        data = yaml.safe_load(path.read_text()) or []
        for e in data:
            e = normalize(e)
            e["_file"] = path.name
            entries.append(e)
    return entries


def validate(entries):
    errors = []
    seen = {}
    for e in entries:
        where = f"{e.get('_file')}:{e.get('id', '?')}"
        for f in REQUIRED:
            if f not in e:
                errors.append(f"{where}: missing '{f}'")
        if "id" in e:
            if e["id"] in seen:
                errors.append(f"{where}: duplicate id (also in {seen[e['id']]})")
            seen[e["id"]] = e["_file"]
        if e.get("kind") not in KINDS:
            errors.append(f"{where}: bad kind {e.get('kind')!r}")
        if e.get("category") not in CATEGORIES:
            errors.append(f"{where}: bad category {e.get('category')!r}")
        for c in e.get("capabilities", []):
            if c not in CAPABILITIES:
                errors.append(f"{where}: unknown capability {c!r}")
        for f in e.get("feeds", []):
            if f not in CATEGORIES:
                errors.append(f"{where}: unknown feeds category {f!r}")
        for r in e.get("platform_roles", []):
            if r not in ROLES:
                errors.append(f"{where}: unknown role {r!r}")
        for a in e.get("access", []):
            if a.get("type") not in ACCESS_TYPES:
                errors.append(f"{where}: bad access type {a.get('type')!r}")
            if a.get("connection") not in CONNECTIONS:
                errors.append(f"{where}: bad connection {a.get('connection')!r}")
        if e.get("hardware") not in HARDWARE:
            errors.append(f"{where}: bad hardware {e.get('hardware')!r}")
        lic = e.get("license") or {}
        if lic.get("commercial_use") not in COMMERCIAL:
            errors.append(f"{where}: bad license.commercial_use {lic.get('commercial_use')!r}")
        if "report" in e and e["report"] not in REPORTS:
            errors.append(f"{where}: bad report {e['report']!r}")
        if e.get("category") in ("storage", "database"):
            st_ = e.get("storage")
            if not isinstance(st_, dict):
                errors.append(f"{where}: storage/database entries need a 'storage' block")
            else:
                gb = st_.get("advertised_free_gb")
                if gb is not None and not isinstance(gb, (int, float)):
                    errors.append(f"{where}: advertised_free_gb must be a number or null")
                if st_.get("permanence") not in PERMANENCE:
                    errors.append(f"{where}: bad storage.permanence {st_.get('permanence')!r}")
                if st_.get("api") not in API_LEVELS:
                    errors.append(f"{where}: bad storage.api {st_.get('api')!r}")
                if st_.get("automation") not in AUTOMATION:
                    errors.append(f"{where}: bad storage.automation {st_.get('automation')!r}")
                if not isinstance(st_.get("counts_toward_target"), bool):
                    errors.append(f"{where}: storage.counts_toward_target must be true/false")
                if e["category"] == "database" and st_.get("counts_toward_target"):
                    errors.append(f"{where}: database capacity never counts toward the file-storage target")
        v = e.get("verification") or {}
        st = v.get("status")
        if st not in STATUSES:
            errors.append(f"{where}: bad verification.status {st!r}")
        if st == "passed" and not v.get("evidence"):
            errors.append(f"{where}: status 'passed' requires evidence")
    return errors


def matches(e, a):
    if a.category and e["category"] != a.category:
        return False
    if a.capability and a.capability not in e["capabilities"]:
        return False
    if a.access and a.access not in {x["type"] for x in e["access"]}:
        return False
    if a.role and a.role not in e.get("platform_roles", []):
        return False
    if a.hardware and e["hardware"] != a.hardware:
        return False
    if a.status and e["verification"]["status"] != a.status:
        return False
    if a.commercial and e["license"]["commercial_use"] != a.commercial:
        return False
    if a.feeds and a.feeds not in e.get("feeds", []):
        return False
    return True


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    sub.add_parser("summary")
    ls = sub.add_parser("list")
    for flag in ("category", "capability", "access", "role", "hardware", "status",
                 "commercial", "feeds"):
        ls.add_argument(f"--{flag}")
    sh = sub.add_parser("show")
    sh.add_argument("id")
    a = p.parse_args()

    entries = load()
    errors = validate(entries)
    if a.cmd == "validate":
        for err in errors:
            print("ERROR", err)
        print(f"{len(entries)} entries, {len(errors)} errors")
        return 1 if errors else 0
    if errors:
        print(f"Registry has {len(errors)} validation errors; run 'validate'.", file=sys.stderr)
        return 1

    if a.cmd == "summary":
        from collections import Counter
        print(f"Total entries: {len(entries)}")
        for label, key in (("By category", lambda e: [e["category"]]),
                           ("By kind", lambda e: [e["kind"]]),
                           ("By access type", lambda e: sorted({x["type"] for x in e["access"]})),
                           ("By verification status", lambda e: [e["verification"]["status"]]),
                           ("By commercial use (reported)", lambda e: [e["license"]["commercial_use"]])):
            c = Counter(k for e in entries for k in key(e))
            print(f"\n{label}:")
            for k, n in c.most_common():
                print(f"  {k:<16} {n}")
        return 0

    if a.cmd == "list":
        rows = [e for e in entries if matches(e, a)]
        for e in rows:
            acc = ",".join(sorted({x["type"] for x in e["access"]}))
            print(f"{e['id']:<22} {e['category']:<6} {e['kind']:<13} {e['hardware']:<15} "
                  f"{acc:<36} {e['verification']['status']}")
        print(f"({len(rows)} entries)")
        return 0

    if a.cmd == "show":
        for e in entries:
            if e["id"] == a.id:
                e = {k: v for k, v in e.items() if k != "_file"}
                print(yaml.safe_dump(e, sort_keys=False, allow_unicode=True))
                return 0
        print(f"No entry {a.id!r}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
