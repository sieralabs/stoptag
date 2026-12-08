#!/usr/bin/env python3
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

RPC = "https://rpc.onyx.testnets.gno.land:443"
CHAIN = "onyx-1"
HOME = os.path.expanduser("~/.stoptag-keys")
GAS_WANTED = "30000000"
GAS_FEE = "30000ugnot"
DEPLOY_GAS_WANTED = "35000000"
DEPLOY_GAS_FEE = "35000ugnot"
MAX_DEPOSIT = "1500000ugnot"
DEPLOY_MAX_DEPOSIT = "15000000ugnot"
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
target_override = os.environ.get("STOPTAG_PKG", "")
PKG = target_override or f"gno.land/r/{ADDR['admin']}/stoptagdemo{run_id[-8:]}"
evidence = {
    "run_id": run_id,
    "package": PKG,
    "chain_id": CHAIN,
    "rpc": RPC,
    "steps": [],
    "assertions": [],
}


def as_text(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode(errors="replace")
    return value


def run(cmd, input_text=None, timeout=90):
    try:
        p = subprocess.run(cmd, input=input_text, text=True, capture_output=True, timeout=timeout)
        return p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired as exc:
        out = as_text(exc.stdout) + as_text(exc.stderr)
        return 124, out + "\ncommand timed out"


def parse_tx_output(out):
    ok = bool(re.search(r"^OK!$", out, re.M))
    txh = (re.search(r"TX HASH:[ \t]*(\S+)", out) or [None, ""])[1]
    height = (re.search(r"HEIGHT:[ \t]*(\d+)", out) or [None, ""])[1]
    gas = (re.search(r"GAS USED:[ \t]*(\d+)", out) or [None, ""])[1]
    err = ""
    if "--= Error =--" in out:
        data = re.findall(r"^\s*Data:\s*(.+)$", out, re.M)
        err = " ".join(x.strip() for x in data)[:500]
        if not err:
            err = out[-500:]
    return ok, txh, height, gas, err


def append_step(item, passed):
    evidence["steps"].append(item)
    print(("PASS" if passed else "FAIL"), item["scenario"], item["role"], item["function"], item["tx_hash"] or item["error"][:100], flush=True)
    if not passed:
        dump()
        raise SystemExit("step failed: " + json.dumps(item))


def tx(role, func, args, expect=True, note="", simulate=False, pkg=None, expected_error=None):
    if not expect and not expected_error:
        raise ValueError("negative scenarios require expected_error")
    target = pkg or PKG
    cmd = [
        "gnokey", "maketx", "call", KEYS[role], "-home", HOME,
        "-insecure-password-stdin", "-pkgpath", target, "-func", func,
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
    ok, txh, height, gas, err = parse_tx_output(out)
    if expect:
        passed = ok
    else:
        passed = not ok and expected_error in out
    item = {
        "scenario": note,
        "role": role,
        "function": func,
        "package": target,
        "args": args,
        "expected": "success" if expect else "failure: " + expected_error,
        "ok": passed,
        "simulated": simulate,
        "tx_hash": txh if ok else "",
        "height": height,
        "gas_used": gas,
        "error": err,
    }
    append_step(item, passed)
    return item


def deploy_package(pkg, note):
    with tempfile.TemporaryDirectory(prefix="stoptag-deploy-") as tmp:
        tmpath = Path(tmp)
        package_name = pkg.rsplit("/", 1)[-1]
        source = (root / "realm" / "stoptag" / "stoptag.gno").read_text()
        # Replace the COMPLETE package declaration. A literal replace of
        # "package stoptag" also matches the prefix of "package stoptagapp"
        # (the current source name) and leaves a stray "app" suffix, so the
        # generated package name would differ from its path and Gno would
        # reject the deployment before the scenarios run.
        source = re.sub(r"^package\s+\w+", f"package {package_name}", source, count=1, flags=re.M)
        (tmpath / "stoptag.gno").write_text(source)
        (tmpath / "gnomod.toml").write_text(f'module = "{pkg}"\ngno = "0.9"\n')
        cmd = [
            "gnokey", "maketx", "addpkg", KEYS["admin"], "-home", HOME,
            "-insecure-password-stdin", "-pkgdir", tmp, "-pkgpath", pkg,
            "-gas-fee", DEPLOY_GAS_FEE, "-gas-wanted", DEPLOY_GAS_WANTED,
            "-max-deposit", DEPLOY_MAX_DEPOSIT, "-chainid", CHAIN, "-remote", RPC,
        ]
        rc, out = run(cmd, password + "\n", timeout=150)
    ok, txh, height, gas, err = parse_tx_output(out)
    item = {
        "scenario": note,
        "role": "admin",
        "function": "AddPackage",
        "package": pkg,
        "args": [pkg],
        "expected": "success",
        "ok": ok,
        "simulated": False,
        "tx_hash": txh if ok else "",
        "height": height,
        "gas_used": gas,
        "error": err,
    }
    append_step(item, ok)
    wait_package_active(pkg)
    return item


def wait_package_active(pkg):
    deadline = time.time() + 180
    while time.time() < deadline:
        rc, out = run(["gnokey", "query", "vm/qeval", "--data", f'{pkg}.GetAssetRevision("nonexistent")', "--remote", RPC], timeout=30)
        if rc == 0:
            print("PASS package active", pkg, flush=True)
            return
        time.sleep(3)
    raise SystemExit("package was not activated by an Onyx package approver within 180 seconds: " + pkg)


def qeval(expr, pkg=None):
    target = pkg or PKG
    rc, out = run(["gnokey", "query", "vm/qeval", "--data", f"{target}.{expr}", "--remote", RPC], timeout=30)
    if rc != 0:
        raise SystemExit("qeval failed: " + out[-500:])
    return out


def qrender(path, pkg=None):
    return qeval(f'Render("{path}")', pkg=pkg)


def revision(asset, pkg=None):
    out = qeval(f'GetAssetRevision("{asset}")', pkg=pkg)
    m = re.search(r"\((\d+) int\)", out)
    if not m:
        raise SystemExit("revision parse failed: " + out)
    return int(m.group(1))


def status(asset, pkg=None):
    out = qeval(f'GetAssetStatus("{asset}")', pkg=pkg)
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


def assert_contains(name, text, needles):
    missing = [x for x in needles if x not in text]
    ok = not missing
    evidence["assertions"].append({"name": name, "got": text[-1200:], "want": needles, "missing": missing, "ok": ok})
    print(("PASS" if ok else "FAIL"), name, flush=True)
    if not ok:
        dump()
        raise SystemExit("assertion failed: " + name)


def register(asset, pkg=None):
    tx("admin", "RegisterAsset", [asset], note=f"register {asset}", pkg=pkg)


def dump():
    outj = root / "evidence" / f"onyx-e2e-{run_id}.json"
    outj.write_text(json.dumps(evidence, indent=2) + "\n")


def aid(n):
    return f"{prefix}-s{n:02d}"


def capaid(n):
    return f"c{run_id[-6:]}-s{n:02d}"


def validate_target_roles():
    rendered = qrender("")
    for role, label in [
        ("admin", "Admin"),
        ("desk", "Desk"),
        ("maintainer", "Maintainer"),
        ("inspector", "Inspector"),
    ]:
        match = re.search(rf"- {label}: `(g1[a-z0-9]+)`", rendered)
        got = match.group(1) if match else ""
        if got != ADDR[role]:
            raise SystemExit(
                f"target realm {label.lower()} role mismatch: got {got or 'unparsed'}, "
                f"want {ADDR[role]}; use a fresh deployment or a realm initialized with the Lane 2 test wallets"
            )
    print("PASS target roles match Lane 2 wallets", flush=True)


fatal_error = None
try:
    if not target_override or os.environ.get("STOPTAG_DEPLOY") == "1":
        deploy_package(PKG, "00 deploy target realm")
    if not target_override or os.environ.get("STOPTAG_INITIALIZE") == "1" or os.environ.get("STOPTAG_DEPLOY") == "1":
        tx("admin", "Initialize", [ADDR["desk"], ADDR["maintainer"], ADDR["inspector"]], note="00 initialize target roles")
    validate_target_roles()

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
    tx("desk", "IssueAsset", [a2, ADDR["borrower"], revision(a2)], expect=False, note="02 issue blocked in HELD", simulate=True, expected_error="asset is not available")

    # 3 repair-recorded still blocks reissue
    tx("maintainer", "RecordRepair", [a2, revision(a2), 21], note="03 repair recorded")
    assert_eq("03 repair recorded", status(a2), "REPAIR_RECORDED")
    tx("desk", "IssueAsset", [a2, ADDR["borrower"], revision(a2)], expect=False, note="03 issue blocked in REPAIR_RECORDED", simulate=True, expected_error="asset is not available")

    # 4 non-borrower return rejected
    a4 = aid(4); register(a4)
    tx("desk", "IssueAsset", [a4, ADDR["borrower"], revision(a4)], note="04 issue")
    tx("inspector", "ReturnAsset", [a4, revision(a4), 0], expect=False, note="04 non-borrower return rejected", simulate=True, expected_error="only recorded borrower can return")
    tx("borrower", "ReturnAsset", [a4, revision(a4), 0], note="04 cleanup return")

    # 5 unauthorized repair rejected
    a5 = aid(5); register(a5)
    tx("desk", "PlaceHold", [a5, revision(a5), 31], note="05 place hold")
    tx("desk", "RecordRepair", [a5, revision(a5), 32], expect=False, note="05 unauthorized repair rejected", simulate=True, expected_error="unauthorized maintainer")

    # 6 unauthorized clearance rejected
    tx("maintainer", "RecordRepair", [a5, revision(a5), 32], note="06 repair recorded")
    tx("desk", "ClearRepair", [a5, revision(a5)], expect=False, note="06 unauthorized clearance rejected", simulate=True, expected_error="unauthorized inspector")

    # 7 same signer cannot clear even when temporarily assigned as inspector
    tx("admin", "ConfigureRoles", [ADDR["desk"], ADDR["maintainer"], ADDR["maintainer"]], note="07 temporarily make maintainer inspector")
    try:
        tx("maintainer", "ClearRepair", [a5, revision(a5)], expect=False, note="07 same-signer clearance rejected", simulate=True, expected_error="repairer cannot clear own repair")
    finally:
        try:
            tx("admin", "ConfigureRoles", [ADDR["desk"], ADDR["maintainer"], ADDR["inspector"]], note="07 restore inspector")
        except SystemExit:
            print("RECOVERY REQUIRED: admin must restore the intended inspector role", flush=True)
            raise
    tx("inspector", "ClearRepair", [a5, revision(a5)], note="07 independent clearance cleanup")
    assert_eq("07 available after cleanup", status(a5), "AVAILABLE")

    # 8 stale issue rejected
    a8 = aid(8); register(a8)
    tx("desk", "IssueAsset", [a8, ADDR["borrower"], revision(a8) + 1], expect=False, note="08 stale issue rejected", simulate=True, expected_error="stale asset revision")
    tx("desk", "IssueAsset", [a8, ADDR["borrower"], revision(a8)], note="08 correct issue")
    tx("borrower", "ReturnAsset", [a8, revision(a8), 0], note="08 cleanup return")

    # 9 second fault invalidates pending clearance and stale repair revision
    a9 = aid(9); register(a9)
    tx("desk", "PlaceHold", [a9, revision(a9), 41], note="09 first hold")
    tx("maintainer", "RecordRepair", [a9, revision(a9), 42], note="09 first repair")
    stale_rev = revision(a9)
    tx("maintainer", "ReportFault", [a9, revision(a9), 43], note="09 second fault")
    tx("inspector", "ClearRepair", [a9, stale_rev], expect=False, note="09 pending clearance invalidated", simulate=True, expected_error="no repair is pending clearance")
    tx("maintainer", "RecordRepair", [a9, revision(a9), 44], note="09 replacement repair")
    tx("inspector", "ClearRepair", [a9, stale_rev], expect=False, note="09 stale repair revision rejected", simulate=True, expected_error="stale repair revision")
    tx("inspector", "ClearRepair", [a9, revision(a9)], note="09 exact repair clearance")
    assert_eq("09 available after exact clearance", status(a9), "AVAILABLE")

    # 10 double issue rejected
    a10 = aid(10); register(a10)
    tx("desk", "IssueAsset", [a10, ADDR["borrower"], revision(a10)], note="10 first issue")
    tx("desk", "IssueAsset", [a10, ADDR["borrower"], revision(a10)], expect=False, note="10 double issue rejected", simulate=True, expected_error="asset is not available")
    tx("borrower", "ReturnAsset", [a10, revision(a10), 0], note="10 cleanup return")

    # 11 bounded history on the target realm
    a11 = aid(11); register(a11)
    for cycle in range(9):
        tx("desk", "PlaceHold", [a11, revision(a11), 51], note=f"11 cycle {cycle+1} hold")
        tx("maintainer", "RecordRepair", [a11, revision(a11), 52], note=f"11 cycle {cycle+1} repair")
        tx("inspector", "ClearRepair", [a11, revision(a11)], note=f"11 cycle {cycle+1} clear")
    rendered = qrender("asset/" + a11)
    history_count = len(re.findall(r"\| \d+ \| [a-z-]+ \| `g1", rendered))
    assert_eq("11 history capped", history_count, 8)

    # 11 asset cap on a separate disposable realm, preserving the target below cap
    cap_pkg = f"gno.land/r/{ADDR['admin']}/stoptagcap{run_id[-8:]}"
    evidence["capacity_package"] = cap_pkg
    deploy_package(cap_pkg, "11 deploy disposable capacity realm")
    tx("admin", "Initialize", [ADDR["desk"], ADDR["maintainer"], ADDR["inspector"]], note="11 initialize capacity roles", pkg=cap_pkg)
    for n in range(1, 33):
        register(capaid(n), pkg=cap_pkg)
    tx("admin", "RegisterAsset", [capaid(99)], expect=False, note="11 asset cap rejected", simulate=True, pkg=cap_pkg, expected_error="asset limit reached")

    # 12 walletless render reflects cleared flow
    tx("inspector", "ClearRepair", [a2, revision(a2)], note="12 independent clearance")
    assert_eq("12 available", status(a2), "AVAILABLE")
    page = qrender("asset/" + a2)
    assert_contains("12 walletless render", page, ["repair-recorded", "repair-cleared", ADDR["inspector"], "AVAILABLE", "Cleared repair revision"])
    index = qrender("")
    web_path = PKG.removeprefix("gno.land/")
    assert_contains("12 index asset link", index, [f"](/{web_path}:asset/{a2})"])
except BaseException as exc:
    fatal_error = str(exc)
    raise
finally:
    steps_ok = all(step.get("ok") for step in evidence["steps"])
    assertions_ok = all(item.get("ok") for item in evidence["assertions"])
    evidence["result"] = {
        "status": "pass" if fatal_error is None and steps_ok and assertions_ok else "fail",
        "steps_total": len(evidence["steps"]),
        "steps_passed": sum(1 for step in evidence["steps"] if step.get("ok")),
        "assertions_total": len(evidence["assertions"]),
        "assertions_passed": sum(1 for item in evidence["assertions"] if item.get("ok")),
        "fatal_error": fatal_error or "",
    }
    dump()

outj = root / "evidence" / f"onyx-e2e-{run_id}.json"
print("EVIDENCE", outj)
print("STEPS", len(evidence["steps"]), "ASSERTIONS", len(evidence["assertions"]))
