"""Inventory installed build-environment licenses; copy their original texts."""
from importlib.metadata import distributions
from pathlib import Path
import json
import shutil
import sys

out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
inventory=[]
for dist in sorted(distributions(),key=lambda d:d.metadata["Name"].lower()):
    name=dist.metadata["Name"]
    files=[]
    for item in dist.files or ():
        source=Path(dist.locate_file(item))
        if not source.is_file():continue
        parts=[p.lower() for p in item.parts]
        if not (any(p in ("licenses","licences") for p in parts)
                or source.name.lower().startswith(("license","licence","copying","notice","copyright"))):continue
        target=out/name/Path(str(item).replace("..","_"))
        if not target.resolve().is_relative_to(out.resolve()):raise RuntimeError("Invalid notice path")
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)
        files.append(str(target.relative_to(out)))
    inventory.append({"name":name,"version":dist.version,"license":dist.metadata.get("License-Expression") or dist.metadata.get("License"),"license_files":files,"urls":dist.metadata.get_all("Project-URL")})
for path in (Path(sys.base_prefix)/"LICENSE.txt",Path(sys.base_prefix)/"LICENSE"):
    if path.is_file():shutil.copyfile(path,out/"Python-LICENSE.txt");break
(out/"inventory.json").write_text(json.dumps(inventory,indent=2,ensure_ascii=False),encoding="utf-8")
