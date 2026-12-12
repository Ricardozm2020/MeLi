"""Local background checks. Files are observations, never commands or grants."""

from pathlib import Path

from pydantic import BaseModel

from meli.context import ContextBroker
from meli.personal.domain import Commitment, FollowUp, Observation
from meli.personal.github import GitHub
from meli.personal.repository import Entry
from meli.personal.service import Service


class Source(BaseModel):
    directory: str = ""
    github: str = ""


class Monitor:
    def __init__(self, service: Service):
        self.service = service
        self.github = GitHub(service)

    def enable(self, enabled: bool) -> bool:
        with self.service.store.transaction() as (desk, log):
            desk.background = enabled
            log.append(
                Entry(
                    at=self.service.clock(),
                    task="",
                    event="background-on" if enabled else "background-off",
                )
            )
        return enabled

    def configure(self, key: str, source: Source):
        if source.github:
            ContextBroker.github_requests(source.github)
        directory = ""
        if source.directory:
            path = Path(source.directory).expanduser()
            if not path.is_dir():
                raise ValueError("Choose an existing event directory")
            directory = str(path.resolve())
        with self.service.store.transaction() as (desk, log):
            task = desk.tasks[key]
            if task.state != "active":
                raise ValueError("inactive commitment")
            if (task.remote.target if task.remote else "") != source.github:
                task.remote = FollowUp(target=source.github) if source.github else None
                log.append(
                    Entry(
                        at=self.service.clock(),
                        task=key,
                        event="github-watch",
                        detail=source.github,
                    )
                )
            task.directory_cursor = {}
            task.directory = directory
            task.directory_error = ""
            log.append(Entry(at=self.service.clock(), task=key, event="watch", detail=directory))

    def tick(self, manual: str | None = None):
        desk = self.service.store.read()
        if manual is None and not desk.background:
            return
        keys = [manual] if manual else list(desk.tasks)
        for key in keys:
            task = desk.tasks[key]
            if task.state != "active":
                continue
            now = self.service.clock()
            due = task.goal.due
            if due is not None and due <= now and task.notified_due != due:
                with self.service.store.transaction() as (current, log):
                    item = current.tasks[key]
                    if item.state == "active" and item.goal.due == due and item.notified_due != due:
                        item.notified_due = due
                        item.reminders.append(f"due {due}")
                        log.append(Entry(task=key, at=now, event="due", detail=str(due)))
            if task.directory:
                self.local(task)

        targets = {
            desk.tasks[k].remote.target
            for k in keys
            if desk.tasks[k].remote and desk.tasks[k].state == "active"
        }
        if targets and (manual or self.service.clock() >= desk.next_check):
            # One public object per automatic interval, round robin across commitments.
            target = min(targets, key=lambda name: (name <= desk.last_target, name))
            self.github.check(target, manual)

    def local(self, task: Commitment):
        key, directory = task.id, task.directory
        cursor = {}
        path = Path(directory)
        source = f"directory:{directory}"
        events = []
        error = ""
        try:
            files = sorted(path.iterdir())
        except OSError as problem:
            files = []
            error = f"{type(problem).__name__} reading {path}"
        for file in files:
            if file.suffix != ".json" or file.is_symlink() or not file.is_file():
                continue
            try:
                stat = file.stat()
                stamp = f"{stat.st_mtime_ns}/{stat.st_size}"
                if task.directory_cursor.get(file.name) != stamp:
                    event = Observation.model_validate_json(file.read_bytes())
                    if event.kind == "deadline":
                        int(event.value)
                    events.append(event.model_copy(update={"source": source}))
                cursor[file.name] = stamp
            except (ValueError, OSError) as problem:
                error = f"{type(problem).__name__} reading {file}"
        if cursor == task.directory_cursor and error == task.directory_error:
            return
        with self.service.store.transaction() as (desk, log):
            item = desk.tasks[key]
            if item.directory != directory or item.state != "active":
                return
            item.directory_cursor = cursor
            item.directory_error = error
            for event in sorted(events, key=lambda e: e.at):
                if item.observe(event):
                    log.append(
                        Entry(task=key, event=event.kind, at=self.service.clock(), detail=source)
                    )
