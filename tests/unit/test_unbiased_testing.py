import random
from pathlib import Path


def sample_n_files(folder: Path, n: int):
    files = [p for p in folder.iterdir() if p.is_file()]
    if len(files) < n:
        raise ValueError("Not enough files to sample")
    return random.sample(files, n)


def test_sample_five(tmp_path):
    d = tmp_path / "data" / "new_books"
    d.mkdir(parents=True)
    for i in range(10):
        (d / f"f{i}.txt").write_text("x")
    sampled = sample_n_files(d, 5)
    assert len(sampled) == 5


def test_sample_not_enough(tmp_path):
    d = tmp_path / "data" / "new_books"
    d.mkdir(parents=True)
    (d / "f0.txt").write_text("x")
    try:
        sample_n_files(d, 5)
        raise AssertionError("Should have raised ValueError")
    except ValueError:
        assert True
