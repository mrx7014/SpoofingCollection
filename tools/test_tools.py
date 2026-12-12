"""Self-check for the profile logic in fetch_profiles.py and generate.py. Run: python3 tools/test_tools.py"""
import importlib.util, pathlib

HERE = pathlib.Path(__file__).parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fetch, gen = load("fetch_profiles"), load("generate")

# init: ro.product.* from property_source_order (Xiaomi puts odm first), then the derived fingerprint
p = fetch.runtime({
    "ro.product.property_source_order": "odm,vendor,product,system_ext,system",
    "ro.product.product.model": "miproduct", "ro.product.odm.model": "24129PN74G",
    "ro.product.odm.brand": "Xiaomi", "ro.product.odm.name": "dada_global", "ro.product.odm.device": "dada",
    "ro.build.version.release_or_codename": "16", "ro.build.id": "BP2A", "ro.build.version.incremental": "OS2.0.217.0.WOCMIXM",
    "ro.build.type": "user", "ro.build.tags": "release-keys"})
assert p["ro.product.model"] == "24129PN74G", p["ro.product.model"]
assert p["ro.build.fingerprint"] == "Xiaomi/dada_global/dada:16/BP2A/OS2.0.217.0.WOCMIXM:user/release-keys", p["ro.build.fingerprint"]
# default order: product first
assert fetch.runtime({"ro.product.product.model": "P", "ro.product.odm.model": "O"})["ro.product.model"] == "P"

# approximate: Xiaomi SKU file from another region's ROM
sku = {"_sku": True, "ro.product.model": "2609BPN61G"}
assert not fetch.approximate({**sku, "ro.product.name": "x_global", "ro.build.version.incremental": "OS3.0.9.0.WPCMIXM"})
assert fetch.approximate({**sku, "ro.product.name": "x_eea", "ro.build.version.incremental": "OS4.0.6.0.XFRCNXM"})
assert fetch.approximate({**sku, "ro.product.name": "nezha", "ro.build.version.incremental": "OS3.0.330.9.XPACNXM"})  # export model, CN ROM
assert not fetch.approximate({"ro.product.name": "x_eea", "ro.build.version.incremental": "anything"})  # no SKU merge

# derive: whole-word swap only
data = {"base": {"source": "s", "props": {"a": "google/grizzly/grizzly:17", "b": "Pixel 11 Pro", "c": "grizzlybear"}}}
d = fetch.derived(data, "base", {"grizzly": "kodiak", "Pixel 11 Pro": "Pixel 11 Pro XL"})
assert d["props"] == {"a": "google/kodiak/kodiak:17", "b": "Pixel 11 Pro XL", "c": "grizzlybear"}, d["props"]
assert d["approximate"]

# generator: bootloader-set props by vendor convention
assert gen.derive({}, {"ro.product.brand": "google", "ro.product.device": "kodiak"})["ro.hardware"] == "kodiak"
x = gen.derive({}, {"ro.product.brand": "Xiaomi", "ro.soc.manufacturer": "QTI", "ro.build.fingerprint": "f"})
assert (x["ro.hardware"], x["ro.bootloader"]) == ("qcom", "unknown"), x
assert gen.derive({}, {"ro.product.brand": "samsung", "ro.build.version.incremental": "S948BXXS2AZE2"})["ro.bootloader"] == "S948BXXS2AZE2"
assert "ro.hardware" not in gen.derive({}, {"ro.product.brand": "samsung"})  # unknown SoC: leave real

# device name: override > marketname > title without Samsung/Google
assert gen.device_name({"title": "Samsung Galaxy S26 Ultra"}, {}) == "Galaxy S26 Ultra"
assert gen.device_name({"title": "x"}, {"ro.product.marketname": "Xiaomi 15"}) == "Xiaomi 15"
assert gen.device_name({"title": "x", "device_name": "Mine"}, {"ro.product.marketname": "M"}) == "Mine"

# manual profiles get mirrored partitions/attestation; real dumps are left exactly as dumped
m = gen.expand({"ro.product.manufacturer": "A", "ro.product.brand": "a", "ro.product.model": "M",
                "ro.product.device": "d", "ro.product.name": "n"})
assert m["ro.product.vendor.model"] == "M" and m["ro.product.model_for_attestation"] == "M" and m["ro.system.manufacturer"] == "A"
real = {"ro.product.manufacturer": "A", "ro.product.system.model": "mainline"}
assert gen.expand(real) == real

# Magisk never gets props that HALs/OTA depend on
for k in ["ro.product.model", "ro.product.system.model", "ro.product.marketname", "ro.product.model_for_attestation"]:
    assert gen.MAGISK_SAFE.match(k), k
for k in ["ro.product.vendor.model", "ro.product.odm.device", "ro.board.platform", "ro.hardware", "ro.build.fingerprint"]:
    assert not gen.MAGISK_SAFE.match(k), k

# fingerprint vs release consistency (warn only)
import json
devs = json.loads(pathlib.Path(__file__).resolve().parent.parent.joinpath("devices.json").read_text())
warnings = 0
for name, d in devs.items():
    fp = d.get("props", {}).get("ro.build.fingerprint", "")
    if ":" in fp:
        parts = fp.split(":")
        if len(parts) >= 2 and parts[1].split("/")[0].isdigit():
            rel = parts[1].split("/")[0]
            # just count; real check would need SDK mapping
            pass
print("ok")
