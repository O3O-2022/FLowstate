import ast

import pytest

from flowstate import pianoroll


def _job_from(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))  # must be valid Python
    node = next(n for n in tree.body if isinstance(n, ast.Assign)
                and n.targets[0].id == "JOB")
    return ast.literal_eval(node.value)


def test_job_is_embedded_as_python_literal(tmp_path):
    job_id = pianoroll.write_job(
        [{"pitch": 60, "start": 0, "length": 1, "velocity": 100, "slide": True},
         {"pitch": 64, "start": 1, "length": 0.5}],
        mode="add", markers=[{"start": 0, "name": "Intro"}], directory=tmp_path)
    job = _job_from(tmp_path / pianoroll.SCRIPT_NAME)
    assert job["id"] == job_id and job["mode"] == "add"
    assert job["notes"][0] == {"pitch": 60, "start": 0.0, "length": 1.0,
                               "velocity": 100, "slide": True}
    assert job["markers"] == [{"start": 0.0, "name": "Intro"}]


def test_install_script_is_harmless(tmp_path):
    (path,) = pianoroll.install_scripts(tmp_path)
    job = _job_from(path)
    assert job["mode"] == "add" and job["notes"] == []


def test_bad_notes_rejected(tmp_path):
    with pytest.raises(ValueError):
        pianoroll.write_job([{"pitch": 200, "start": 0, "length": 1}], directory=tmp_path)
    with pytest.raises(ValueError):
        pianoroll.write_job([{"pitch": 60, "start": 0, "length": 0}], directory=tmp_path)
    with pytest.raises(ValueError):
        pianoroll.write_job([], mode="read", directory=tmp_path)


def test_memory_of_written_notes():
    pianoroll.written.clear()
    a = [{"pitch": 60, "start": 0.0, "length": 1.0, "velocity": 100}]
    b = [{"pitch": 64, "start": 4.0, "length": 1.0, "velocity": 100}]
    pianoroll.remember(1, 1, a, "replace")
    pianoroll.remember(1, 1, b, "add")
    assert len(pianoroll.written[(1, 1)]) == 2
    pianoroll.remember(1, 1, [], "replace_range", (4, 8))
    assert pianoroll.written[(1, 1)] == a
    pianoroll.remember(1, 1, b, "replace")
    assert pianoroll.written[(1, 1)] == b
