(() => {
  "use strict";

  const state = {
    desk: null,
    filter: "ALL",
    search: "",
    selectedId: null,
    pendingUrlSelection: null,
    simMode: "issue",
    loading: false,
    maintAddrFull: "",
    inspAddrFull: "",
  };

  const els = {
    chainDot: document.getElementById("chainDot"),
    chainText: document.getElementById("chainText"),
    gnowebRealmLink: document.getElementById("gnowebRealmLink"),
    pkgPathInline: document.getElementById("pkgPathInline"),
    copyPkgBtn: document.getElementById("copyPkgBtn"),
    heroBlockTime: document.getElementById("heroBlockTime"),
    heroCachedAt: document.getElementById("heroCachedAt"),
    refreshBtn: document.getElementById("refreshBtn"),
    rpcBanner: document.getElementById("rpcBanner"),
    statTotal: document.getElementById("statTotal"),
    statCheckedOutNote: document.getElementById("statCheckedOutNote"),
    statAvailable: document.getElementById("statAvailable"),
    statHeld: document.getElementById("statHeld"),
    statRepair: document.getElementById("statRepair"),
    assetCountPill: document.getElementById("assetCountPill"),
    searchInput: document.getElementById("searchInput"),
    filterBar: document.getElementById("filterBar"),
    assetList: document.getElementById("assetList"),
    inspectorEmpty: document.getElementById("inspectorEmpty"),
    inspectorBody: document.getElementById("inspectorBody"),
    inspId: document.getElementById("inspId"),
    inspStatus: document.getElementById("inspStatus"),
    inspMeta: document.getElementById("inspMeta"),
    inspPrintBtn: document.getElementById("inspPrintBtn"),
    inspGnowebLink: document.getElementById("inspGnowebLink"),
    detailKvGrid: document.getElementById("detailKvGrid"),
    stepperNote: document.getElementById("stepperNote"),
    custodyStepper: document.getElementById("custodyStepper"),
    blockedBanner: document.getElementById("blockedBanner"),
    blockedTitle: document.getElementById("blockedTitle"),
    blockedDesc: document.getElementById("blockedDesc"),
    sepBadge: document.getElementById("sepBadge"),
    maintStatusPill: document.getElementById("maintStatusPill"),
    signerMaintainer: document.getElementById("signerMaintainer"),
    copyMaintBtn: document.getElementById("copyMaintBtn"),
    signerMaintainerNote: document.getElementById("signerMaintainerNote"),
    inspStatusPill: document.getElementById("inspStatusPill"),
    signerInspector: document.getElementById("signerInspector"),
    copyInspBtn: document.getElementById("copyInspBtn"),
    signerInspectorNote: document.getElementById("signerInspectorNote"),
    simModeBar: document.getElementById("simModeBar"),
    simVerdict: document.getElementById("simVerdict"),
    simDetail: document.getElementById("simDetail"),
    cliCode: document.getElementById("cliCode"),
    copyCliBtn: document.getElementById("copyCliBtn"),
    qrTagStatus: document.getElementById("qrTagStatus"),
    qrImg: document.getElementById("qrImg"),
    qrTagId: document.getElementById("qrTagId"),
    qrTagRev: document.getElementById("qrTagRev"),
    printTagBtn: document.getElementById("printTagBtn"),
    historyCount: document.getElementById("historyCount"),
    historyBody: document.getElementById("historyBody"),
    roleGrid: document.getElementById("roleGrid"),
  };

  function safeExternalUrl(raw) {
    if (typeof raw !== "string") return "#";
    try {
      const u = new URL(raw);
      if (u.protocol === "https:" || u.protocol === "http:") {
        return u.toString();
      }
    } catch (_err) {
      return "#";
    }
    return "#";
  }

  function shellQuote(raw) {
    const str = String(raw ?? "");
    if (/^[a-zA-Z0-9_./:@-]+$/.test(str)) {
      return str;
    }
    return `'${str.replace(/'/g, "'\\''")}'`;
  }

  function shortAddr(addr) {
    if (!addr) return "--";
    if (addr.length <= 18) return addr;
    return `${addr.slice(0, 10)}...${addr.slice(-6)}`;
  }

  function formatTs(ts) {
    if (!ts) return "--";
    return ts.replace("T", " ").replace(/\.\d+Z$/, "Z");
  }

  const ALLOWED_STATUSES = new Set(["AVAILABLE", "CHECKED_OUT", "HELD", "REPAIR_RECORDED"]);

  function statusClass(status, prefix = "status") {
    return ALLOWED_STATUSES.has(status) ? `${prefix}-${status}` : `${prefix}-UNKNOWN`;
  }

  function clearEl(node) {
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function copyWithFeedback(text, btn, defaultLabel) {
    if (!text) return;
    const onCopied = () => {
      btn.textContent = "Copied!";
      window.setTimeout(() => {
        btn.textContent = defaultLabel;
      }, 1400);
    };
    const legacyCopy = () => {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try {
        if (document.execCommand("copy")) {
          onCopied();
        }
      } catch (_err) {
        // Ignore copy fallback failures
      }
      document.body.removeChild(ta);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(onCopied).catch(legacyCopy);
    } else {
      legacyCopy();
    }
  }

  function getInitialAssetParam() {
    const params = new URLSearchParams(window.location.search);
    const qAsset = params.get("asset");
    if (qAsset) return qAsset;
    if (window.location.hash.startsWith("#asset/")) {
      try {
        return decodeURIComponent(window.location.hash.slice("#asset/".length));
      } catch (_err) {
        return null;
      }
    }
    return null;
  }

  function updateUrlSelection(assetId) {
    if (!assetId) return;
    try {
      const url = new URL(window.location.href);
      url.searchParams.set("asset", assetId);
      window.history.replaceState({}, "", url.toString());
    } catch (_err) {
      // Ignore history errors
    }
  }

  function renderTopAndSummary(desk) {
    const net = desk.network || "onyx-1";
    const height = typeof desk.height === "number" ? `#${desk.height}` : "--";
    els.chainText.textContent = `${net} · Block ${height}`;
    els.chainDot.className = desk.rpc_error ? "pulse-dot stale" : "pulse-dot";

    const pkgPath = desk.pkg_path || "";
    els.pkgPathInline.textContent = pkgPath;
    els.pkgPathInline.title = pkgPath;
    els.gnowebRealmLink.href = safeExternalUrl(desk.gnoweb_url);
    els.heroBlockTime.textContent = formatTs(desk.block_time);
    els.heroCachedAt.textContent = formatTs(desk.cached_at);

    if (desk.rpc_error) {
      els.rpcBanner.textContent = `RPC hiccup (${desk.rpc_error}) — serving last verified on-chain snapshot.`;
      els.rpcBanner.classList.remove("hidden");
    } else {
      els.rpcBanner.classList.add("hidden");
    }

    const s = desk.summary || {};
    els.statTotal.textContent = String(s.total ?? 0);
    els.statCheckedOutNote.textContent = `Checked out: ${s.checked_out ?? 0}`;
    els.statAvailable.textContent = String(s.available ?? 0);
    els.statHeld.textContent = String(s.held ?? 0);
    els.statRepair.textContent = String(s.repair_recorded ?? 0);
  }

  function filteredAssets() {
    if (!state.desk || !Array.isArray(state.desk.assets)) return [];
    const q = state.search.trim().toLowerCase();
    return state.desk.assets.filter((asset) => {
      if (state.filter !== "ALL" && asset.status !== state.filter) {
        return false;
      }
      if (!q) return true;
      const fields = [
        asset.id,
        asset.status,
        asset.borrower || "",
        asset.repairer || "",
        asset.cleared_by || "",
      ];
      if (Array.isArray(asset.history)) {
        for (const h of asset.history) {
          fields.push(h.actor || "", h.transition || "");
        }
      }
      return fields.some((f) => String(f).toLowerCase().includes(q));
    });
  }

  function syncBoardSelection() {
    for (const btn of els.assetList.querySelectorAll(".asset-item")) {
      const isSelected = btn.dataset.assetId === state.selectedId;
      btn.classList.toggle("selected", isSelected);
      btn.setAttribute("aria-selected", isSelected ? "true" : "false");
    }
  }

  function renderBoard() {
    const activeEl = document.activeElement;
    const focusedAssetId =
      activeEl && els.assetList.contains(activeEl) ? activeEl.dataset.assetId : null;
    clearEl(els.assetList);
    const items = filteredAssets();
    const total = Array.isArray(state.desk && state.desk.assets) ? state.desk.assets.length : 0;
    els.assetCountPill.textContent = items.length === total ? `${total} items` : `${items.length} / ${total}`;

    if (items.length === 0) {
      const empty = document.createElement("div");
      empty.className = "empty-state";
      empty.textContent = "No equipment matches the current filter.";
      els.assetList.appendChild(empty);
      if (focusedAssetId) {
        els.searchInput.focus({ preventScroll: true });
      }
      return;
    }

    for (const asset of items) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `asset-item ${statusClass(asset.status, "accent")}${asset.id === state.selectedId ? " selected" : ""}`;
      btn.dataset.assetId = asset.id;
      btn.setAttribute("role", "option");
      btn.setAttribute("aria-selected", asset.id === state.selectedId ? "true" : "false");

      const top = document.createElement("div");
      top.className = "asset-item-top";

      const idEl = document.createElement("span");
      idEl.className = "asset-item-id";
      idEl.textContent = asset.id;

      const badge = document.createElement("span");
      badge.className = `status-badge ${statusClass(asset.status)}`;
      badge.textContent = asset.status;

      top.appendChild(idEl);
      top.appendChild(badge);

      const meta = document.createElement("div");
      meta.className = "asset-item-meta";

      const revEl = document.createElement("span");
      revEl.textContent = `REV ${asset.revision}`;

      const noteEl = document.createElement("span");
      if (asset.status === "HELD" && asset.fault_code) {
        noteEl.textContent = `Fault #${asset.fault_code} · Blocked`;
      } else if (asset.status === "REPAIR_RECORDED") {
        noteEl.textContent = `Repair #${asset.repair_code || "-"} @ r${asset.repair_revision || "-"}`;
      } else if (asset.status === "CHECKED_OUT" && asset.borrower) {
        noteEl.textContent = `Borrower ${shortAddr(asset.borrower)}`;
      } else if (asset.distinct_clearance === true && asset.cleared_revision) {
        noteEl.textContent = `Cleared r${asset.cleared_revision} · Ready`;
      } else {
        noteEl.textContent = `Block #${asset.updated_height ?? "--"}`;
      }

      meta.appendChild(revEl);
      meta.appendChild(noteEl);

      btn.appendChild(top);
      btn.appendChild(meta);
      btn.addEventListener("click", () => {
        state.pendingUrlSelection = null;
        state.selectedId = asset.id;
        updateUrlSelection(asset.id);
        syncBoardSelection();
        renderInspector(asset);
      });
      els.assetList.appendChild(btn);
      if (focusedAssetId && asset.id === focusedAssetId) {
        btn.focus({ preventScroll: true });
      }
    }
    if (focusedAssetId && !els.assetList.contains(document.activeElement)) {
      const fallbackBtn = els.assetList.querySelector(".asset-item");
      if (fallbackBtn) {
        fallbackBtn.focus({ preventScroll: true });
      } else {
        els.searchInput.focus({ preventScroll: true });
      }
    }
  }

  function addSpecCell(label, value, fullTitle) {
    const cell = document.createElement("div");
    cell.className = "spec-cell";
    const k = document.createElement("div");
    k.className = "spec-label";
    k.textContent = label;
    const v = document.createElement("div");
    v.className = "spec-val";
    v.textContent = value;
    if (fullTitle) {
      v.title = fullTitle;
    }
    cell.appendChild(k);
    cell.appendChild(v);
    els.detailKvGrid.appendChild(cell);
  }

  function renderCustodyStepper(asset) {
    clearEl(els.custodyStepper);
    const stages = [
      { key: "AVAILABLE", idx: "01", label: "AVAILABLE" },
      { key: "CHECKED_OUT", idx: "02", label: "CHECKED OUT" },
      { key: "HELD", idx: "03", label: "HELD (FAULT)" },
      { key: "REPAIR_RECORDED", idx: "04", label: "REPAIR REC." },
      { key: "CLEARED", idx: "05", label: "CLEARED" },
    ];

    const orderMap = {
      AVAILABLE: 0,
      CHECKED_OUT: 1,
      HELD: 2,
      REPAIR_RECORDED: 3,
    };
    const activeIdx = orderMap[asset.status] ?? 0;
    const wasCleared = asset.status === "AVAILABLE" && asset.distinct_clearance === true;

    stages.forEach((stage, i) => {
      const node = document.createElement("div");
      node.className = "step-node";

      if (stage.key === asset.status) {
        node.classList.add(`active-${asset.status}`);
      } else if (stage.key === "CLEARED" && wasCleared) {
        node.classList.add("active-CLEARED");
      } else if (wasCleared || i < activeIdx) {
        node.classList.add("reached");
      }

      const idxEl = document.createElement("span");
      idxEl.className = "step-idx";
      idxEl.textContent = stage.idx;

      const nameEl = document.createElement("span");
      nameEl.className = "step-name";
      nameEl.textContent = stage.label;

      node.appendChild(idxEl);
      node.appendChild(nameEl);
      els.custodyStepper.appendChild(node);
    });

    if (asset.status === "HELD") {
      els.stepperNote.textContent = `Reissue blocked · Fault #${asset.fault_code ?? "--"}`;
    } else if (asset.status === "REPAIR_RECORDED") {
      els.stepperNote.textContent = `Pending distinct Inspector ClearRepair(r${asset.repair_revision ?? asset.revision})`;
    } else if (asset.status === "CHECKED_OUT") {
      els.stepperNote.textContent = `Checked out to ${shortAddr(asset.borrower)}`;
    } else if (wasCleared) {
      els.stepperNote.textContent = `Repair rev ${asset.cleared_revision ?? "--"} cleared · Available`;
    } else {
      els.stepperNote.textContent = `At desk · Ready for IssueAsset(r${asset.revision})`;
    }
  }

  function buildGuardSimulation(asset, desk, mode) {
    const pkgPath = shellQuote(desk.pkg_path || "");
    const chainId = shellQuote(desk.network || "onyx-1");
    const remote = shellQuote("https://rpc.onyx.testnets.gno.land:443");
    const assetArg = shellQuote(asset.id);
    const roles = desk.roles || {};
    const borrowerArg = shellQuote(roles.inspector || "BORROWER_ADDRESS");
    const rev = Number.isInteger(asset.revision) ? asset.revision : 1;

    if (mode === "clear_same") {
      const rawRepairRev = asset.repair_revision ?? rev;
      const repairRev = Number.isInteger(rawRepairRev) ? String(rawRepairRev) : shellQuote(rawRepairRev);
      const maintAddr = asset.repairer || roles.maintainer || "";
      const inspAddr = roles.inspector || "";
      let verdictClass = "rejected";
      let verdictText = "REJECTED";
      let detail = "VM panic: unauthorized inspector";

      if (maintAddr && inspAddr && maintAddr === inspAddr) {
        detail =
          asset.status === "REPAIR_RECORDED"
            ? "VM panic: repairer cannot clear own repair"
            : "VM panic: no repair is pending clearance";
      } else if (asset.status !== "REPAIR_RECORDED") {
        detail = "VM panic: unauthorized inspector (and no repair pending)";
      }

      const cli = [
        `gnokey maketx call -pkgpath ${pkgPath} \\`,
        `  -func ClearRepair -args ${assetArg} -args ${repairRev} \\`,
        `  -gas-fee 35000ugnot -gas-wanted 35000000 -max-deposit 1500000ugnot \\`,
        `  -chainid ${chainId} -remote ${remote} -simulate=only MAINTAINER_KEY`,
      ].join("\n");
      return { verdictClass, verdictText, detail, cli };
    }

    if (mode === "stale_rev") {
      const staleRev = Math.max(0, rev - 1);
      const cli = [
        `gnokey maketx call -pkgpath ${pkgPath} \\`,
        `  -func IssueAsset -args ${assetArg} -args ${borrowerArg} -args ${staleRev} \\`,
        `  -gas-fee 35000ugnot -gas-wanted 35000000 -max-deposit 1500000ugnot \\`,
        `  -chainid ${chainId} -remote ${remote} -simulate=only DESK_KEY`,
      ].join("\n");
      return {
        verdictClass: "rejected",
        verdictText: "REJECTED",
        detail: `VM panic: stale asset revision (expected ${staleRev} != live ${rev})`,
        cli,
      };
    }

    // Default: "issue" -> IssueAsset (Desk)
    const allowed = asset.status === "AVAILABLE";
    const cli = [
      `gnokey maketx call -pkgpath ${pkgPath} \\`,
      `  -func IssueAsset -args ${assetArg} -args ${borrowerArg} -args ${rev} \\`,
      `  -gas-fee 35000ugnot -gas-wanted 35000000 -max-deposit 1500000ugnot \\`,
      `  -chainid ${chainId} -remote ${remote} -simulate=only DESK_KEY`,
    ].join("\n");
    return {
      verdictClass: allowed ? "allowed" : "rejected",
      verdictText: allowed ? "ALLOWED" : "REJECTED",
      detail: allowed
        ? `AVAILABLE -> CHECKED_OUT at rev ${rev + 1}`
        : `VM panic: asset is not available (${asset.status})`,
      cli,
    };
  }

  function renderSimulator(asset) {
    if (!asset || !state.desk) return;
    const sim = buildGuardSimulation(asset, state.desk, state.simMode);
    els.simVerdict.className = `sim-verdict ${sim.verdictClass}`;
    els.simVerdict.textContent = sim.verdictText;
    els.simDetail.textContent = sim.detail;
    els.simDetail.title = sim.detail;
    els.cliCode.textContent = sim.cli;
  }

  function inferRoleTag(actor, transition, roles) {
    if (!actor || !roles) return null;
    if (actor === roles.maintainer) return "Maintainer";
    if (actor === roles.inspector) return "Inspector";
    if (actor === roles.admin && actor === roles.desk) {
      return transition === "registered" ? "Admin" : "Desk";
    }
    if (actor === roles.desk) return "Desk";
    if (actor === roles.admin) return "Admin";
    if (transition === "returned" || transition === "fault-returned") return "Borrower";
    return null;
  }

  function txBadgeClass(transition) {
    const allowed = new Set([
      "registered",
      "issued",
      "returned",
      "fault-returned",
      "held",
      "fault-reported",
      "repair-recorded",
      "repair-cleared",
    ]);
    return allowed.has(transition) ? `tx-badge tx-${transition}` : "tx-badge";
  }

  function renderInspector(asset) {
    if (!asset || !state.desk) {
      if (els.inspectorBody.contains(document.activeElement)) {
        const firstRow = els.assetList.querySelector(".asset-item");
        if (firstRow) {
          firstRow.focus({ preventScroll: true });
        } else {
          els.searchInput.focus({ preventScroll: true });
        }
      }
      els.inspectorEmpty.classList.remove("hidden");
      els.inspectorBody.classList.add("hidden");
      return;
    }

    els.inspectorEmpty.classList.add("hidden");
    els.inspectorBody.classList.remove("hidden");

    els.inspId.textContent = asset.id;
    els.inspStatus.className = `status-badge ${statusClass(asset.status)}`;
    els.inspStatus.textContent = asset.status;
    els.inspMeta.textContent = `Rev ${asset.revision} · Block #${asset.updated_height ?? "--"} · ${formatTs(asset.updated_at)}`;

    const safeGnoweb = safeExternalUrl(asset.gnoweb_url);
    els.inspGnowebLink.href = safeGnoweb;

    // Strictly 4 cells in the segmented spec strip
    clearEl(els.detailKvGrid);
    addSpecCell("Revision", `Rev ${asset.revision}`);
    addSpecCell("Updated Block", asset.updated_height !== null && asset.updated_height !== undefined ? `#${asset.updated_height}` : "--");
    addSpecCell("Updated UTC", formatTs(asset.updated_at));
    if (asset.status === "HELD") {
      addSpecCell("Custody / Code", `Fault #${asset.fault_code ?? "--"}`);
    } else if (asset.status === "REPAIR_RECORDED") {
      addSpecCell("Custody / Code", `Repair #${asset.repair_code ?? "--"} (r${asset.repair_revision ?? "--"})`);
    } else if (asset.status === "CHECKED_OUT") {
      addSpecCell("Custody / Code", shortAddr(asset.borrower), asset.borrower || "");
    } else if (asset.distinct_clearance === true && asset.cleared_revision) {
      addSpecCell("Custody / Code", `At Desk · Cleared r${asset.cleared_revision}`);
    } else {
      addSpecCell("Custody / Code", "At Desk");
    }

    renderCustodyStepper(asset);

    if (asset.status === "HELD") {
      els.blockedBanner.className = "alert-banner";
      els.blockedTitle.textContent = `REISSUE BLOCKED ON-CHAIN · FAULT #${asset.fault_code ?? "--"}`;
      els.blockedDesc.textContent =
        "IssueAsset panics with 'asset is not available'. Maintainer must call RecordRepair, then a distinct Inspector must call ClearRepair on that exact repair revision.";
    } else if (asset.status === "REPAIR_RECORDED") {
      els.blockedBanner.className = "alert-banner repair";
      els.blockedTitle.textContent = `REISSUE BLOCKED ON-CHAIN · PENDING CLEARANCE @ REV ${asset.repair_revision ?? asset.revision}`;
      els.blockedDesc.textContent =
        "Repair is recorded, but IssueAsset remains blocked until a distinct Inspector calls ClearRepair on the exact repair revision.";
    } else {
      els.blockedBanner.className = "alert-banner hidden";
    }

    const roles = state.desk.roles || {};
    const maintAddr = asset.repairer || roles.maintainer || "";
    const inspAddr = asset.cleared_by || roles.inspector || "";
    state.maintAddrFull = maintAddr;
    state.inspAddrFull = inspAddr;

    els.signerMaintainer.textContent = shortAddr(maintAddr);
    els.signerMaintainer.title = maintAddr || "--";
    els.signerInspector.textContent = shortAddr(inspAddr);
    els.signerInspector.title = inspAddr || "--";

    if (asset.distinct_clearance === true) {
      els.sepBadge.className = "sep-badge ok";
      els.sepBadge.textContent = "VERIFIED DISTINCT SIGNERS";
      els.maintStatusPill.className = "signer-pill ok";
      els.maintStatusPill.textContent = `ATTESTED REV ${asset.repair_revision ?? "--"}`;
      els.inspStatusPill.className = "signer-pill ok";
      els.inspStatusPill.textContent = "VERIFIED DISTINCT SIGNERS";
      els.signerMaintainerNote.textContent = `RecordRepair #${asset.repair_code ?? "--"} at rev ${asset.repair_revision ?? "--"}`;
      els.signerInspectorNote.textContent = `ClearRepair at rev ${asset.cleared_revision ?? "--"} (distinct signer)`;
    } else if (asset.repairer && !asset.cleared_by) {
      els.sepBadge.className = "sep-badge pending";
      els.sepBadge.textContent = "AWAITING DISTINCT INSPECTOR";
      els.maintStatusPill.className = "signer-pill ok";
      els.maintStatusPill.textContent = `ATTESTED REV ${asset.repair_revision ?? "--"}`;
      els.inspStatusPill.className = "signer-pill pending";
      els.inspStatusPill.textContent = "AWAITING DISTINCT INSPECTOR";
      els.signerMaintainerNote.textContent = `RecordRepair #${asset.repair_code ?? "--"} at rev ${asset.repair_revision ?? "--"}`;
      els.signerInspectorNote.textContent = "Inspector must differ from Maintainer";
    } else if (asset.distinct_clearance === false) {
      const sameSigner = Boolean(asset.repairer && asset.cleared_by && asset.repairer === asset.cleared_by);
      els.sepBadge.className = "sep-badge warn";
      els.sepBadge.textContent = sameSigner ? "SAME-SIGNER WARNING" : "REVISION MISMATCH";
      els.maintStatusPill.className = "signer-pill";
      els.maintStatusPill.textContent = "CHECK";
      els.inspStatusPill.className = "signer-pill";
      els.inspStatusPill.textContent = "CHECK";
      els.signerMaintainerNote.textContent = sameSigner ? "Repairer matches clearer" : `Repair rev ${asset.repair_revision ?? "--"}`;
      els.signerInspectorNote.textContent = sameSigner ? "Clearer matches repairer" : `Cleared rev ${asset.cleared_revision ?? "--"}`;
    } else {
      els.sepBadge.className = "sep-badge";
      els.sepBadge.textContent = "ROLE SEPARATION ACTIVE";
      els.maintStatusPill.className = "signer-pill";
      els.maintStatusPill.textContent = "STANDBY";
      els.inspStatusPill.className = "signer-pill";
      els.inspStatusPill.textContent = "STANDBY";
      els.signerMaintainerNote.textContent = "Authorized Maintainer role (RecordRepair)";
      els.signerInspectorNote.textContent = "Authorized Inspector role (ClearRepair)";
    }

    renderSimulator(asset);

    els.qrTagStatus.className = `status-badge ${statusClass(asset.status)}`;
    els.qrTagStatus.textContent = asset.status;
    els.qrTagId.textContent = asset.id;
    els.qrTagRev.textContent = `REV ${asset.revision}`;
    const nextQrSrc = `/api/qr?id=${encodeURIComponent(asset.id)}`;
    if (els.qrImg.getAttribute("src") !== nextQrSrc) {
      els.qrImg.src = nextQrSrc;
    }
    els.qrImg.alt = `QR code for ${asset.id} on Gno.land`;

    clearEl(els.historyBody);
    const history = Array.isArray(asset.history) ? asset.history : [];
    els.historyCount.textContent = `${history.length} events`;

    for (const row of history) {
      const tr = document.createElement("tr");

      // Rev pill
      const tdRev = document.createElement("td");
      const revPill = document.createElement("span");
      revPill.className = "rev-pill";
      revPill.textContent = `r${row.revision}`;
      tdRev.appendChild(revPill);
      tr.appendChild(tdRev);

      // Transition badge
      const tdTx = document.createElement("td");
      const txSpan = document.createElement("span");
      txSpan.className = txBadgeClass(row.transition);
      txSpan.textContent = row.transition;
      tdTx.appendChild(txSpan);
      tr.appendChild(tdTx);

      // Actor + role tag
      const tdActor = document.createElement("td");
      tdActor.title = row.actor || "";
      const actorWrap = document.createElement("span");
      actorWrap.className = "actor-cell";
      const actorAddr = document.createElement("span");
      actorAddr.textContent = shortAddr(row.actor);
      actorWrap.appendChild(actorAddr);
      const roleTag = inferRoleTag(row.actor, row.transition, roles);
      if (roleTag) {
        const tag = document.createElement("span");
        tag.className = "role-tag";
        tag.textContent = roleTag;
        actorWrap.appendChild(tag);
      }
      tdActor.appendChild(actorWrap);
      tr.appendChild(tdActor);

      // Height
      const tdHeight = document.createElement("td");
      tdHeight.textContent = `#${row.height}`;
      tr.appendChild(tdHeight);

      // Timestamp
      const tdTs = document.createElement("td");
      tdTs.textContent = formatTs(row.timestamp);
      tr.appendChild(tdTs);

      // Fault code
      const tdFault = document.createElement("td");
      const faultNum = Number(row.fault_code ?? 0);
      if (faultNum > 0) {
        tdFault.className = "code-pill-fault";
        tdFault.textContent = `#${faultNum}`;
      } else {
        tdFault.textContent = "—";
      }
      tr.appendChild(tdFault);

      // Repair code
      const tdRepair = document.createElement("td");
      const repairNum = Number(row.repair_code ?? 0);
      if (repairNum > 0) {
        tdRepair.className = "code-pill-repair";
        tdRepair.textContent = `#${repairNum}`;
      } else {
        tdRepair.textContent = "—";
      }
      tr.appendChild(tdRepair);

      els.historyBody.appendChild(tr);
    }
  }

  function renderRoles(desk) {
    const rolesKey = JSON.stringify(desk.roles || {});
    if (els.roleGrid.dataset.rolesKey === rolesKey) {
      return;
    }
    els.roleGrid.dataset.rolesKey = rolesKey;
    clearEl(els.roleGrid);
    const roles = desk.roles || {};
    const ordered = [
      ["Admin", roles.admin],
      ["Desk", roles.desk],
      ["Maintainer", roles.maintainer],
      ["Inspector", roles.inspector],
    ];
    for (const [label, addr] of ordered) {
      const card = document.createElement("div");
      card.className = "role-card";

      const meta = document.createElement("div");
      meta.className = "role-meta";
      const name = document.createElement("div");
      name.className = "role-name";
      name.textContent = label;
      const addrEl = document.createElement("div");
      addrEl.className = "role-addr";
      addrEl.textContent = addr || "--";
      addrEl.title = addr || "";
      meta.appendChild(name);
      meta.appendChild(addrEl);

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "copy-btn";
      btn.textContent = "Copy";
      btn.addEventListener("click", () => copyWithFeedback(addr || "", btn, "Copy"));

      card.appendChild(meta);
      card.appendChild(btn);
      els.roleGrid.appendChild(card);
    }
  }

  function applyDeskData(desk) {
    state.desk = desk;
    const assets = Array.isArray(desk.assets) ? desk.assets : [];

    if (state.pendingUrlSelection && assets.some((a) => a.id === state.pendingUrlSelection)) {
      state.selectedId = state.pendingUrlSelection;
      state.pendingUrlSelection = null;
    } else if (!state.selectedId && assets.length > 0) {
      const priority =
        assets.find((a) => a.status === "HELD") ||
        assets.find((a) => a.status === "REPAIR_RECORDED") ||
        assets[0];
      state.selectedId = priority.id;
    } else if (assets.length > 0 && !assets.some((a) => a.id === state.selectedId)) {
      state.selectedId = assets[0].id;
    }

    renderTopAndSummary(desk);
    renderBoard();
    renderRoles(desk);
    const selectedAsset = assets.find((a) => a.id === state.selectedId) || null;
    renderInspector(selectedAsset);
  }

  function readBootstrap() {
    const el = document.getElementById("stoptag-bootstrap");
    if (!el || !el.textContent) return null;
    try {
      const parsed = JSON.parse(el.textContent);
      return parsed && typeof parsed === "object" ? parsed : null;
    } catch (_err) {
      return null;
    }
  }

  async function loadDesk(options = {}) {
    const silent = Boolean(options.silent);
    if (state.loading) return;
    state.loading = true;
    if (!silent) {
      els.refreshBtn.textContent = "Syncing...";
    }
    try {
      const controller = new AbortController();
      const timerId = window.setTimeout(() => controller.abort(), 10000);
      let desk;
      try {
        const resp = await fetch("/api/desk", { cache: "no-store", signal: controller.signal });
        if (!resp.ok) {
          throw new Error(`HTTP ${resp.status}`);
        }
        desk = await resp.json();
      } finally {
        window.clearTimeout(timerId);
      }
      applyDeskData(desk);
    } catch (err) {
      els.chainDot.className = "pulse-dot error";
      els.chainText.textContent = "onyx-1 unreachable";
      els.rpcBanner.textContent = `Unable to query live Onyx RPC (${err.message}). Retrying automatically.`;
      els.rpcBanner.classList.remove("hidden");
    } finally {
      state.loading = false;
      if (!silent) {
        els.refreshBtn.textContent = "Refresh";
      }
    }
  }

  els.assetList.addEventListener("keydown", (event) => {
    const items = Array.from(els.assetList.querySelectorAll(".asset-item"));
    if (items.length === 0) return;
    const current = event.target.closest(".asset-item");
    const idx = current ? items.indexOf(current) : -1;
    let nextIdx = -1;
    if (event.key === "ArrowDown") {
      nextIdx = idx < items.length - 1 ? idx + 1 : 0;
    } else if (event.key === "ArrowUp") {
      nextIdx = idx > 0 ? idx - 1 : items.length - 1;
    } else if (event.key === "Home") {
      nextIdx = 0;
    } else if (event.key === "End") {
      nextIdx = items.length - 1;
    } else {
      return;
    }
    event.preventDefault();
    const targetBtn = items[nextIdx];
    if (targetBtn) {
      targetBtn.focus({ preventScroll: true });
      targetBtn.click();
    }
  });

  els.filterBar.addEventListener("click", (event) => {
    const btn = event.target.closest(".filter-chip");
    if (!btn) return;
    state.filter = btn.dataset.filter || "ALL";
    for (const chip of els.filterBar.querySelectorAll(".filter-chip")) {
      const active = chip === btn;
      chip.classList.toggle("active", active);
      chip.setAttribute("aria-pressed", active ? "true" : "false");
    }
    renderBoard();
  });

  els.simModeBar.addEventListener("click", (event) => {
    const btn = event.target.closest(".sim-btn");
    if (!btn) return;
    state.simMode = btn.dataset.sim || "issue";
    for (const item of els.simModeBar.querySelectorAll(".sim-btn")) {
      const active = item === btn;
      item.classList.toggle("active", active);
      item.setAttribute("aria-pressed", active ? "true" : "false");
    }
    const assets = (state.desk && state.desk.assets) || [];
    const selectedAsset = assets.find((a) => a.id === state.selectedId) || null;
    renderSimulator(selectedAsset);
  });

  els.searchInput.addEventListener("input", () => {
    state.search = els.searchInput.value;
    renderBoard();
  });

  els.searchInput.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      if (els.searchInput.value) {
        els.searchInput.value = "";
        state.search = "";
        renderBoard();
      } else {
        els.searchInput.blur();
      }
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey) {
      return;
    }
    const tag = (event.target && event.target.tagName) || "";
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (event.target && event.target.isContentEditable)) {
      return;
    }
    event.preventDefault();
    els.searchInput.focus();
    els.searchInput.select();
  });

  els.refreshBtn.addEventListener("click", () => {
    loadDesk({ silent: false });
  });

  els.copyPkgBtn.addEventListener("click", () => {
    copyWithFeedback(els.pkgPathInline.textContent, els.copyPkgBtn, "Copy");
  });

  els.copyMaintBtn.addEventListener("click", () => {
    copyWithFeedback(state.maintAddrFull, els.copyMaintBtn, "Copy");
  });

  els.copyInspBtn.addEventListener("click", () => {
    copyWithFeedback(state.inspAddrFull, els.copyInspBtn, "Copy");
  });

  els.copyCliBtn.addEventListener("click", () => {
    copyWithFeedback(els.cliCode.textContent, els.copyCliBtn, "Copy CLI");
  });

  els.printTagBtn.addEventListener("click", () => {
    window.print();
  });

  els.inspPrintBtn.addEventListener("click", () => {
    window.print();
  });

  state.pendingUrlSelection = getInitialAssetParam();
  const bootstrap = readBootstrap();
  if (bootstrap) {
    applyDeskData(bootstrap);
    if (bootstrap.stale) {
      loadDesk({ silent: true });
    }
  } else {
    loadDesk({ silent: false });
  }
  window.setInterval(() => loadDesk({ silent: true }), 30000);
})();
