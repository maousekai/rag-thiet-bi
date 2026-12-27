import json
import zipfile

import pytest

from tools.stage import stage


def test_chi_gui_tep_duoc_phep(tmp_path):
    stage("localtest", "dev", tmp_path)
    data = json.loads((tmp_path / "data/dataset-metadata.json").read_text("utf8"))
    kernel = json.loads((tmp_path / "kernel/kernel-metadata.json").read_text("utf8"))
    assert (
        data["isPrivate"]
        and kernel["is_private"]
        and kernel["enable_gpu"]
        and kernel["enable_internet"]
    )
    assert kernel["dataset_sources"] == [data["id"]]
    with zipfile.ZipFile(tmp_path / "data/payload.zip") as z:
        names = z.namelist()
        assert sum(x.endswith(".jpg") for x in names) == 40
        assert (
            "src/evaluate.py" in names
            and "data/chunks.jsonl" in names
            and "examples/panel.png" in names
        )
        assert "evaluation.lock" not in names
        assert all(
            x.startswith(("examples/", "data/", "src/"))
            and not x.endswith((".pdf", ".exe", ".env", ".key"))
            for x in names
        )
    nb = json.loads((tmp_path / "kernel/run.ipynb").read_text("utf8"))
    cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    for cell in cells:
        compile("".join(cell["source"]), "run.ipynb", "exec")
    assert "checkpoint.jsonl" in "".join(cells[-1]["source"])
    assert "INCOMPLETE" in "".join(cells[-1]["source"])


def test_chi_tiep_tuc_dung_luot(tmp_path):
    with pytest.raises(ValueError):
        stage("localtest", "dev", tmp_path, resume_from=tmp_path)


@pytest.mark.parametrize("folder", ["data", "kernel"])
def test_khong_day_kem_tep_cu(tmp_path, folder):
    (tmp_path / folder).mkdir()
    (tmp_path / folder / "tmp.jpg").write_bytes(b"anh rieng")
    with pytest.raises(ValueError, match="thư mục"):
        stage("localtest", "dev", tmp_path)
    assert not (tmp_path / "data/payload.zip").exists()


def test_bang_anh_phai_dung_anh_tong_hop(tmp_path):
    from tools.stage import synthetic_paths

    path = tmp_path / "images.csv"
    path.write_text("file,synthetic\nimages/panel_private.jpg,1\n", "utf8")
    with pytest.raises(ValueError):
        synthetic_paths(tmp_path)
