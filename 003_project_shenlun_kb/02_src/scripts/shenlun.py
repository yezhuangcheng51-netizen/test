"""CLI for the 人民日报申论知识库 Harness."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[2]
MODULES = ROOT / "02_src" / "modules"
if str(MODULES) not in sys.path:
    sys.path.insert(0, str(MODULES))

from project_skills.dashscope_embedding.skill import DashscopeEmbeddingSkill
from project_skills.deepseek_extract.skill import DeepSeekExtractSkill
from project_skills.feedback_evolve.skill import FeedbackEvolveSkill
from project_skills.hybrid_search.skill import HybridSearchSkill
from project_skills.markdown_convert_adapter.skill import MarkdownConvertAdapterSkill
from project_skills.obsidian_export.skill import ObsidianExportSkill
from project_skills.people_daily_discover.skill import PeopleDailyDiscoverSkill
from project_skills.people_daily_ingest.skill import PeopleDailyIngestSkill
from shenlun_gui.services import SearchService
from shenlun_harness.agent import WorkflowEngine
from shenlun_harness.config import AppConfig
from shenlun_harness.models import ModelRouter
from shenlun_harness.registry import ToolRegistry
from shenlun_harness.store import MemoryStore


def load_config() -> AppConfig:
    config_path = ROOT / "02_src" / "configs" / "default_config.json"
    return AppConfig.from_json(config_path) if config_path.exists() else AppConfig.default(project_root=ROOT)


def build_store(config: AppConfig) -> MemoryStore:
    store = MemoryStore(config.database_path)
    store.initialize()
    return store


def cmd_init(args: argparse.Namespace) -> int:
    config = load_config()
    build_store(config)
    config.raw_snapshot_dir.mkdir(parents=True, exist_ok=True)
    config.processed_dir.mkdir(parents=True, exist_ok=True)
    config.obsidian_vault_dir.mkdir(parents=True, exist_ok=True)
    print(f"Initialized shenlun knowledge base at {config.project_root}")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    config = load_config()
    router = ModelRouter(config)
    diagnostics = router.diagnose()
    markdown_exists = config.document_to_markdown_script.exists()
    db_parent_exists = config.database_path.parent.exists()
    print("人民日报申论知识库 Harness doctor")
    print(f"DEEPSEEK_API_KEY: {'set' if diagnostics['deepseek_api_key'] else 'missing'}")
    print(f"DASHSCOPE_API_KEY: {'set' if diagnostics['dashscope_api_key'] else 'missing'}")
    print(f"document-to-markdown: {'found' if markdown_exists else 'missing'}")
    print(f"SQLite directory: {'found' if db_parent_exists else 'missing'}")
    print("local model stack: disabled")
    return 0 if markdown_exists and db_parent_exists else 1


def cmd_ingest(args: argparse.Namespace) -> int:
    config = load_config()
    store = build_store(config)
    skill = PeopleDailyIngestSkill(store=store, config=config)
    result = skill.ingest_url(args.url)
    print(result["article_id"])
    return 0


def _registry(store: MemoryStore, config: AppConfig) -> ToolRegistry:
    router = ModelRouter(config)
    extraction = DeepSeekExtractSkill(store, router)
    embedding = DashscopeEmbeddingSkill(store, router, config.embedding.model, config.embedding.dimensions)
    search = HybridSearchSkill(store, embedding, config.embedding.model)
    export = ObsidianExportSkill(store, config.obsidian_vault_dir)
    markdown = MarkdownConvertAdapterSkill(store, config)
    registry = ToolRegistry()
    registry.register("markdown-convert-adapter", markdown.run)
    registry.register("deepseek-extract", extraction.run)
    registry.register("dashscope-embedding", embedding.run)
    registry.register("hybrid-search-index", search.index_article)
    registry.register("obsidian-export", export.export_article)
    return registry


def cmd_run(args: argparse.Namespace) -> int:
    config = load_config()
    store = build_store(config)
    registry = _registry(store, config)
    engine = WorkflowEngine(store, registry)
    states = engine.run_all_ready()
    print(f"processed={len(states)}")
    return 0


def sync_articles(
    *,
    store: MemoryStore,
    config: AppConfig,
    limit: int | None,
    dry_run: bool,
    no_run: bool,
    fetcher=None,
    runner=None,
) -> dict:
    discover = PeopleDailyDiscoverSkill(store=store, config=config, fetcher=fetcher)
    target = limit or config.crawl_default_limit
    result = discover.discover(limit=target, dry_run=dry_run)

    summary = {
        "candidates": result["candidates"],
        "discovered": result["discovered"],
        "imported": 0,
        "skipped": result["skipped"],
        "rejected": result["rejected"],
        "seed_errors": result.get("seed_errors", 0),
        "seed_error_details": result.get("seed_error_details", []),
        "processed": 0,
    }

    if dry_run:
        return summary

    ingest = PeopleDailyIngestSkill(store=store, config=config, fetcher=fetcher)
    for item in result["candidates"]:
        try:
            ingest.ingest_url(item["url"])
            discover.mark_imported(item["url"], item["seed_url"])
            summary["imported"] += 1
        except Exception as exc:
            discover.mark_rejected(item["url"], item["seed_url"], str(exc))
            summary["rejected"] += 1

    if not no_run:
        if runner is not None:
            summary["processed"] = runner()
        else:
            registry = _registry(store, config)
            engine = WorkflowEngine(store, registry)
            summary["processed"] = len(engine.run_all_ready())

    return summary


def cmd_sync(args: argparse.Namespace) -> int:
    config = load_config()
    store = build_store(config)
    result = sync_articles(
        store=store,
        config=config,
        limit=args.limit,
        dry_run=args.dry_run,
        no_run=args.no_run,
    )

    if args.dry_run:
        for item in result["candidates"]:
            print(item["url"])
        print(
            f"discovered={result['discovered']} imported=0 skipped={result['skipped']} "
            f"seed_errors={result['seed_errors']} processed=0"
        )
        for item in result["seed_error_details"]:
            print(f"seed_error\t{item['seed_url']}\t{item['reason']}")
        return 0

    print(
        f"discovered={result['discovered']} imported={result['imported']} "
        f"skipped={result['skipped']} seed_errors={result['seed_errors']} processed={result['processed']}"
    )
    for item in result["seed_error_details"]:
        print(f"seed_error\t{item['seed_url']}\t{item['reason']}")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    config = load_config()
    store = build_store(config)
    for item in SearchService(store, config).search(args.query, limit=args.limit, source="cli"):
        print(f"{item['kind']}\t{item['content']}\t{item['id']}")
    return 0


def cmd_feedback(args: argparse.Namespace) -> int:
    config = load_config()
    store = build_store(config)
    feedback_id = store.add_feedback(args.target, args.action, args.reason)
    print(feedback_id)
    return 0


def cmd_evolve(args: argparse.Namespace) -> int:
    config = load_config()
    store = build_store(config)
    skill = FeedbackEvolveSkill(store)
    result = skill.approve(args.approve) if args.approve else skill.dry_run()
    print(result["id"])
    print(result["status"])
    return 0


def cmd_reindex(args: argparse.Namespace) -> int:
    config = load_config()
    store = build_store(config)
    store.rebuild_fts()
    print("reindexed")
    return 0


def cmd_compose(args: argparse.Namespace) -> int:
    print("compose currently returns outlines/material combinations only; live API composition is configured through ModelRouter.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="人民日报申论知识库 Harness")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="initialize local database and output directories").set_defaults(func=cmd_init)
    sub.add_parser("doctor", help="check API keys, paths, SQLite, and local-model ban").set_defaults(func=cmd_doctor)

    ingest = sub.add_parser("ingest", help="ingest one People's Daily URL")
    ingest.add_argument("--url", required=True)
    ingest.set_defaults(func=cmd_ingest)

    run = sub.add_parser("run", help="run ready articles through the Harness")
    run.add_argument("--resume", action="store_true")
    run.set_defaults(func=cmd_run)

    sync = sub.add_parser("sync", help="discover People's Daily article URLs, ingest them, and optionally run the Harness")
    sync.add_argument("--limit", type=int)
    sync.add_argument("--dry-run", action="store_true")
    sync.add_argument("--no-run", action="store_true")
    sync.set_defaults(func=cmd_sync)

    search = sub.add_parser("search", help="hybrid search")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=10)
    search.set_defaults(func=cmd_search)

    compose = sub.add_parser("compose", help="compose outline and material package, not full essays")
    compose.add_argument("--question-file")
    compose.set_defaults(func=cmd_compose)

    feedback = sub.add_parser("feedback", help="record feedback")
    feedback.add_argument("--target", required=True)
    feedback.add_argument("--action", required=True, choices=["accept", "reject", "relabel", "edit"])
    feedback.add_argument("--reason", default="")
    feedback.set_defaults(func=cmd_feedback)

    evolve = sub.add_parser("evolve", help="dry-run or approve feedback evolution")
    evolve.add_argument("--dry-run", action="store_true")
    evolve.add_argument("--approve")
    evolve.set_defaults(func=cmd_evolve)

    sub.add_parser("reindex", help="rebuild SQLite FTS index").set_defaults(func=cmd_reindex)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
