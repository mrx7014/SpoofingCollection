"""Refresh devices.json profiles from real firmware dumps on dumps.tadiphone.dev.

Usage: python3 tools/fetch_profiles.py <cache_dir> devices.json
Replicates init: partition load order, Xiaomi per-SKU odm props, ro.product.* source order, derived fingerprint.
"""
import sys, re, urllib.error, json, html, pathlib, urllib.request, urllib.parse, concurrent.futures as cf

BASE = "https://dumps.tadiphone.dev/"
CACHE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.')  # cache dir for downloaded props
# Load order of init's PropertyLoadBootDefaults; later files override earlier ones.
FILES = ["system/system/build.prop", "system_ext/etc/build.prop", "vendor/build.prop",
         "odm/etc/build.prop", "vendor/odm/etc/build.prop", "product/etc/build.prop", "mi_ext/etc/build.prop",
         "my_product/build.prop", "my_manifest/build.prop"]  # my_*: ColorOS/OxygenOS
FIELDS = ["brand", "device", "manufacturer", "model", "name", "marketname", "cert"]

def get(url):
    f = CACHE / urllib.parse.quote(url, safe="")
    if f.exists(): return f.read_text(errors="replace")
    for _ in range(4):
        try:
            with urllib.request.urlopen(url, timeout=90) as r: t = r.read().decode(errors="replace")
            f.write_text(t); return t
        except urllib.error.HTTPError as e:
            if e.code == 404: f.write_text(""); return ""
        except Exception: pass
    return ""  # transient failure: not cached

def branches(repo):
    page = get(f"{BASE}{repo}/")
    return sorted({html.unescape(b) for b in re.findall(r"<option value='([^']+)'", page)})

def parse(t):
    return {} if "<html" in t[:300].lower() else dict(
        l.split("=", 1) for l in t.splitlines() if "=" in l and not l.lstrip().startswith(("#", "import")))

def plain(repo, branch, path):
    return get(f"{BASE}{repo}/plain/{path}?h={urllib.parse.quote(branch)}")

def props(repo, branch, model=None):
    with cf.ThreadPoolExecutor(4) as ex: parts = list(ex.map(lambda f: parse(plain(repo, branch, f)), FILES))
    merged = {}
    for p in parts: merged.update(p)
    if model and runtime(dict(merged)).get("ro.product.model") != model:
        # Xiaomi multi-SKU: init imports odm/etc/<sku>_build.prop picked by the hardware SKU at boot
        files = [l for l in plain(repo, branch, "all_files.txt").splitlines()
                 if re.match(r"(vendor/)?odm/etc/[^/]+\.prop$", l) and l not in FILES]
        with cf.ThreadPoolExecutor(4) as ex: skus = list(ex.map(lambda f: parse(plain(repo, branch, f)), files))
        hits = [s for s in skus if model in (s.get("ro.product.odm.model"), s.get("ro.product.model"), s.get("ro.product.model_for_attestation"))]
        hits.sort(key=lambda s: not any(v.endswith("_global") for k, v in s.items() if k.endswith(".name")))
        if hits: merged.update(hits[0]); merged["_sku"] = True
    return merged

def runtime(p):
    """Replicate init: ro.product.* from property_source_order, then derived ro.build.fingerprint."""
    order = p.get("ro.product.property_source_order", "product,odm,vendor,system_ext,system").split(",")
    for f in FIELDS:
        if not p.get(f"ro.product.{f}"):
            for part in order:
                if p.get(f"ro.product.{part}.{f}"):
                    p[f"ro.product.{f}"] = p[f"ro.product.{part}.{f}"]; break
    if not p.get("ro.build.fingerprint"):
        p["ro.build.fingerprint"] = "{}/{}/{}:{}/{}/{}:{}/{}".format(*(p.get(k, "") for k in (
            "ro.product.brand", "ro.product.name", "ro.product.device", "ro.build.version.release_or_codename",
            "ro.build.id", "ro.build.version.incremental", "ro.build.type", "ro.build.tags")))
    return p

KEEP = re.compile(r"^ro\.(product\.((system|system_ext|product|vendor|odm)\.)?(brand|device|manufacturer|model|name|marketname|cert)"
                  r"|product\.\w+_for_attestation|product\.mod_device|product\.board|board\.platform|soc\.(manufacturer|model)"
                  r"|build\.(fingerprint|id|display\.id|version\.incremental|version\.security_patch|tags|type|PDA|changelist|date|date\.utc|user|host|description|flavor|product|version\.oneui)"
                  r"|(system|system_ext|product|vendor|odm|bootimage)\.build\.fingerprint"
                  r"|miui\.|mi\.os\.|oplus\.|vendor\.oplus\.|vendor\.miui\."
                  r"|mi\.os\.version\.(name|code|incremental)|vendor\.oplus\.market\.(name|enname)|boot\.(hardware|bootloader|hardware\.sku|product\.hardware\.sku|hwc)|gsm\.version\.baseband))$")

BETA = re.compile(r"DPP|-DP\d|beta|\.PRE|Baklava|CinnamonBun|-user-[A-Z][a-z]", re.I)

def version_key(b):
    m = re.search(r"-user-(\d+)-", b)
    return (int(m.group(1)) if m else 0, [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", b)])

REGION = {"global": "MI", "eea": "EU", "ru": "RU", "jp": "JP", "in": "IN", "id": "ID", "tr": "TR", "tw": "TW", "kr": "KR", "cn": "CN"}

def approximate(p):
    """Xiaomi SKU file taken from another region's ROM: the fingerprint was never released as-is."""
    if not p.get("_sku"): return False
    name = p.get("ro.product.name", "")
    suffix = name.rsplit("_", 1)[-1] if "_" in name else "cn"  # Xiaomi: no suffix = China
    if suffix == "cn" and not p["ro.product.model"].endswith("C"):
        return True  # export model (…G/…I) on a China ROM
    return f"{REGION.get(suffix, '?')}XM" not in p.get("ro.build.version.incremental", "")

def extract_sdk(branch):
    m = re.search(r"-user-(\d+)-", branch)
    return int(m.group(1)) if m else 0

def profile(repo, model, prefer):
    bs = sorted(branches(repo), key=version_key, reverse=True)
    bs = [b for b in bs if prefer and prefer in b] + [b for b in bs if not (prefer and prefer in b)]
    bs = [b for b in bs if not BETA.search(b)]
    versions = {}
    best = None
    for b in bs[:20]:
        p = runtime(props(repo, b, model))
        if p.get("ro.product.name", "").endswith("_beta"): continue
        if not (p.get("ro.product.model") and (not model or p["ro.product.model"] == model)):
            continue
        sdk = extract_sdk(b)
        props = {k: v for k, v in sorted(p.items()) if v and KEEP.match(k)}
        entry = {"source": f"{BASE}{repo} @ {b}", "approximate": approximate(p), "props": props}
        if sdk in (35, 36, 37) and sdk not in versions:
            versions[str(sdk)] = entry
        if best is None:
            best = entry
    if best is None:
        return None
    if versions:
        best["versions"] = versions
    return best

def derived(data, base, replace):
    """Sibling of a dumped device on the same release (e.g. one Pixel generation shares build id + incremental):
    the base profile with codename/model swapped. Plausible, never seen as-is, so approximate."""
    props = {}
    for k, v in data[base]["props"].items():
        for old, new in replace.items(): v = re.sub(rf"\b{re.escape(old)}\b", new, v)
        props[k] = v
    return {"source": f"derived from {base} ({data[base]['source']})", "approximate": True, "props": props}

if __name__ == "__main__":
    devices = pathlib.Path(sys.argv[2])  # devices.json; entries with "dump" are refreshed in place
    CACHE.mkdir(parents=True, exist_ok=True)
    data = json.loads(devices.read_text())
    for folder, d in data.items():
        if "dump" not in d: continue
        got = profile(d["dump"]["repo"], d["dump"].get("model"), d["dump"].get("prefer"))
        print(folder, "->", got["source"] if got else "NOT FOUND (kept previous)", file=sys.stderr)
        if got: d.update(got)
    for folder, d in data.items():
        if "derive" in d: d.update(derived(data, **d["derive"]))
    devices.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
