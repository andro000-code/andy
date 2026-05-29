from __future__ import annotations

import posixpath
from typing import Mapping

from config import PLATFORM_ORDER, TARGETS
from ssh_client import RemoteSSHClient


def load_remote_results(
    ssh_client: RemoteSSHClient,
    base_dir: str,
    targets: Mapping[str, str] | None = None,
) -> dict[str, dict[str, dict[str, str]]]:
    results = _load_from_platform_directories(ssh_client, base_dir)
    if results:
        return results

    platform_map = dict(targets or TARGETS)
    for platform_name, relative_path in platform_map.items():
        platform_dir = posixpath.join(base_dir, relative_path)
        if not ssh_client.path_exists(platform_dir) or not ssh_client.is_dir(platform_dir):
            continue

        platform_data = _load_team_results(ssh_client, platform_dir)
        if platform_data:
            results[platform_name] = platform_data

    if results:
        return _sort_platform_results(results)

    direct_result_dir = posixpath.join(base_dir, "Result")
    if ssh_client.path_exists(direct_result_dir) and ssh_client.is_dir(direct_result_dir):
        return {"Result": _load_team_results(ssh_client, direct_result_dir)}

    if ssh_client.path_exists(base_dir) and ssh_client.is_dir(base_dir):
        direct_base_results = _load_team_results(ssh_client, base_dir)
        if direct_base_results:
            return {"Result": direct_base_results}

    raise FileNotFoundError(
        "결과 경로를 찾지 못했습니다. Base Dir 아래의 *_script/Result, *_src/Result 또는 Result 경로를 확인해 주세요."
    )


def _load_from_platform_directories(
    ssh_client: RemoteSSHClient,
    base_dir: str,
) -> dict[str, dict[str, dict[str, str]]]:
    if not ssh_client.path_exists(base_dir) or not ssh_client.is_dir(base_dir):
        return {}

    results: dict[str, dict[str, dict[str, str]]] = {}
    for child_name in sorted(ssh_client.list_dirs(base_dir)):
        platform_name = _normalize_platform_name(child_name)
        if not platform_name or platform_name in results:
            continue

        result_dir = posixpath.join(base_dir, child_name, "Result")
        if not ssh_client.path_exists(result_dir) or not ssh_client.is_dir(result_dir):
            continue

        platform_data = _load_team_results(ssh_client, result_dir)
        if platform_data:
            results[platform_name] = platform_data

    return _sort_platform_results(results)


def _load_team_results(ssh_client: RemoteSSHClient, result_dir: str) -> dict[str, dict[str, str]]:
    teams_data: dict[str, dict[str, str]] = {}

    for team_name in sorted(ssh_client.list_dirs(result_dir), key=str.lower):
        team_dir = posixpath.join(result_dir, team_name)
        problem_files = ssh_client.list_files(team_dir)
        if not problem_files:
            teams_data[team_name] = {}
            continue

        team_problem_data: dict[str, str] = {}
        for problem_name in sorted(problem_files, key=_problem_sort_key):
            file_path = posixpath.join(team_dir, problem_name)
            if not ssh_client.is_file(file_path):
                continue

            try:
                value = ssh_client.read_file(file_path)
            except OSError:
                value = ""
            team_problem_data[problem_name] = value

        teams_data[team_name] = team_problem_data

    return teams_data


def _normalize_platform_name(directory_name: str) -> str | None:
    normalized = directory_name.strip().lower()
    if not normalized:
        return None

    for suffix in ("_script", "_src"):
        if normalized.endswith(suffix):
            normalized = normalized[: -len(suffix)]
            break

    if "aix" in normalized:
        return "aix7.2"
    if "redhat" in normalized:
        return "redhat7.2"
    if "network" in normalized:
        return "network"
    if "win10" in normalized or "windows10" in normalized:
        return "win10"

    return normalized


def _sort_platform_results(
    results: dict[str, dict[str, dict[str, str]]]
) -> dict[str, dict[str, dict[str, str]]]:
    order_map = {name: index for index, name in enumerate(PLATFORM_ORDER)}
    return dict(
        sorted(
            results.items(),
            key=lambda item: (order_map.get(item[0], len(order_map)), item[0]),
        )
    )


def _problem_sort_key(name: str) -> tuple[int, int | str]:
    try:
        number = int(name)
        return (0, number)
    except ValueError:
        return (1, name)
