"""Run-level evidence, hashes and JSON/CSV writers."""
import csv
import hashlib
import importlib.metadata
import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def write_csv(path, records, columns=None):
    columns = columns or (list(records[0]) if records else ["status"])
    with Path(path).open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=columns,extrasaction="ignore")
        writer.writeheader()
        for row in records:
            writer.writerow({k: json.dumps(v,ensure_ascii=False,allow_nan=False) if isinstance(v,(list,dict)) else v for k,v in row.items()})


def environment():
    result={"python":platform.python_version()}
    for name in ("numpy","scipy","matplotlib","pyserial"):
        try: result[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError: result[name]=None
    return result


def code_identity():
    root=Path(__file__).resolve().parent.parent
    files=sorted(list((root/"nir_pipeline").glob("*.py"))+list((root/"scripts").glob("*.py"))+[root/n for n in ("signal_processing.py","serial_logger.py","generate_fake_data.py")])
    try:
        revision=subprocess.run(["git","rev-parse","HEAD"],cwd=root,text=True,capture_output=True,check=True).stdout.strip()
    except (subprocess.SubprocessError,FileNotFoundError): revision=None
    contracts=sorted(list((root/'schemas').glob('*.json'))+[root/'requirements.txt']+
        list((root/'firmware/include').glob('*.h'))+list((root/'firmware/src').glob('*.cpp'))+
        list((root/'firmware').glob('*.ini')))
    return {"git_commit":revision,"source_sha256":{str(p.relative_to(root)):sha256(p) for p in files},
        "contract_sha256":{str(p.relative_to(root)):sha256(p) for p in contracts}}


def utc_now():
    return datetime.now(timezone.utc).isoformat()
