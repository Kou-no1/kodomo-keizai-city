"""Create an isolated allowlisted, hash-inventoried test package. Never deploy."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def package(output):
    assert not output.exists(), "output must be new"
    sw=(ROOT/"sw.js").read_text(encoding="utf-8")
    core=(ROOT/"core.mjs").read_text(encoding="utf-8")
    version=re.search(r"const RELEASE='([^']+)'",sw).group(1)
    assert "export const VERSION = '"+version+"'" in core
    # Quoted relative URLs are the two literal asset arrays; root is a cache alias.
    paths=set(re.findall(r"""["']\./([^"']*)["']""",sw))
    assert "" in paths and "index.html" in paths
    paths.remove("")
    offline=set(paths)
    online={"sw.js",".nojekyll","tutorial-media.json","assets/video/home-banner.mp4"}
    assert not (ROOT/"REVIEW_ONLY.json").exists(), "review-only site is never a release candidate"
    manifest=json.loads((ROOT/"tutorial-media.json").read_text(encoding="utf-8"))
    catalog=json.loads((ROOT/"tutorial-catalog.json").read_text(encoding="utf-8"))
    for row in manifest["videos"]:
        asset=ROOT/row["src"]
        assert digest(asset)==row["sha256"] and asset.stat().st_size==row["bytes"],row["id"]
        # Keep original files in source; only include reviewed current videos in the package.
        policy=next(v for v in catalog if v["id"]==row["id"]).get("media",{})
        assert policy.get("status") in ("needs-review","approved"), "preview-only or unknown catalog policy"
        if policy.get("status")=="approved":
            assert manifest.get("status")=="reviewed", "only reviewed media can enter a release candidate"
            online.update(row[k] for k in ("src","poster","captions"))
    files=offline|online
    for name in files:
        p=ROOT/name
        assert p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(ROOT),name
        assert name==".nojekyll" or not name.startswith(".")
        assert not name.startswith(("tests/","scripts/","qa-")) and ".." not in Path(name).parts
    site=output/"site";site.mkdir(parents=True)
    for name in sorted(files):
        target=site/name;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/name,target)
    rows=[{"path":n,"bytes":(site/n).stat().st_size,"sha256":digest(site/n),"delivery":"precache" if n in offline else "online"} for n in sorted(files)]
    sha=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    inventory={"version":version,"commit":sha,"precache_files":len(offline),"cache_entries":len(offline)+1,"site_files":len(files),"files":rows,"status":"candidate-not-deployed"}
    (output/"inventory.json").write_text(json.dumps(inventory,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    # The archive includes only the site. Inventory is separately available for verification.
    with ZipFile(output/("kodomo-keizai-city-"+version+".zip"),"w",ZIP_DEFLATED,compresslevel=6) as z:
        for row in rows:z.write(site/row["path"],row["path"])
    print(json.dumps({k:v for k,v in inventory.items() if k!="files"},ensure_ascii=False))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",required=True,type=Path);args=p.parse_args()
    package(args.output.resolve())
