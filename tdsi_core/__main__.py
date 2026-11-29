"""Command line entry points; run from the checkout without installing packages."""

import argparse
import json
from pathlib import Path

from .demo import run_demo
from .experiment import run_experiment, run_one
from .memory import load_checkpoint


def main():
    parser = argparse.ArgumentParser(description="TDSI-Core 0.1 research prototype")
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo", help="Run the evidence/dependency/checkpoint mechanism demo")
    demo.add_argument("--output", type=Path, default=Path("results/local/demo"))
    run = sub.add_parser("experiment", help="Run the paired finite-DSL pilot")
    run.add_argument("--config", type=Path, default=Path("experiments/EXP-001/config.json"))
    run.add_argument("--output", type=Path, default=Path("results/local/EXP-001"))
    run.add_argument("--seeds", type=int, help="Use seeds 0 through N-1 for a separately labelled run")
    resume = sub.add_parser("resume", help="Resume a saved seed/group without losing evidence")
    resume.add_argument("checkpoint", type=Path)
    resume.add_argument("--output", type=Path, default=Path("results/local/resumed"))
    info = sub.add_parser("checkpoint-info", help="Validate and summarize a checkpoint")
    info.add_argument("checkpoint", type=Path)
    args = parser.parse_args()
    if args.command == "demo":
        print(json.dumps(run_demo(args.output), indent=2, ensure_ascii=False))
    elif args.command == "experiment":
        config = json.loads(args.config.read_text(encoding="utf-8"))
        if args.seeds is not None:
            if args.seeds < 1:
                parser.error("--seeds must be positive")
            config["seeds"] = list(range(args.seeds))
        result = run_experiment(config, args.output)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif args.command == "resume":
        state = load_checkpoint(args.checkpoint)
        result = run_one(state["config"], state["seed"], state["group"], args.output, state)
        print(json.dumps(result["summary"], indent=2))
    elif args.command == "checkpoint-info":
        state = load_checkpoint(args.checkpoint)
        view = {key: state.get(key) for key in ("schema_version", "experiment", "seed", "group", "next_index", "complete")}
        view["valid_integrity_hash"] = True
        print(json.dumps(view, indent=2))


if __name__ == "__main__":
    main()
