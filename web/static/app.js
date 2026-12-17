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
    exporting: false,
    maintAddrFull: "",
    inspAddrFull: "",
    toastTimer: null,
  };

  const els = {
    chainDot: document.getElementById("chainDot"),
    chainText: document.getElementById("chainText"),
    gnowebRealmLink: document.getElementById("gnowebRealmLink"),
    marqueeTrack: document.getElementById("marqueeTrack"),
    pkgPathInline: document.getElementById("pkgPathInline"),
    copyPkgBtn: document.getElementById("copyPkgBtn"),
    heroBlockTime: document.getElementById("heroBlockTime"),
    heroCachedAt: document.getElementById("heroCachedAt"),
    heroAssetChips: document.getElementById("heroAssetChips"),
    heroPrintBtn: document.getElementById("heroPrintBtn"),
    heroPrinterTag: document.getElementById("heroPrinterTag"),
    printerStatus: document.getElementById("printerStatus"),
    printerAssetId: document.getElementById("printerAssetId"),
    printerMeta: document.getElementById("printerMeta"),
    printerCustody: document.getElementById("printerCustody"),
    printerAttest: document.getElementById("printerAttest"),
    printerVerdict: document.getElementById("printerVerdict"),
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
    downloadPngBtn: document.getElementById("downloadPngBtn"),
    printTagBtn: document.getElementById("printTagBtn"),
    copyLinkBtn: document.getElementById("copyLinkBtn"),
    inspGnowebLink: document.getElementById("inspGnowebLink"),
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
    qrTagNo: document.getElementById("qrTagNo"),
    qrTagId: document.getElementById("qrTagId"),
    qrTagMetaLine: document.getElementById("qrTagMetaLine"),
    qrTagStatus: document.getElementById("qrTagStatus"),
    qrTagLedgerRev: document.getElementById("qrTagLedgerRev"),
    qrTagLedgerHeight: document.getElementById("qrTagLedgerHeight"),
    qrTagLedgerFault: document.getElementById("qrTagLedgerFault"),
    qrTagLedgerRepair: document.getElementById("qrTagLedgerRepair"),
    qrTagLedgerMaint: document.getElementById("qrTagLedgerMaint"),
    qrTagLedgerInsp: document.getElementById("qrTagLedgerInsp"),
    qrTagVerdictBar: document.getElementById("qrTagVerdictBar"),
    qrImg: document.getElementById("qrImg"),
    historyAssetLabel: document.getElementById("historyAssetLabel"),
    historyCount: document.getElementById("historyCount"),
    historyBody: document.getElementById("historyBody"),
    roleGrid: document.getElementById("roleGrid"),
    toast: document.getElementById("toast"),
    liveTagSection: document.getElementById("live-tag"),
  };

  function safeExternalUrl(raw) {
    if (typeof raw !== "string") return "";
    try {
      const u = new URL(raw);
      const host = u.hostname.toLowerCase();
      const allowedHost =
        host === "gno.land" ||
        host.endsWith(".gno.land") ||
        host === "sieralabs.com" ||
        host.endsWith(".sieralabs.com") ||
        host === "github.com";
      if (u.protocol === "https:" && allowedHost) {
        return u.toString();
      }
    } catch (_err) {
      return "";
    }
    return "";
  }

  function shellQuote(raw) {
    const str = String(raw ?? "");
    if (/^[a-zA-Z0-9_./:@-]+$/.test(str)) {
      return str;
    }
    return `'${str.replace(/'/g, "'\\''")}'`;
  }

  function shortAddr(addr) {
    if (typeof addr !== "string" || !addr) return "--";
    if (addr.length <= 18) return addr;
    return `${addr.slice(0, 10)}...${addr.slice(-6)}`;
  }

  function tickerAddr(addr) {
    if (typeof addr !== "string" || !addr) return "--";
    if (addr.length <= 10) return addr.toUpperCase();
    return `${addr.slice(0, 4).toUpperCase()}...${addr.slice(-3).toUpperCase()}`;
  }

  function formatTs(ts) {
    if (typeof ts !== "string" || !ts) return "--";
    return ts.replace("T", " ").replace(/\.\d+Z$/, "Z");
  }

  function safeFileSegment(raw) {
    return String(raw || "asset")
      .toLowerCase()
      .replace(/[^a-z0-9_-]+/g, "-")
      .replace(/^-+|-+$/g, "") || "asset";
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

  function showToast(message) {
    if (!els.toast || !message) return;
    els.toast.textContent = message;
    els.toast.classList.add("visible");
    if (state.toastTimer) {
      window.clearTimeout(state.toastTimer);
    }
    state.toastTimer = window.setTimeout(() => {
      els.toast.classList.remove("visible");
      state.toastTimer = null;
    }, 2200);
  }

  function copyWithFeedback(text, btn, defaultLabel, toastMessage) {
    if (!text) return;
    const onCopied = () => {
      if (btn) {
        btn.textContent = "Copied!";
        window.setTimeout(() => {
          btn.textContent = defaultLabel;
        }, 1400);
      }
      if (toastMessage) {
        showToast(toastMessage);
      }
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

  function triggerPrinterFeed() {
    const el = els.heroPrinterTag;
    if (!el) return;
    el.classList.remove("printing");
    void el.offsetWidth;
    el.classList.add("printing");
  }

  function triggerStampSlam() {
    const el = els.simVerdict;
    if (!el) return;
    el.classList.remove("slamming");
    void el.offsetWidth;
    el.classList.add("slamming");
  }

  function buildVerdictText(asset) {
    if (!asset) return "AWAITING SNAPSHOT";
    if (asset.status === "HELD") return "HELD · REISSUE BLOCKED";
    if (asset.status === "REPAIR_RECORDED") return "REPAIR RECORDED · AWAITING INSPECTOR";
    if (asset.status === "CHECKED_OUT") return "CHECKED OUT · IN CUSTODY";
    if (asset.status === "AVAILABLE" && asset.distinct_clearance === true) {
      return "AVAILABLE · CLEARED";
    }
    if (asset.status === "AVAILABLE") return "AVAILABLE · READY FOR ISSUE";
    return String(asset.status || "UNKNOWN");
  }

  function buildTickerText(asset) {
    const id = String(asset.id || "").toUpperCase();
    if (asset.status === "HELD") {
      return `${id} · HELD · FAULT #${asset.fault_code ?? "--"} · REISSUE BLOCKED`;
    }
    if (asset.status === "REPAIR_RECORDED") {
      return `${id} · REPAIR #${asset.repair_code ?? "--"} · AWAITING INSPECTOR`;
    }
    if (asset.status === "CHECKED_OUT") {
      return `${id} · CHECKED OUT · ${tickerAddr(asset.borrower)} · REV ${asset.revision}`;
    }
    if (asset.status === "AVAILABLE") {
      if (asset.distinct_clearance === true && asset.cleared_by) {
        return `${id} · CLEARED BY ${tickerAddr(asset.cleared_by)} · AVAILABLE REV ${asset.revision}`;
      }
      return `${id} · AVAILABLE REV ${asset.revision}`;
    }
    return `${id} · ${asset.status || "UNKNOWN"} REV ${asset.revision}`;
  }

  function renderMarquee(desk) {
    const assets = Array.isArray(desk.assets) ? desk.assets : [];
    const key = assets.map((a) => `${a.id}:${a.status}:${a.revision}:${a.fault_code}:${a.repair_code}:${a.cleared_by}`).join("|");
    if (els.marqueeTrack.dataset.marqueeKey === key) return;
    els.marqueeTrack.dataset.marqueeKey = key;

    clearEl(els.marqueeTrack);
    if (assets.length === 0) return;

    const buildGroup = (hidden) => {
      const group = document.createElement("div");
      group.className = "marquee-group";
      if (hidden) {
        group.setAttribute("aria-hidden", "true");
      }
      for (const asset of assets) {
        const item = document.createElement("span");
        item.className = "marquee-item";

        const dot = document.createElement("span");
        dot.className = `mq-dot ${statusClass(asset.status)}`;

        const text = document.createElement("span");
        text.textContent = buildTickerText(asset);

        item.appendChild(dot);
        item.appendChild(text);
        group.appendChild(item);
      }
      return group;
    };

    els.marqueeTrack.appendChild(buildGroup(false));
    els.marqueeTrack.appendChild(buildGroup(true));
  }

  function renderHeroChips(desk) {
    const assets = Array.isArray(desk.assets) ? desk.assets : [];
    const chipsKey = assets.map((a) => `${a.id}:${a.status}`).join("|");
    if (els.heroAssetChips.dataset.chipsKey === chipsKey) {
      syncHeroChipSelection();
      return;
    }
    const activeEl = document.activeElement;
    const focusedId =
      activeEl && els.heroAssetChips.contains(activeEl) ? activeEl.dataset.assetId : null;
    els.heroAssetChips.dataset.chipsKey = chipsKey;
    clearEl(els.heroAssetChips);

    for (const asset of assets) {
      const btn = document.createElement("button");
      btn.type = "button";
      const isActive = asset.id === state.selectedId;
      btn.className = `hero-chip${isActive ? " active" : ""}`;
      btn.dataset.assetId = asset.id;
      btn.setAttribute("aria-pressed", isActive ? "true" : "false");

      const dot = document.createElement("span");
      dot.className = `chip-dot ${statusClass(asset.status)}`;

      const label = document.createElement("span");
      label.textContent = asset.id;

      btn.appendChild(dot);
      btn.appendChild(label);
      btn.addEventListener("click", () => {
        selectAsset(asset.id, { triggerPrinter: true });
      });
      els.heroAssetChips.appendChild(btn);
      if (focusedId && asset.id === focusedId) {
        btn.focus({ preventScroll: true });
      }
    }
    if (focusedId && !els.heroAssetChips.contains(document.activeElement)) {
      const fallbackChip = els.heroAssetChips.querySelector(".hero-chip");
      if (fallbackChip) {
        fallbackChip.focus({ preventScroll: true });
      }
    }
  }

  function syncHeroChipSelection() {
    for (const chip of els.heroAssetChips.querySelectorAll(".hero-chip")) {
      const active = chip.dataset.assetId === state.selectedId;
      chip.classList.toggle("active", active);
      chip.setAttribute("aria-pressed", active ? "true" : "false");
    }
  }

  function renderPrinterPreview(asset) {
    if (!asset) {
      els.printerStatus.className = "status-badge";
      els.printerStatus.textContent = "--";
      els.printerAssetId.textContent = "--";
      els.printerMeta.textContent = "REV -- · BLOCK #--";
      els.printerCustody.textContent = "--";
      els.printerAttest.textContent = "--";
      els.printerVerdict.textContent = "AWAITING SNAPSHOT";
      return;
    }

    els.printerStatus.className = `status-badge ${statusClass(asset.status)}`;
    els.printerStatus.textContent = asset.status;
    els.printerAssetId.textContent = asset.id;
    els.printerMeta.textContent = `REV ${asset.revision} · BLOCK #${asset.updated_height ?? "--"}`;

    if (asset.status === "HELD") {
      els.printerCustody.textContent = `FAULT #${asset.fault_code ?? "--"}`;
      els.printerAttest.textContent = "REISSUE BLOCKED";
    } else if (asset.status === "REPAIR_RECORDED") {
      els.printerCustody.textContent = `REPAIR #${asset.repair_code ?? "--"} (r${asset.repair_revision ?? "--"})`;
      els.printerAttest.textContent = shortAddr(asset.repairer);
    } else if (asset.status === "CHECKED_OUT") {
      els.printerCustody.textContent = shortAddr(asset.borrower);
      els.printerAttest.textContent = "ISSUED BY DESK";
    } else if (asset.status === "AVAILABLE") {
      if (asset.distinct_clearance === true) {
        els.printerCustody.textContent = `CLEARED r${asset.cleared_revision ?? "--"}`;
        els.printerAttest.textContent = `DISTINCT · ${tickerAddr(asset.cleared_by)}`;
      } else {
        els.printerCustody.textContent = "AT DESK";
        els.printerAttest.textContent = "READY FOR ISSUE";
      }
    } else {
      els.printerCustody.textContent = asset.status || "UNKNOWN";
      els.printerAttest.textContent = `BLOCK #${asset.updated_height ?? "--"}`;
    }

    els.printerVerdict.textContent = buildVerdictText(asset);
  }

  function renderTopAndSummary(desk) {
    const net = desk.network || "gnoland-1";
    const height = typeof desk.height === "number" ? `#${desk.height}` : "--";
    els.chainText.textContent = `${net} · Block ${height}`;
    els.chainDot.className = desk.rpc_error ? "pulse-dot stale" : "pulse-dot";

    const pkgPath = desk.pkg_path || "";
    els.pkgPathInline.textContent = pkgPath;
    els.pkgPathInline.title = pkgPath;
    const safeRealmUrl = safeExternalUrl(desk.gnoweb_url);
    if (safeRealmUrl) {
      els.gnowebRealmLink.href = safeRealmUrl;
      els.gnowebRealmLink.classList.remove("hidden");
    } else {
      els.gnowebRealmLink.removeAttribute("href");
      els.gnowebRealmLink.classList.add("hidden");
    }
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
    for (const btn of els.assetList.querySelectorAll(".fleet-card")) {
      const isSelected = btn.dataset.assetId === state.selectedId;
      btn.classList.toggle("selected", isSelected);
      btn.setAttribute("aria-selected", isSelected ? "true" : "false");
      const footHint = btn.querySelector(".fleet-action-hint");
      if (footHint) {
        footHint.textContent = isSelected ? "ACTIVE TAG" : "INSPECT TAG →";
      }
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
      empty.style.gridColumn = "1 / -1";
      empty.textContent = "No equipment matches the current filter.";
      els.assetList.appendChild(empty);
      if (focusedAssetId) {
        els.searchInput.focus({ preventScroll: true });
      }
      return;
    }

    for (const asset of items) {
      const isSelected = asset.id === state.selectedId;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `fleet-card serrated-paper ${statusClass(asset.status, "accent")}${isSelected ? " selected" : ""}`;
      btn.dataset.assetId = asset.id;
      btn.setAttribute("role", "option");
      btn.setAttribute("aria-selected", isSelected ? "true" : "false");

      const top = document.createElement("span");
      top.className = "fleet-card-top";

      const revEl = document.createElement("span");
      revEl.className = "fleet-rev";
      revEl.textContent = `No. REV-${asset.revision}`;

      const badge = document.createElement("span");
      badge.className = `status-badge ${statusClass(asset.status)}`;
      badge.textContent = asset.status;

      top.appendChild(revEl);
      top.appendChild(badge);

      const idEl = document.createElement("span");
      idEl.className = "fleet-id";
      idEl.textContent = asset.id;

      const noteEl = document.createElement("span");
      noteEl.className = "fleet-note";
      if (asset.status === "HELD") {
        noteEl.textContent =
          asset.fault_code !== null && asset.fault_code !== undefined
            ? `Fault #${asset.fault_code} · Reissue blocked on-chain`
            : "Fault hold · Reissue blocked on-chain";
      } else if (asset.status === "REPAIR_RECORDED") {
        noteEl.textContent = `Repair #${asset.repair_code || "-"} @ r${asset.repair_revision || "-"} · Awaiting inspector`;
      } else if (asset.status === "CHECKED_OUT") {
        noteEl.textContent = asset.borrower
          ? `Borrower ${shortAddr(asset.borrower)}`
          : "Checked out · In custody";
      } else if (asset.status === "AVAILABLE") {
        if (asset.distinct_clearance === true && asset.cleared_revision) {
          noteEl.textContent = `Cleared r${asset.cleared_revision} by ${tickerAddr(asset.cleared_by)}`;
        } else {
          noteEl.textContent = `Block #${asset.updated_height ?? "--"} · Ready at desk`;
        }
      } else {
        noteEl.textContent = `${asset.status || "UNKNOWN"} · Block #${asset.updated_height ?? "--"}`;
      }

      const foot = document.createElement("span");
      foot.className = "fleet-foot";
      const blkSpan = document.createElement("span");
      blkSpan.textContent = `#${asset.updated_height ?? "--"}`;
      const actionSpan = document.createElement("span");
      actionSpan.className = "fleet-action-hint";
      actionSpan.textContent = isSelected ? "ACTIVE TAG" : "INSPECT TAG →";
      foot.appendChild(blkSpan);
      foot.appendChild(actionSpan);

      btn.appendChild(top);
      btn.appendChild(idEl);
      btn.appendChild(noteEl);
      btn.appendChild(foot);

      btn.addEventListener("click", () => {
        selectAsset(asset.id, { triggerPrinter: true });
      });
      els.assetList.appendChild(btn);
      if (focusedAssetId && asset.id === focusedAssetId) {
        btn.focus({ preventScroll: true });
      }
    }
    if (focusedAssetId && !els.assetList.contains(document.activeElement)) {
      const fallbackBtn = els.assetList.querySelector(".fleet-card");
      if (fallbackBtn) {
        fallbackBtn.focus({ preventScroll: true });
      } else {
        els.searchInput.focus({ preventScroll: true });
      }
    }
  }

  function buildGuardSimulation(asset, desk, mode) {
    const pkgPath = shellQuote(desk.pkg_path || "");
    const chainId = shellQuote(desk.network || "gnoland-1");
    const remote = shellQuote("https://rpc.gno.land:443");
    const assetArg = shellQuote(asset.id);
    const roles = desk.roles || {};
    const borrowerArg = shellQuote(roles.inspector || "BORROWER_ADDRESS");
    const rev = Number.isInteger(asset.revision) ? asset.revision : 1;

    if (mode === "clear_same") {
      const rawRepairRev = asset.repair_revision ?? rev;
      const repairRev = Number.isInteger(rawRepairRev) ? String(rawRepairRev) : shellQuote(rawRepairRev);
      const maintAddr = asset.repairer || roles.maintainer || "";
      const inspAddr = roles.inspector || "";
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
      return {
        verdictClass: "rejected",
        verdictText: "REJECTED · VM PANIC",
        detail,
        cli,
      };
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
        verdictText: "REJECTED · VM PANIC",
        detail: `VM panic: stale asset revision (expected ${staleRev} != live ${rev})`,
        cli,
      };
    }

    const allowed = asset.status === "AVAILABLE";
    const cli = [
      `gnokey maketx call -pkgpath ${pkgPath} \\`,
      `  -func IssueAsset -args ${assetArg} -args ${borrowerArg} -args ${rev} \\`,
      `  -gas-fee 35000ugnot -gas-wanted 35000000 -max-deposit 1500000ugnot \\`,
      `  -chainid ${chainId} -remote ${remote} -simulate=only DESK_KEY`,
    ].join("\n");
    return {
      verdictClass: allowed ? "allowed" : "rejected",
      verdictText: allowed ? "ALLOWED · AVAILABLE" : "REJECTED · VM PANIC",
      detail: allowed
        ? `AVAILABLE -> CHECKED_OUT at rev ${rev + 1}`
        : `VM panic: asset is not available (${asset.status})`,
      cli,
    };
  }

  function renderSimulator(asset, animateStamp = false) {
    if (!asset || !state.desk) return;
    const sim = buildGuardSimulation(asset, state.desk, state.simMode);
    els.simVerdict.className = `rubber-stamp ${sim.verdictClass}`;
    els.simVerdict.textContent = sim.verdictText;
    els.simDetail.textContent = sim.detail;
    els.simDetail.title = sim.detail;
    els.cliCode.textContent = sim.cli;
    if (animateStamp) {
      triggerStampSlam();
    }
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

  function renderInspector(asset, options = {}) {
    if (!asset || !state.desk) {
      if (els.inspectorBody.contains(document.activeElement)) {
        const fallback = els.assetList.querySelector(".fleet-card") || els.searchInput;
        if (fallback) {
          fallback.focus({ preventScroll: true });
        }
      }
      els.inspectorEmpty.classList.remove("hidden");
      els.inspectorBody.classList.add("hidden");
      renderPrinterPreview(null);
      return;
    }

    els.inspectorEmpty.classList.add("hidden");
    els.inspectorBody.classList.remove("hidden");

    renderPrinterPreview(asset);

    // Physical Lockout Tag (#printableQrTag)
    els.qrTagNo.textContent = `No. REV-${asset.revision} · stoptag.sieralabs.com`;
    els.qrTagId.textContent = String(asset.id || "--").toUpperCase();
    els.qrTagMetaLine.textContent = `UTC ${formatTs(asset.updated_at)} · Block #${asset.updated_height ?? "--"}`;

    els.qrTagStatus.className = `status-badge ${statusClass(asset.status)}`;
    els.qrTagStatus.textContent = asset.status;
    els.qrTagLedgerRev.textContent = `REV ${asset.revision}`;
    els.qrTagLedgerHeight.textContent = asset.updated_height !== null && asset.updated_height !== undefined ? `#${asset.updated_height}` : "--";
    els.qrTagLedgerFault.textContent = asset.fault_code !== null && asset.fault_code !== undefined ? `#${asset.fault_code}` : "NONE (0)";
    els.qrTagLedgerRepair.textContent =
      asset.repair_code !== null && asset.repair_code !== undefined
        ? `#${asset.repair_code} (r${asset.repair_revision ?? "--"})`
        : "NONE (0)";
    els.qrTagLedgerMaint.textContent = asset.repairer ? shortAddr(asset.repairer) : "--";
    els.qrTagLedgerMaint.title = asset.repairer || "";
    els.qrTagLedgerInsp.textContent = asset.cleared_by
      ? shortAddr(asset.cleared_by)
      : asset.status === "REPAIR_RECORDED"
        ? "AWAITING"
        : "--";
    els.qrTagLedgerInsp.title = asset.cleared_by || "";

    els.qrTagVerdictBar.className = `tag-verdict-bar ${statusClass(asset.status, "verdict")}`;
    els.qrTagVerdictBar.textContent = buildVerdictText(asset);

    const nextQrSrc = `/api/qr?id=${encodeURIComponent(asset.id)}`;
    if (els.qrImg.getAttribute("src") !== nextQrSrc) {
      els.qrImg.src = nextQrSrc;
    }
    els.qrImg.alt = `QR code for ${asset.id} on Gno.land`;

    const safeAssetUrl = safeExternalUrl(asset.gnoweb_url);
    if (safeAssetUrl) {
      els.inspGnowebLink.href = safeAssetUrl;
      els.inspGnowebLink.classList.remove("hidden");
    } else {
      els.inspGnowebLink.removeAttribute("href");
      els.inspGnowebLink.classList.add("hidden");
    }

    // Dual-Signer Attestation Cards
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

    renderSimulator(asset, Boolean(options.animateStamp));

    // Audit Table
    clearEl(els.historyBody);
    const history = Array.isArray(asset.history) ? asset.history : [];
    els.historyAssetLabel.textContent = `ASSET: ${String(asset.id || "--").toUpperCase()}`;
    els.historyCount.textContent = `${history.length} events`;

    for (const row of history) {
      const tr = document.createElement("tr");

      const tdRev = document.createElement("td");
      const revPill = document.createElement("span");
      revPill.className = "rev-pill";
      revPill.textContent = `r${row.revision}`;
      tdRev.appendChild(revPill);
      tr.appendChild(tdRev);

      const tdTx = document.createElement("td");
      const txSpan = document.createElement("span");
      txSpan.className = txBadgeClass(row.transition);
      txSpan.textContent = row.transition;
      tdTx.appendChild(txSpan);
      tr.appendChild(tdTx);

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

      const tdHeight = document.createElement("td");
      tdHeight.textContent = `#${row.height}`;
      tr.appendChild(tdHeight);

      const tdTs = document.createElement("td");
      tdTs.textContent = formatTs(row.timestamp);
      tr.appendChild(tdTs);

      const tdFault = document.createElement("td");
      const faultNum = Number(row.fault_code ?? 0);
      if (faultNum > 0) {
        tdFault.className = "code-pill-fault";
        tdFault.textContent = `#${faultNum}`;
      } else {
        tdFault.textContent = "—";
      }
      tr.appendChild(tdFault);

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
    const activeEl = document.activeElement;
    const focusedCard = activeEl && els.roleGrid.contains(activeEl) ? activeEl.closest(".role-card") : null;
    const focusedRole = focusedCard ? focusedCard.dataset.roleName : null;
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
      card.dataset.roleName = label;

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
      btn.className = "mini-copy-btn";
      btn.textContent = "Copy";
      btn.addEventListener("click", () => copyWithFeedback(addr || "", btn, "Copy", `${label} address copied`));

      card.appendChild(meta);
      card.appendChild(btn);
      els.roleGrid.appendChild(card);
      if (focusedRole && focusedRole === label) {
        btn.focus({ preventScroll: true });
      }
    }
  }

  function selectAsset(assetId, options = {}) {
    const assets = (state.desk && state.desk.assets) || [];
    const target = assets.find((a) => a.id === assetId);
    if (!target) return;
    state.pendingUrlSelection = null;
    state.selectedId = target.id;
    updateUrlSelection(target.id);
    syncHeroChipSelection();
    syncBoardSelection();
    renderInspector(target, { animateStamp: true });
    if (options.triggerPrinter) {
      triggerPrinterFeed();
    }
  }

  function applyDeskData(desk) {
    if (!desk || typeof desk !== "object") return;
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
    renderMarquee(desk);
    renderHeroChips(desk);
    renderBoard();
    renderRoles(desk);
    const selectedAsset = assets.find((a) => a.id === state.selectedId) || null;
    renderInspector(selectedAsset, { animateStamp: false });
  }

  async function downloadTagPng() {
    if (state.exporting || !state.desk || !state.selectedId) return;
    const assets = Array.isArray(state.desk.assets) ? state.desk.assets : [];
    const asset = assets.find((a) => a.id === state.selectedId);
    if (!asset) return;

    state.exporting = true;
    const prevLabel = els.downloadPngBtn.textContent;
    els.downloadPngBtn.textContent = "RENDERING...";
    els.downloadPngBtn.disabled = true;

    let qrUrl = null;
    try {
      const qrController = new AbortController();
      const qrTimerId = window.setTimeout(() => qrController.abort(), 10000);
      let qrResp;
      try {
        qrResp = await fetch(`/api/qr?id=${encodeURIComponent(asset.id)}`, {
          cache: "no-store",
          signal: qrController.signal,
        });
      } finally {
        window.clearTimeout(qrTimerId);
      }
      if (!qrResp.ok) {
        throw new Error(`QR fetch HTTP ${qrResp.status}`);
      }
      const svgText = await qrResp.text();
      const svgBlob = new Blob([svgText], { type: "image/svg+xml;charset=utf-8" });
      qrUrl = URL.createObjectURL(svgBlob);

      const qrImg = await new Promise((resolve, reject) => {
        const img = new Image();
        img.onload = () => resolve(img);
        img.onerror = () => reject(new Error("QR image decode failed"));
        img.src = qrUrl;
      });

      const W = 820;
      const H = 1140;
      const canvas = document.createElement("canvas");
      canvas.width = W;
      canvas.height = H;
      const ctx = canvas.getContext("2d");
      if (!ctx) {
        throw new Error("Canvas 2D unavailable");
      }

      // Background + serrated bottom edge
      ctx.clearRect(0, 0, W, H);
      ctx.fillStyle = "#f4efe4";
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(W, 0);
      ctx.lineTo(W, H - 20);
      const tooth = 28;
      for (let x = W; x > 0; x -= tooth) {
        ctx.lineTo(Math.max(0, x - tooth / 2), H);
        ctx.lineTo(Math.max(0, x - tooth), H - 20);
      }
      ctx.closePath();
      ctx.fill();

      // Top heavy border
      ctx.fillStyle = "#16140f";
      ctx.fillRect(0, 0, W, 14);

      const pad = 48;
      let y = 58;

      ctx.fillStyle = "#16140f";
      ctx.font = "800 26px 'Bricolage Grotesque', system-ui, sans-serif";
      ctx.fillText("EQUIPMENT LOCKOUT TAG", pad, y);

      y += 28;
      ctx.fillStyle = "#524d43";
      ctx.font = "500 18px 'IBM Plex Mono', monospace";
      ctx.fillText(`No. REV-${asset.revision} · stoptag.sieralabs.com`, pad, y);

      y += 18;
      ctx.fillStyle = "#16140f";
      ctx.fillRect(pad, y, W - pad * 2, 3);

      y += 58;
      ctx.font = "900 48px 'Bricolage Grotesque', system-ui, sans-serif";
      ctx.fillText(String(asset.id || "--").toUpperCase(), pad, y);

      y += 30;
      ctx.fillStyle = "#524d43";
      ctx.font = "500 18px 'IBM Plex Mono', monospace";
      ctx.fillText(`UTC ${formatTs(asset.updated_at)} · Block #${asset.updated_height ?? "--"}`, pad, y);

      y += 26;
      const rows = [
        ["STATUS", String(asset.status || "--")],
        ["REVISION", `REV ${asset.revision}`],
        ["BLOCK HEIGHT", asset.updated_height !== null && asset.updated_height !== undefined ? `#${asset.updated_height}` : "--"],
        ["FAULT CODE", asset.fault_code !== null && asset.fault_code !== undefined ? `#${asset.fault_code}` : "NONE (0)"],
        ["REPAIR CODE", asset.repair_code !== null && asset.repair_code !== undefined ? `#${asset.repair_code} (r${asset.repair_revision ?? "--"})` : "NONE (0)"],
        ["MAINTAINER", asset.repairer ? shortAddr(asset.repairer) : "--"],
        ["INSPECTOR", asset.cleared_by ? shortAddr(asset.cleared_by) : (asset.status === "REPAIR_RECORDED" ? "AWAITING" : "--")],
      ];

      ctx.strokeStyle = "rgba(22, 20, 15, 0.25)";
      ctx.setLineDash([6, 5]);
      ctx.lineWidth = 2;

      for (const [label, val] of rows) {
        ctx.beginPath();
        ctx.moveTo(pad, y);
        ctx.lineTo(W - pad, y);
        ctx.stroke();

        y += 32;
        ctx.fillStyle = "#524d43";
        ctx.font = "600 18px 'IBM Plex Mono', monospace";
        ctx.textAlign = "left";
        ctx.fillText(label, pad, y);

        ctx.fillStyle = "#16140f";
        ctx.font = "600 19px 'IBM Plex Mono', monospace";
        ctx.textAlign = "right";
        ctx.fillText(val, W - pad, y);
        y += 14;
      }

      ctx.beginPath();
      ctx.moveTo(pad, y);
      ctx.lineTo(W - pad, y);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.textAlign = "left";

      y += 22;
      let verdictBg = "#16140f";
      if (asset.status === "HELD") verdictBg = "#b91c1c";
      else if (asset.status === "AVAILABLE") verdictBg = "#15803d";
      else if (asset.status === "REPAIR_RECORDED") verdictBg = "#92400e";

      ctx.fillStyle = verdictBg;
      ctx.fillRect(pad, y, W - pad * 2, 48);
      ctx.fillStyle = "#ffffff";
      ctx.font = "600 20px 'IBM Plex Mono', monospace";
      ctx.textAlign = "center";
      ctx.fillText(buildVerdictText(asset), W / 2, y + 31);
      ctx.textAlign = "left";

      y += 74;
      const qrBoxSize = 276;
      const qrX = (W - qrBoxSize) / 2;
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(qrX, y, qrBoxSize, qrBoxSize);
      ctx.strokeStyle = "#16140f";
      ctx.lineWidth = 4;
      ctx.strokeRect(qrX, y, qrBoxSize, qrBoxSize);

      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(qrImg, qrX + 14, y + 14, qrBoxSize - 28, qrBoxSize - 28);

      y += qrBoxSize + 30;
      ctx.fillStyle = "#524d43";
      ctx.font = "600 16px 'IBM Plex Mono', monospace";
      ctx.textAlign = "center";
      ctx.fillText("SCAN TO VERIFY LIVE ON-CHAIN STATE", W / 2, y);

      y += 24;
      const barPattern = [4, 2, 6, 3, 2, 7, 3, 2, 5, 4, 2, 3, 6, 2, 5, 3, 7, 2, 4, 2, 6, 3, 2, 5, 4, 2, 7, 2, 4, 3, 5, 2, 6, 3];
      let bx = (W - 440) / 2;
      ctx.fillStyle = "#16140f";
      for (let i = 0; i < barPattern.length; i++) {
        const bw = barPattern[i] * 2;
        if (i % 2 === 0) {
          ctx.fillRect(bx, y, bw, 36);
        }
        bx += bw + 4;
      }

      y += 60;
      ctx.fillStyle = "#524d43";
      ctx.font = "500 15px 'IBM Plex Mono', monospace";
      ctx.fillText("Data by Gno.land Mainnet RPC · Read-only proof", W / 2, y);

      const fileName = `stoptag-${safeFileSegment(asset.id)}-rev${asset.revision}.png`;
      const pngBlob = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
      const a = document.createElement("a");
      let dlUrl = null;
      if (pngBlob) {
        dlUrl = URL.createObjectURL(pngBlob);
        a.href = dlUrl;
      } else {
        a.href = canvas.toDataURL("image/png");
      }
      a.download = fileName;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      if (dlUrl) {
        window.setTimeout(() => URL.revokeObjectURL(dlUrl), 1500);
      }
      showToast(`Downloaded ${fileName}`);
    } catch (err) {
      showToast(`PNG export failed: ${err && err.message ? err.message : "unknown error"}`);
    } finally {
      if (qrUrl) {
        URL.revokeObjectURL(qrUrl);
      }
      state.exporting = false;
      els.downloadPngBtn.textContent = prevLabel;
      els.downloadPngBtn.disabled = false;
    }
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
      els.chainText.textContent = "gnoland-1 unreachable";
      els.rpcBanner.textContent = `Unable to query live Gno.land RPC (${err.message}). Retrying automatically.`;
      els.rpcBanner.classList.remove("hidden");
    } finally {
      state.loading = false;
      if (!silent) {
        els.refreshBtn.textContent = "Sync";
      }
    }
  }

  els.assetList.addEventListener("keydown", (event) => {
    const items = Array.from(els.assetList.querySelectorAll(".fleet-card"));
    if (items.length === 0) return;
    const current = event.target.closest(".fleet-card");
    const idx = current ? items.indexOf(current) : -1;
    let nextIdx = -1;
    if (event.key === "ArrowDown" || event.key === "ArrowRight") {
      nextIdx = idx < items.length - 1 ? idx + 1 : 0;
    } else if (event.key === "ArrowUp" || event.key === "ArrowLeft") {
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
    renderSimulator(selectedAsset, true);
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

  els.heroPrintBtn.addEventListener("click", () => {
    triggerPrinterFeed();
    if (els.liveTagSection) {
      const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      els.liveTagSection.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
      els.liveTagSection.focus({ preventScroll: true });
    }
  });

  els.copyPkgBtn.addEventListener("click", () => {
    copyWithFeedback(els.pkgPathInline.textContent, els.copyPkgBtn, "Copy", "Realm path copied");
  });

  els.copyMaintBtn.addEventListener("click", () => {
    copyWithFeedback(state.maintAddrFull, els.copyMaintBtn, "Copy", "Maintainer address copied");
  });

  els.copyInspBtn.addEventListener("click", () => {
    copyWithFeedback(state.inspAddrFull, els.copyInspBtn, "Copy", "Inspector address copied");
  });

  els.copyCliBtn.addEventListener("click", () => {
    copyWithFeedback(els.cliCode.textContent, els.copyCliBtn, "Copy CLI", "CLI command copied");
  });

  els.copyLinkBtn.addEventListener("click", () => {
    if (!state.selectedId) return;
    const shareUrl = `https://stoptag.sieralabs.com/?asset=${encodeURIComponent(state.selectedId)}`;
    copyWithFeedback(shareUrl, els.copyLinkBtn, "COPY LINK", `Link copied: ?asset=${state.selectedId}`);
  });

  els.printTagBtn.addEventListener("click", () => {
    window.print();
  });

  els.downloadPngBtn.addEventListener("click", () => {
    downloadTagPng();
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
