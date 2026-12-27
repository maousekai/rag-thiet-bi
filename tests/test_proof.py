import json
import os
import subprocess
import sys
import zipfile

import pytest

from src.evaluate import evaluate, fingerprint
from tools.stage import stage
from tools.validate_results import verify


@pytest.mark.parametrize("unpacked", [True, False])
def test_giai_nen_va_doi_chieu_kaggle(tmp_path, unpacked):
    stage("demo", "dev", tmp_path / "kit")
    folder = tmp_path / "input/demo"
    folder.mkdir(parents=True)
    z = tmp_path / "kit/data/payload.zip"
    if unpacked:
        with zipfile.ZipFile(z) as file:
            file.extractall(folder)
    else:
        (folder / "payload.zip").write_bytes(z.read_bytes())
    notebook = json.loads((tmp_path / "kit/kernel/run.ipynb").read_text("utf8"))
    cell = "".join(notebook["cells"][1]["source"])
    code = cell.split("gpu = subprocess")[0].replace(
        "/kaggle/", tmp_path.as_posix() + "/"
    )
    code += "\nsys.path.insert(0,str(root))\nfrom src.evaluate import fingerprint\nprint(fingerprint())"
    # Chỉ chạy khâu giải nén và kiểm tra toàn vẹn, dừng trước phép đo GPU.
    assert "nvidia-smi" not in code and "torch" not in code
    init = tmp_path / "bootstrap.py"
    init.write_text(code, encoding="utf8")
    proc = subprocess.run(
        [sys.executable, str(init)],
        cwd=tmp_path,
        text=True,
        capture_output=True,
        encoding="utf8",
        env=dict(os.environ, PYTHONUTF8="1"),
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.splitlines()[-1] == fingerprint()


def test_doi_soat_va_phat_hien_sua_diem(tmp_path):
    evaluate("dev", "bm25", "none", tmp_path, "D")
    m, rows, images = verify(tmp_path)
    assert len(rows) == 30 and not images
    m["results"]["D"]["accuracy"] = 12
    (tmp_path / "metrics.json").write_text(json.dumps(m), encoding="utf8")
    with pytest.raises(ValueError, match="điểm tổng hợp"):
        verify(tmp_path)
