#!/usr/bin/env python3
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

PKG = "gno.land/r/g145f7amr4ekzzc7d4wmncxscnaqpzf8usct8x77/stoptag"
RPC = "https://rpc.onyx.testnets.gno.land:443"
CHAIN = "onyx-1"
HOME = os.path.expanduser("~/.stoptag-keys")
GAS_WANTED = "30000000"
GAS_FEE = "30000ugnot"
MAX_DEPOSIT = "1500000ugnot"
KEYS = {
    "admin": "lane2_admin",
    "desk": "lane2_desk",
    "maintainer": "lane2_maintainer",
    "inspector": "lane2_inspector",
    "borrower": "lane2_borrower",
}
ADDR = {
    "admin": "g145f7amr4ekzzc7d4wmncxscnaqpzf8usct8x77",
    "desk": "g1lme3l869974txn3p6hx50k5vkd0daeu7knnygm",
    "maintainer": "g1hy0feffpkdzhy5ck4659lezv8yycrsm52dxf5e",
    "inspector": "g1r3s5suwkmst6zfca6s6uemm0t2t9qfm8dykzg2",
    "borrower": "g1zv3k0dt6jntqs74ezxj4rvhvh5qgu4w8urw43s",
}

password = os.environ.get("STOPTAG_KEY_PASSWORD")
if not password:
    raise SystemExit("set STOPTAG_KEY_PASSWORD")
run_id = str(int(time.time()))
prefix = ("l2" + run_id[-8:])[:10]
root = Path(__file__).resolve().parents[1]
evidence = {"run_id": run_id, "package": PKG, "chain_id": CHAIN, "rpc": RPC, "steps": [], "assertions": []}

def run(cmd, input_text=None, timeout=90):
    p = subprocess.run(cmd, input=input_text, text=True, capture_output=True, timeout=timeout)
    return p.returncode, p.stdout + p.stderr

def tx(role, func, args, expect=True, note="", simulate=False):
    cmd = [
        "gnokey", "maketx", "call", KEYS[role], "-home", HOME,
        "-insecure-password-stdin", "-pkgpath", PKG, "-func", func,
    ]
    for arg in args:
        cmd += ["-args", str(arg)]
    cmd += [
        "-gas-fee", GAS_FEE, "-gas-wanted", GAS_WANTED,
        "-max-deposit", MAX_DEPOSIT, "-chainid", CHAIN, "-remote", RPC,
    ]
    if simulate:
        cmd += ["-simulate", "only"]
    rc, out = run(cmd, password + "\n")
    ok = "\nOK!" in out or out.startswith("OK!") or "\n\nOK!" in out
    txh = (re.search(r"TX HASH:[ \t]*(\S+)", out) or [None, ""])[1]
    height = (re.search(r"HEIGHT:[ \t]*(\d+)", out) or [None, ""])[1]
    gas = (re.search(r"GAS USED:[ \t]*(\d+)", out) or [None, ""])[1]
    err = ""
    if "--= Error =--" in out:
        lines = out.splitlines()
        err = " ".join(x.strip() for x in lines if x.startswith(("Data:", "Msg Traces:")))[:500]
        if not err:
            err = out[-500:]
    passed = ok if expect else (not ok and ("Error" in out or "panic" in out or "--=" in out))
    item = {"scenario": note, "role": role, "function": func, "args": args, "expected": "success" if expect else "failure", "ok": passed, "simulated": simulate, "tx_hash": txh, "height": height, "gas_used": gas, "error": err}
    evidence["steps"].append(item)
    print(("PASS" if passed else "FAIL"), note, role, func, txh or err[:100], flush=True)
    if not passed:
        dump()
        raise SystemExit("step failed: " + json.dumps(item))
    return item

def qeval(expr):
    rc, out = run(["gnokey", "query", "vm/qeval", "--data", f"{PKG}.{expr}", "--remote", RPC], timeout=30)
    if rc != 0:
        raise SystemExit("qeval failed: " + out[-500:])
    return out

def qrender(path):
    rc, out = run(["gnokey", "query", "vm/qeval", "--data", f'{PKG}.Render("{path}")', "--remote", RPC], timeout=30)
    if rc != 0:
        raise SystemExit("qrender failed: " + out[-500:])
    return out

def revision(asset):
    out = qeval(f'GetAssetRevision("{asset}")')
    m = re.search(r"\((\d+) int\)", out)
    if not m:
        raise SystemExit("revision parse failed: " + out)
    return int(m.group(1))

def status(asset):
    out = qeval(f'GetAssetStatus("{asset}")')
    m = re.search(r'\("([^"]+)" string\)', out)
    if not m:
        raise SystemExit("status parse failed: " + out)
    return m.group(1)

def assert_eq(name, got, want):
    ok = got == want
    evidence["assertions"].append({"name": name, "got": got, "want": want, "ok": ok})
    print(("PASS" if ok else "FAIL"), name, got, flush=True)
    if not ok:
        dump()
        raise SystemExit("assertion failed: " + name)

def register(asset):
    tx("admin", "RegisterAsset", [asset], note=f"register {asset}")

def dump():
    outj = root / "evidence" / f"onyx-e2e-{run_id}.json"
    outj.write_text(json.dumps(evidence, indent=2) + "\n")

def aid(n):
    return f"{prefix}-s{n:02d}"

try:
    # 1 normal issue/return
    a = aid(1); register(a)
    tx("desk", "IssueAsset", [a, ADDR["borrower"], revision(a)], note="01 normal issue")
    assert_eq("01 checked out", status(a), "CHECKED_OUT")
    tx("borrower", "ReturnAsset", [a, revision(a), 0], note="01 normal return")
    assert_eq("01 available", status(a), "AVAILABLE")

    # 2 fault return holds and blocks reissue
    a2 = aid(2); register(a2)
    tx("desk", "IssueAsset", [a2, ADDR["borrower"], revision(a2)], note="02 issue")
    tx("borrower", "ReturnAsset", [a2, revision(a2), 11], note="02 fault return")
    assert_eq("02 held", status(a2), "HELD")
    tx("desk", "IssueAsset", [a2, ADDR["borrower"], revision(a2)], expect=False, note="02 issue blocked in HELD", simulate=True)

    # 3 repair-recorded still blocks reissue
    tx("maintainer", "RecordRepair", [a2, revision(a2), 21], note="03 repair recorded")
    assert_eq("03 repair recorded", status(a2), "REPAIR_RECORDED")
    tx("desk", "IssueAsset", [a2, ADDR["borrower"], revision(a2)], expect=False, note="03 issue blocked in REPAIR_RECORDED", simulate=True)

    # 4 non-borrower return rejected
    a4 = aid(4); register(a4)
    tx("desk", "IssueAsset", [a4, ADDR["borrower"], revision(a4)], note="04 issue")
    tx("inspector", "ReturnAsset", [a4, revision(a4), 0], expect=False, note="04 non-borrower return rejected", simulate=True)
    tx("borrower", "ReturnAsset", [a4, revision(a4), 0], note="04 cleanup return")

    # 5 unauthorized repair rejected
    a5 = aid(5); register(a5)
    tx("desk", "PlaceHold", [a5, revision(a5), 31], note="05 place hold")
    tx("desk", "RecordRepair", [a5, revision(a5), 32], expect=False, note="05 unauthorized repair rejected", simulate=True)

    # 6 unauthorized clearance rejected
    tx("maintainer", "RecordRepair", [a5, revision(a5), 32], note="06 repair recorded")
    tx("desk", "ClearRepair", [a5, revision(a5)], expect=False, note="06 unauthorized clearance rejected", simulate=True)

    # 7 same signer cannot clear even when temporarily assigned as inspector
    tx("admin", "ConfigureRoles", [ADDR["desk"], ADDR["maintainer"], ADDR["maintainer"]], note="07 temporarily make maintainer inspector")
    tx("maintainer", "ClearRepair", [a5, revision(a5)], expect=False, note="07 same-signer clearance rejected", simulate=True)
    tx("admin", "ConfigureRoles", [ADDR["desk"], ADDR["maintainer"], ADDR["inspector"]], note="07 restore inspector")
    tx("inspector", "ClearRepair", [a5, revision(a5)], note="07 independent clearance cleanup")
    assert_eq("07 available after cleanup", status(a5), "AVAILABLE")

    # 8 stale issue rejected
    a8 = aid(8); register(a8)
    tx("desk", "IssueAsset", [a8, ADDR["borrower"], revision(a8) + 1], expect=False, note="08 stale issue rejected", simulate=True)
    tx("desk", "IssueAsset", [a8, ADDR["borrower"], revision(a8)], note="08 correct issue")
    tx("borrower", "ReturnAsset", [a8, revision(a8), 0], note="08 cleanup return")

    # 9 second fault invalidates pending clearance and stale repair revision
    a9 = aid(9); register(a9)
    tx("desk", "PlaceHold", [a9, revision(a9), 41], note="09 first hold")
    tx("maintainer", "RecordRepair", [a9, revision(a9), 42], note="09 first repair")
    stale_rev = revision(a9)
    tx("maintainer", "ReportFault", [a9, revision(a9), 43], note="09 second fault")
    tx("inspector", "ClearRepair", [a9, stale_rev], expect=False, note="09 pending clearance invalidated", simulate=True)
    tx("maintainer", "RecordRepair", [a9, revision(a9), 44], note="09 replacement repair")
    tx("inspector", "ClearRepair", [a9, stale_rev], expect=False, note="09 stale repair revision rejected", simulate=True)
    tx("inspector", "ClearRepair", [a9, revision(a9)], note="09 exact repair clearance")
    assert_eq("09 available after exact clearance", status(a9), "AVAILABLE")

    # 10 double issue rejected
    a10 = aid(10); register(a10)
    tx("desk", "IssueAsset", [a10, ADDR["borrower"], revision(a10)], note="10 first issue")
    tx("desk", "IssueAsset", [a10, ADDR["borrower"], revision(a10)], expect=False, note="10 double issue rejected", simulate=True)
    tx("borrower", "ReturnAsset", [a10, revision(a10), 0], note="10 cleanup return")

    # 11 bounded history and asset cap
    a11 = aid(11); register(a11)
    for cycle in range(9):
        tx("desk", "PlaceHold", [a11, revision(a11), 51], note=f"11 cycle {cycle+1} hold")
        tx("maintainer", "RecordRepair", [a11, revision(a11), 52], note=f"11 cycle {cycle+1} repair")
        tx("inspector", "ClearRepair", [a11, revision(a11)], note=f"11 cycle {cycle+1} clear")
    rendered = qrender("asset/" + a11)
    history_count = len(re.findall(r"\| \d+ \| [a-z-]+ \| `g1", rendered))
    evidence["assertions"].append({"name": "11 history capped", "got": history_count, "want": "<=8", "ok": 0 < history_count <= 8})
    print("PASS 11 history capped", history_count, flush=True)
    next_asset = 12
    while len(re.findall(r"\| `", qrender(""))) < 32:
        register(aid(next_asset))
        next_asset += 1
    tx("admin", "RegisterAsset", [aid(99)], expect=False, note="11 asset cap rejected", simulate=True)

    # 12 walletless render reflects cleared flow
    tx("inspector", "ClearRepair", [a2, revision(a2)], note="12 independent clearance")
    assert_eq("12 available", status(a2), "AVAILABLE")
    page = qrender("asset/" + a2)
    checks = ["repair-recorded", "repair-cleared", ADDR["inspector"], "AVAILABLE", "Cleared repair revision"]
    ok = all(x in page for x in checks)
    evidence["assertions"].append({"name": "12 walletless render", "got": page[-1000:], "want": checks, "ok": ok})
    print(("PASS" if ok else "FAIL"), "12 walletless render", flush=True)
    if not ok:
        raise SystemExit("render assertion failed")
finally:
    dump()

outj = root / "evidence" / f"onyx-e2e-{run_id}.json"
print("EVIDENCE", outj)
print("STEPS", len(evidence["steps"]), "ASSERTIONS", len(evidence["assertions"]))
