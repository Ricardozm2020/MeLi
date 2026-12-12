"""Local task commands. Run with python -m meli.personal --help."""

import argparse
import json
from pathlib import Path

from meli.personal.domain import Goal
from meli.personal.repository import Repository, home
from meli.personal.service import NewTask, Service


def main() -> None:
    parser = argparse.ArgumentParser(prog="meli-personal")
    parser.add_argument("--root", type=Path, default=home())
    subs = parser.add_subparsers(dest="command", required=True)
    new = subs.add_parser("create")
    new.add_argument("title")
    new.add_argument("objective")
    new.add_argument("acceptance")
    new.add_argument("--revision", default="")
    for command in ("list", "history", "recover"):
        subs.add_parser(command)
    for command in ("show", "pause", "resume", "cancel", "propose", "decide"):
        sub = subs.add_parser(command)
        sub.add_argument("task")
        if command == "propose":
            sub.add_argument("purpose", choices=["implement", "review", "verify"])
        if command == "decide":
            sub.add_argument("run")
            sub.add_argument("decision", choices=["approve", "partial", "deny"])
            sub.add_argument("--omit", action="append", default=[])
    args = parser.parse_args()
    service = Service(Repository(args.root))
    match args.command:
        case "create":
            item = service.create(
                NewTask(
                    goal=Goal(title=args.title),
                    objective=args.objective,
                    acceptance=args.acceptance,
                    revision=args.revision,
                )
            )
            print(item.model_dump_json())
            return
        case "list":
            print(service.store.read().model_dump_json())
            return
        case "history":
            print(json.dumps([e.model_dump() for e in service.store.history()], ensure_ascii=False))
            return
        case "recover":
            service.restart()
            return
        case "pause" | "resume" | "cancel":
            service.state(
                args.task,
                {"pause": "paused", "resume": "active", "cancel": "withdrawn"}[args.command],
            )
        case "propose":
            service.propose(args.task, args.purpose)
        case "decide":
            service.decide(args.task, args.run, args.decision, tuple(args.omit))
    print(service.store.read().tasks[args.task].model_dump_json())


if __name__ == "__main__":
    main()
