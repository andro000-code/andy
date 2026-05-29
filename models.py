from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class ProblemStatus:
    number: str
    value: str


@dataclass(slots=True)
class TeamResult:
    team_name: str
    problems: list[ProblemStatus] = field(default_factory=list)


@dataclass(slots=True)
class PlatformResult:
    platform_name: str
    teams: list[TeamResult] = field(default_factory=list)
