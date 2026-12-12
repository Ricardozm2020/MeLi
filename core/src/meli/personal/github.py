"""Read a public pull request and its latest submitted review. No credentials or bodies persist."""

from datetime import datetime
from typing import Literal

import httpx
from pydantic import BaseModel, Field, TypeAdapter

from meli.context import ContextBroker
from meli.personal.domain import Commitment, Observation, identifier
from meli.personal.repository import Entry
from meli.personal.service import Service


class SubscriptionEnded(Exception):
    pass


class Head(BaseModel):
    sha: str = Field(pattern="^[0-9a-f]{40}$")


class Pull(BaseModel):
    head: Head
    updated_at: datetime
    state: Literal["open", "closed"]


class Review(BaseModel):
    id: int
    submitted_at: datetime | None
    state: Literal["APPROVED", "COMMENTED", "CHANGES_REQUESTED", "DISMISSED", "PENDING"]


def apply_snapshot(task: Commitment, pull: Pull, reviews: list[Review], now: int):
    current = task.remote
    updated = int(pull.updated_at.timestamp())
    if current.updated is not None and updated < current.updated:
        current.error = "older snapshot ignored"
        return
    latest = max(
        (r for r in reviews if r.submitted_at and r.state != "PENDING"),
        key=lambda r: (r.submitted_at, r.id),
        default=None,
    )
    review = f"{latest.id} {latest.state}" if latest else ""
    source = "github:" + current.target

    def observe(kind, value):
        task.observe(
            Observation(
                source=source, at=updated, key=f"{updated}/{kind}/{value}", kind=kind, value=value
            )
        )

    if current.version != pull.head.sha:
        observe("revision", pull.head.sha)
    if pull.state == "closed" or (latest and latest.state == "DISMISSED"):
        observe("withdraw", "closed" if pull.state == "closed" else review)
    elif review and current.review != review:
        observe("review", review)
    current.updated = updated
    current.version = pull.head.sha
    current.state = pull.state
    current.review = review
    current.checked = now
    current.error = ""


class GitHub:
    def __init__(self, service: Service, transport: httpx.BaseTransport | None = None):
        self.service = service
        self.transport = transport

    def check(self, target: str, manual: str | None):
        now = self.service.clock()
        trace = identifier()
        urls = ContextBroker.github_requests(target)
        with self.service.store.transaction() as (desk, log):
            if not manual and (not desk.background or now < desk.next_check):
                return
            keys = [
                task.id
                for task in desk.tasks.values()
                if task.state == "active"
                and task.remote
                and task.remote.target == target
                and (not manual or task.id == manual)
            ]
            if not keys:
                return
            if not manual:
                desk.next_check = now + 900
                desk.last_target = target
            for key in keys:
                log.append(
                    Entry(
                        at=now,
                        task=key,
                        run=trace,
                        event="github-approved",
                        detail="GET " + " GET ".join(urls),
                    )
                )
        error = ""
        try:
            with httpx.Client(
                transport=self.transport, timeout=8, trust_env=False, follow_redirects=False
            ) as client:

                def get(url):
                    with self.service.store.transaction() as (active, log):
                        if not manual and not active.background:
                            raise SubscriptionEnded
                        for key in keys:
                            item = active.tasks[key]
                            if (
                                not item.remote
                                or item.remote.target != target
                                or item.state != "active"
                            ):
                                raise SubscriptionEnded
                            log.append(
                                Entry(
                                    at=self.service.clock(),
                                    task=key,
                                    run=trace,
                                    event="github-get",
                                    detail=url,
                                )
                            )
                    return client.send(
                        httpx.Request("GET", url, headers={"User-Agent": "MeLi-personal"})
                    ).raise_for_status()

                pull = Pull.model_validate_json(get(urls[0]).content)
                response = get(urls[1])
                if "next" in response.links:
                    raise ValueError("more than 100 reviews")
                reviews = TypeAdapter(list[Review]).validate_json(response.content)
        except SubscriptionEnded:
            error = "subscription ended"
        except httpx.HTTPStatusError as problem:
            error = f"HTTP {problem.response.status_code}"
        except httpx.RequestError as problem:
            error = type(problem).__name__
        except ValueError:
            error = "incomplete response or over 100 reviews"
        with self.service.store.transaction() as (desk, log):
            for key in keys:
                item = desk.tasks[key]
                outcome = error
                if not item.remote or item.remote.target != target or item.state != "active":
                    outcome = "subscription ended"
                elif error:
                    item.remote.error = error
                else:
                    apply_snapshot(item, pull, reviews, now)
                    outcome = item.remote.error
                log.append(
                    Entry(
                        at=self.service.clock(),
                        task=key,
                        run=trace,
                        event="github-result",
                        detail=outcome
                        or f"{item.remote.state} {item.remote.version} {item.remote.review}",
                    )
                )
