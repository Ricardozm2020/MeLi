"""Local task commands. Run with python -m meli.personal --help."""

import argparse
import json
from pathlib import Path

from meli.personal.decisions import agenda, draft, git_snapshot, project
from meli.personal.domain import Goal, Observation
from meli.personal.monitor import Monitor, Source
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
    plan = subs.add_parser("agenda")
    plan.add_argument("--minutes", type=int, default=30)
    for cmd in ("goal", "observe", "git", "materials"):
        arg = subs.add_parser(cmd)
        arg.add_argument("task")
        if cmd == "goal":
            arg.add_argument("goal", type=Goal.model_validate_json)
        if cmd == "observe":
            arg.add_argument("event", type=Observation.model_validate_json)
        if cmd == "git":
            arg.add_argument("directory", type=Path)
        if cmd == "materials":
            arg.add_argument("audience", choices=["owner", "implement", "review", "public"])
    source = subs.add_parser("watch")
    source.add_argument("task")
    source.add_argument("--directory", default="")
    source.add_argument(
        "--github",
        default="",
        help="Public owner/repo#number. Stop on closure or review dismissal.",
    )
    subs.add_parser("refresh").add_argument("task")
    subs.add_parser("background").add_argument("mode", choices=["on", "off"])
    correct = subs.add_parser("correct")
    correct.add_argument("task")
    correct.add_argument("text")
    correct.add_argument("--review-first", action="store_true")
    correct.add_argument("--confirm", action="store_true")
    resolve = subs.add_parser("resolve")
    resolve.add_argument("task")
    resolve.add_argument("pair")
    snapshot = subs.add_parser("snapshot")
    snapshot.add_argument("task")
    snapshot.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    service = Service(Repository(args.root))
    match args.command:
        case "watch":
            Monitor(service).configure(
                args.task, Source(directory=args.directory, github=args.github)
            )
        case "refresh":
            Monitor(service).tick(manual=args.task)
        case "background":
            print(json.dumps(Monitor(service).enable(args.mode == "on")))
            return
        case "correct":
            print(
                service.correct(
                    args.task, args.text, args.confirm, args.review_first
                ).model_dump_json()
            )
            return
        case "resolve":
            service.resolve(args.task, args.pair)
        case "snapshot":
            files = {f.name: f.read_text(encoding="utf-8") for f in args.files}
            if len(files) != len(args.files):
                parser.error("duplicate filenames")
            service.attach(args.task, files)
        case "agenda":
            items = agenda(service.store.read(), service.clock(), args.minutes)
            print(json.dumps([r.model_dump() for r in items]))
            return
        case "observe":
            service.observe(args.task, args.event)
        case "git":
            service.observe(args.task, git_snapshot(args.directory, service.clock()))
        case "goal":
            service.revise_goal(args.task, args.goal)
        case "materials":
            task = service.store.read().tasks[args.task]
            data = project(task, args.audience)
            if args.audience == "public":
                data["draft"] = draft(task)
            print(json.dumps(data, ensure_ascii=False))
            return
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
