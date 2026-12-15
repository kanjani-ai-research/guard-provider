"""Every image starts FROM the hardened guard-base/python-3.13, by digest (ADR-0313 D4)."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE_RE = re.compile(
    r"705909755305\.dkr\.ecr\.us-east-1\.amazonaws\.com/guard-base/python-3\.13@sha256:[0-9a-f]{64}"
)
DOCKERFILES = sorted(p for p in ROOT.rglob("Dockerfile*") if ".venv" not in p.parts and ".git" not in p.parts)


def _code(df: Path) -> str:
    return "\n".join(l for l in df.read_text().splitlines() if not l.lstrip().startswith("#"))


def test_there_is_a_dockerfile():
    assert DOCKERFILES


def test_every_from_is_the_guard_base_digest():
    for df in DOCKERFILES:
        froms = re.findall(r"^FROM\s+(\S+)", df.read_text(), re.M | re.I)
        assert froms, df
        assert all(BASE_RE.fullmatch(f) for f in froms), f"{df}: {froms}"


def test_all_froms_use_the_same_digest():
    """Any digest is fine (the base train moves it), but one per repo."""
    digests = set()
    for df in DOCKERFILES:
        digests |= {f.rsplit("@", 1)[-1] for f in re.findall(r"^FROM\s+(\S+)", df.read_text(), re.M | re.I)}
    assert len(digests) == 1, digests


def test_no_debian_os_tooling():
    for df in DOCKERFILES:
        text = _code(df)
        for banned in ("apt-get", "groupadd", "useradd", "curl ", "| bash", "|bash"):
            assert banned not in text, f"{df}: {banned}"


def test_no_find_in_run_steps():
    for df in DOCKERFILES:
        for line in _code(df).splitlines():
            if re.match(r"\s*RUN\b", line, re.I):
                assert not re.search(r"\bfind\b", line), f"{df}: {line}"


def test_runtime_stage_copies_the_venv_not_usr_local():
    for df in DOCKERFILES:
        for line in _code(df).splitlines():
            if re.match(r"\s*COPY\s+--from=", line, re.I):
                assert "/usr/local" not in line, f"{df}: {line}"
                if "/opt/venv" in line:
                    assert re.search(r"/opt/venv\s+/opt/venv\s*$", line), f"{df}: {line}"


def test_runtime_stage_has_a_real_import_check():
    for df in DOCKERFILES:
        assert re.search(r'^RUN python -c "import \w', _code(df), re.M), df


def test_python_is_313_everywhere():
    assert 'requires-python = ">=3.13"' in (ROOT / "pyproject.toml").read_text()
    assert re.search(r"^PYTHON=3\.13\b", (ROOT / "scripts" / "test.sh").read_text(), re.M)
