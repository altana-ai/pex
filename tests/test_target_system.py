# Copyright 2025 Pex project contributors.
# Licensed under the Apache License, Version 2.0 (see LICENSE).

from __future__ import absolute_import

from pex.interpreter_constraints import iter_compatible_versions
from pex.resolve import target_system
from pex.resolve.target_system import MarkerEnv, UniversalTarget, compatible_versions, has_marker
from pex.third_party.packaging.markers import Marker
from pex.third_party.packaging.specifiers import SpecifierSet
from pex.typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any


def test_marker_env_extra_normalization():
    # type: () -> None

    marker_env = MarkerEnv.create(extras=("TESTS", "other_things"))

    assert marker_env.evaluate(Marker("extra == 'tests'"))

    assert not marker_env.evaluate(Marker("extra == 'test'"))
    assert marker_env.evaluate(Marker("extra != 'test'"))

    assert marker_env.evaluate(Marker("extra == 'other.things'"))
    assert marker_env.evaluate(Marker("extra == 'other-things'"))
    assert marker_env.evaluate(Marker("extra == 'Other_Things'"))

    assert not marker_env.evaluate(Marker("extra == 'OtherThings'"))
    assert marker_env.evaluate(Marker("extra != 'OtherThings'"))


def test_marker_env_version_comparison():
    # type: () -> None

    marker_env = MarkerEnv.create(
        extras=(),
        universal_target=UniversalTarget(requires_python=tuple([SpecifierSet(">=3.10,<3.14")])),
    )

    assert marker_env.evaluate(Marker("python_version ~= '3.12'"))
    assert not marker_env.evaluate(Marker("python_version ~= '3.14'"))

    assert marker_env.evaluate(Marker("python_version == '3.12'"))
    assert marker_env.evaluate(Marker("python_version != '3.14'"))
    assert marker_env.evaluate(Marker("'3.12' == python_version"))
    assert marker_env.evaluate(Marker("'3.14' != python_version"))

    assert marker_env.evaluate(Marker("python_version >= '3.9'"))
    assert not marker_env.evaluate(Marker("python_version < '3.10'"))
    assert marker_env.evaluate(Marker("'3.9' <= python_version"))
    assert not marker_env.evaluate(Marker("'3.10' > python_version"))

    assert marker_env.evaluate(Marker("python_full_version == '3.12.*'"))
    assert not marker_env.evaluate(Marker("python_full_version == '3.14.*'"))
    assert marker_env.evaluate(Marker("python_full_version == '3.11.*'"))
    assert marker_env.evaluate(Marker("'3.12.*' == python_full_version"))
    assert not marker_env.evaluate(Marker("'3.14.*' == python_full_version"))
    assert marker_env.evaluate(Marker("'3.11.*' == python_full_version"))


def test_marker_env_grouping():
    # type: () -> None

    marker_env = MarkerEnv.create(
        extras=("tests", "docs"),
        universal_target=UniversalTarget(requires_python=tuple([SpecifierSet(">=3.13")])),
    )

    assert marker_env.evaluate(
        Marker(
            "(extra == 'tests' or extra == 'tools') and ("
            "   platform_system != 'Linux' and platform_system != 'Windows' and ("
            "       python_version == '2.7' or python_full_version == '3.13.*'"
            "   )"
            ")"
        )
    )
    assert not marker_env.evaluate(
        Marker(
            "(extra == 'tests' or extra == 'tools') and ("
            "   platform_system != 'Linux' and platform_system != 'Windows' and ("
            "       python_version == '2.7' and python_full_version == '3.13.*'"
            "   )"
            ")"
        )
    )


def test_has_marker():
    # type: () -> None

    assert has_marker(Marker("python_version >= '3.9'"), "python_version")
    assert not has_marker(Marker("python_version >= '3.9'"), "python_full_version")

    assert has_marker(
        Marker(
            "platform_machine == 'x86_64' and (sys_platform == 'darwin' or python_version >= '3.9')"
        ),
        "python_version",
    )


def test_compatible_versions_computed_once_per_requires_python(monkeypatch):
    # type: (Any) -> None

    calls = []

    def recording_iter_compatible_versions(requires_python):
        calls.append(requires_python)
        return iter_compatible_versions(requires_python)

    monkeypatch.setattr(target_system, "_COMPATIBLE_VERSIONS", {})
    monkeypatch.setattr(
        target_system, "iter_compatible_versions", recording_iter_compatible_versions
    )

    universal_target = UniversalTarget(requires_python=tuple([SpecifierSet(">=3.10,<3.14")]))
    marker_envs = [
        MarkerEnv.create(extras=extras, universal_target=universal_target)
        for extras in ((), ("tests",), ("docs",))
    ]

    assert 1 == len(calls)
    assert tuple(iter_compatible_versions(universal_target.requires_python)) == (
        compatible_versions(universal_target.requires_python)
    )
    assert len(set(marker_env.python_full_versions for marker_env in marker_envs)) == 1
