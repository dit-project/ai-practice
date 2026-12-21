"""출판 검증 환경 기록(environment_manifest.json) 생성 — 개인 경로·사용자 정보는 넣지 않는다.

usage: python -X utf8 env_manifest.py OUT.json VERIFIED_SHA
"""
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path

W = Path(os.environ.get("VR_WORK", "."))  # 검증 작업 폴더 (runs/, logs/, cache/ 가 있는 곳)
OUT, SHA = Path(sys.argv[1]), sys.argv[2]


def ps(cmd):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True)
    return r.stdout.strip()


def sh(args):
    r = subprocess.run(args, capture_output=True, text=True)
    return r.stdout.strip()


def freeze(path):
    pk = {}
    if not Path(path).exists():
        return pk
    for ln in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^([A-Za-z0-9_.\-]+)==(.+)$", ln.strip())
        if m:
            pk[m.group(1).lower()] = m.group(2)
    return pk


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


KEY = ["torch", "torchvision", "torchaudio", "numpy", "scipy", "pandas", "matplotlib", "scikit-learn", "gymnasium",
       "transformers", "tokenizers", "huggingface-hub", "safetensors", "sentence-transformers", "chromadb", "peft",
       "accelerate", "openai", "python-dotenv", "fastapi", "uvicorn", "pydantic", "requests", "httpx", "pillow",
       "jupyter", "notebook", "ipykernel", "nbclient", "nbformat", "bitsandbytes"]

gpu = sh(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"]).split(", ")
smi = sh(["nvidia-smi"])
cuda_drv = re.search(r"CUDA Version:\s*([\d.]+)", smi)
envs = {
    "py313 (GPU·CPU 실행, 고정 버전)": {"python": sh([str(W / "venv313/Scripts/python.exe"), "-V"]).split()[-1],
                                    "packages": freeze(W / "logs/freeze_313.txt")},
    "py314 (GPU 실행, 고정 버전)": {"python": sh([str(W / "venv314/Scripts/python.exe"), "-V"]).split()[-1],
                                 "packages": freeze(W / "logs/freeze_314.txt")},
    "reader-setup (새 clone + setup.sh, 최신 패키지)": {
        "python": sh([str(W / "runs/reader-setup/repo/venv/Scripts/python.exe"), "-V"]).split()[-1]
        if (W / "runs/reader-setup/repo/venv/Scripts/python.exe").exists() else None,
        "packages": freeze(W / "runs/reader-setup/freeze_reader.txt")},
}
for e in envs.values():
    e["key_packages"] = {k: e["packages"].get(k) for k in KEY if e["packages"].get(k)}
    e["package_count"] = len(e["packages"])
    del e["packages"]

models = []
USED = {"gpt2": "23, 24, 26", "distilgpt2": "31, 32, 33, 34, 41",
        "sentence-transformers/all-MiniLM-L6-v2": "27",
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2": "27, 28, 29, 39, 43",
        "BAAI/bge-reranker-base": "29", "cross-encoder/ms-marco-MiniLM-L-6-v2": "29",
        "openai/clip-vit-base-patch32": "36",
        "HuggingFaceTB/SmolLM2-135M": "검증 전용 (32번 실제 4비트 QLoRA 학습 시험, 노트북에서는 쓰지 않음)"}
for d in sorted((W / "cache/hf/hub").glob("models--*")):
    rid = d.name[len("models--"):].replace("--", "/")
    rev = (d / "refs/main").read_text().strip() if (d / "refs/main").exists() else None
    # Windows 에서 심볼릭 링크를 못 쓰면 파일이 snapshots/ 에 바로 복사된다 — 실제로 쓰는 파일 크기를 잰다
    size = sum(f.stat().st_size for f in (d / "snapshots").rglob("*") if f.is_file())
    files = sorted({p.name for p in (d / "snapshots").rglob("*") if p.is_file()})
    models.append({"repo_id": rid, "revision": rev, "bytes": size, "files": files, "notebooks": USED.get(rid, "")})
tv = []
for f in sorted((W / "cache/torch/hub/checkpoints").glob("*.pth")):
    tv.append({"file": f.name, "bytes": f.stat().st_size, "sha256": sha256(f), "notebooks": "30"})
fm = []
fm_dir = W / "runs/baseline-gpu-seq/repo/data/FashionMNIST/raw"
for f in sorted(fm_dir.glob("*")):
    if f.is_file():
        fm.append({"file": f.name, "bytes": f.stat().st_size, "sha256": sha256(f)})

manifest = {
    "verified_commit": SHA,
    "date": "2026-12-08",
    "os": platform.platform(),
    "cpu": ps("(Get-CimInstance Win32_Processor | Select-Object -First 1).Name"),
    "cpu_logical_cores": int(ps("(Get-CimInstance Win32_Processor | Measure-Object -Property NumberOfLogicalProcessors -Sum).Sum") or 0),
    "ram_gb": round(int(ps("(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory") or 0) / 1024**3, 1),
    "gpu": {"name": gpu[0] if gpu else None, "memory": gpu[1] if len(gpu) > 1 else None,
            "driver": gpu[2] if len(gpu) > 2 else None, "driver_cuda_version": cuda_drv.group(1) if cuda_drv else None},
    "environments": envs,
    "huggingface_models": models,
    "torchvision_weights": tv,
    "datasets": {"FashionMNIST (torchvision)": fm},
    "notes": [
        "Python 3.13.17 은 python.org 공식 배포(NuGet 패키지, 서명·해시 확인), 3.14.0 은 python.org 설치본",
        "PyTorch: py313·py314 는 2.14.1+cu130 (CPU 실행은 같은 빌드에서 CUDA_VISIBLE_DEVICES=-1), reader-setup 은 setup.sh 의 cu128 색인 설치",
        "모델 리비전은 검증 시점의 Hugging Face 'main' 커밋이다. 노트북은 리비전을 고정하지 않으므로 이후 바뀔 수 있다",
    ],
}
OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: manifest[k] for k in ("os", "cpu", "cpu_logical_cores", "ram_gb", "gpu")}, ensure_ascii=False))
print({k: (v["python"], v["key_packages"].get("torch"), v["package_count"]) for k, v in envs.items()})
