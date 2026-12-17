(() => {
  "use strict";

  const state = {
    desk: null,
    filter: "ALL",
    search: "",
    selectedId: null,
    loading: false,
  };

  const els = {
    chainDot: document.getElementById("chainDot"),
    chainText: document.getElementById("chainText"),
    gnowebRealmLink: document.getElementById("gnowebRealmLink"),
    pkgPathInline: document.getElementById("pkgPathInline"),
    heroBlockTime: document.getElementById("heroBlockTime"),
    heroCachedAt: document.getElementById("heroCachedAt"),
    refreshBtn: document.getElementById("refreshBtn"),
    rpcBanner: document.getElementById("rpcBanner"),
    statTotal: document.getElementById("statTotal"),
    statCheckedOutNote: document.getElementById("statCheckedOutNote"),
    statAvailable: document.getElementById("statAvailable"),
    statHeld: document.getElementById("statHeld"),
    statRepair: document.getElementById("statRepair"),
    searchInput: document.getElementById("searchInput"),
    filterBar: document.getElementById("filterBar"),
    assetList: document.getElementById("assetList"),
    inspectorEmpty: document.getElementById("inspectorEmpty"),
    inspectorBody: document.getElementById("inspectorBody"),
    inspId: document.getElementById("inspId"),
    inspStatus: document.getElementById("inspStatus"),
    inspMeta: document.getElementById("inspMeta"),
    inspGnowebLink: document.getElementById("inspGnowebLink"),
    blockedBanner: document.getElementById("blockedBanner"),
    blockedTitle: document.getElementById("blockedTitle"),
    blockedDesc: document.getElementById("blockedDesc"),
    detailKvGrid: document.getElementById("detailKvGrid"),
    signerCard: document.getElementById("signerCard"),
    sepBadge: document.getElementById("sepBadge"),
    signerMaintainer: document.getElementById("signerMaintainer"),
    signerMaintainerNote: document.getElementById("signerMaintainerNote"),
    signerInspector: document.getElementById("signerInspector"),
    signerInspectorNote: document.getElementById("signerInspectorNote"),
    qrTagStatus: document.getElementById("qrTagStatus"),
    qrImg: document.getElementById("qrImg"),
    qrTagId: document.getElementById("qrTagId"),
    qrTagRev: document.getElementById("qrTagRev"),
    printTagBtn: document.getElementById("printTagBtn"),
    qrDirectLink: document.getElementById("qrDirectLink"),
    cliDesc: document.getElementById("cliDesc"),
    cliCode: document.getElementById("cliCode"),
    copyCliBtn: document.getElementById("copyCliBtn"),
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

  function statusClass(status) {
    const allowed = new Set(["AVAILABLE", "CHECKED_OUT", "HELD", "REPAIR_RECORDED"]);
    return allowed.has(status) ? `status-${status}` : "status-UNKNOWN";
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
    els.chainDot.className = desk.stale ? "pulse-dot stale" : "pulse-dot";

    els.pkgPathInline.textContent = desk.pkg_path || "";
    els.gnowebRealmLink.href = safeExternalUrl(desk.gnoweb_url);
    els.heroBlockTime.textContent = formatTs(desk.block_time);
    els.heroCachedAt.textContent = formatTs(desk.cached_at);

    if (desk.stale) {
      els.rpcBanner.textContent = `RPC hiccup (${desk.rpc_error || "retrying"}) — showing last verified on-chain snapshot.`;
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
    if (items.length === 0) {
      const empty = document.createElement("div");
      empty.className = "empty-state";
      empty.textContent = "No equipment matches the current filter.";
      els.assetList.appendChild(empty);
      return;
    }

    for (const asset of items) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.dataset.assetId = asset.id;
      btn.className = `asset-item${asset.id === state.selectedId ? " selected" : ""}`;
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
      revEl.textContent = `Rev ${asset.revision}`;

      const noteEl = document.createElement("span");
      if (asset.status === "HELD" && asset.fault_code) {
        noteEl.textContent = `Fault #${asset.fault_code} · Reissue blocked`;
      } else if (asset.status === "REPAIR_RECORDED") {
        noteEl.textContent = `Repair #${asset.repair_code || "-"} @ rev ${asset.repair_revision || "-"}`;
      } else if (asset.status === "CHECKED_OUT" && asset.borrower) {
        noteEl.textContent = `Borrower ${shortAddr(asset.borrower)}`;
      } else {
        noteEl.textContent = `Height ${asset.updated_height ?? "--"}`;
      }

      meta.appendChild(revEl);
      meta.appendChild(noteEl);

      btn.appendChild(top);
      btn.appendChild(meta);
      btn.addEventListener("click", () => {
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
  }

  function addKv(label, value) {
    const box = document.createElement("div");
    box.className = "kv-box";
    const k = document.createElement("div");
    k.className = "kv-label";
    k.textContent = label;
    const v = document.createElement("div");
    v.className = "kv-val";
    v.textContent = value;
    box.appendChild(k);
    box.appendChild(v);
    els.detailKvGrid.appendChild(box);
  }

  function buildSimulateCli(asset, desk) {
    const pkgPath = shellQuote(desk.pkg_path || "");
    const chainId = shellQuote(desk.network || "onyx-1");
    const remote = shellQuote("https://rpc.onyx.testnets.gno.land:443");
    const assetArg = shellQuote(asset.id);
    const revArg = Number.isInteger(asset.revision) ? String(asset.revision) : shellQuote(asset.revision);
    const rawMaintainer = desk.roles && desk.roles.maintainer;
    const borrowerArg = shellQuote(rawMaintainer || "<borrower-address>");
    return [
      `gnokey maketx call -pkgpath ${pkgPath} \\`,
      `  -func IssueAsset -args ${assetArg} -args ${borrowerArg} -args ${revArg} \\`,
      `  -gas-fee 35000ugnot -gas-wanted 35000000 -max-deposit 1500000ugnot \\`,
      `  -chainid ${chainId} -remote ${remote} -simulate only <desk-key>`,
    ].join("\n");
  }

  function renderInspector(asset) {
    if (!asset || !state.desk) {
      els.inspectorEmpty.classList.remove("hidden");
      els.inspectorBody.classList.add("hidden");
      return;
    }

    els.inspectorEmpty.classList.add("hidden");
    els.inspectorBody.classList.remove("hidden");

    els.inspId.textContent = asset.id;
    els.inspStatus.className = `status-badge ${statusClass(asset.status)}`;
    els.inspStatus.textContent = asset.status;
    els.inspMeta.textContent = `Revision ${asset.revision} · Height ${asset.updated_height ?? "--"} · ${formatTs(asset.updated_at)}`;

    const safeGnoweb = safeExternalUrl(asset.gnoweb_url);
    els.inspGnowebLink.href = safeGnoweb;
    els.qrDirectLink.href = safeGnoweb;

    if (asset.status === "HELD") {
      els.blockedBanner.className = "alert-banner";
      els.blockedTitle.textContent = `REISSUE BLOCKED ON-CHAIN (HELD · FAULT CODE ${asset.fault_code ?? "--"})`;
      els.blockedDesc.textContent =
        "IssueAsset panics with 'asset is not available'. Maintainer must call RecordRepair, then a distinct Inspector must call ClearRepair on that exact repair revision.";
    } else if (asset.status === "REPAIR_RECORDED") {
      els.blockedBanner.className = "alert-banner repair";
      els.blockedTitle.textContent = `REISSUE BLOCKED ON-CHAIN (PENDING CLEARANCE @ REV ${asset.repair_revision ?? asset.revision})`;
      els.blockedDesc.textContent =
        "Repair is recorded, but IssueAsset remains blocked until the Inspector (distinct from the Maintainer who attested the repair) calls ClearRepair.";
    } else {
      els.blockedBanner.className = "alert-banner hidden";
    }

    clearEl(els.detailKvGrid);
    addKv("Status", asset.status);
    addKv("Current Revision", String(asset.revision));
    addKv("Updated Height", String(asset.updated_height ?? "--"));
    addKv("Borrower", asset.borrower || "None (at desk)");
    if (asset.fault_code !== null && asset.fault_code !== undefined) {
      addKv("Fault Code", String(asset.fault_code));
    }
    if (asset.repair_revision !== null && asset.repair_revision !== undefined) {
      addKv("Repair Revision", String(asset.repair_revision));
      addKv("Repair Code", String(asset.repair_code ?? "--"));
    }
    if (asset.cleared_revision !== null && asset.cleared_revision !== undefined) {
      addKv("Cleared Repair Rev", String(asset.cleared_revision));
    }

    const roles = (state.desk && state.desk.roles) || {};
    const maintAddr = asset.repairer || roles.maintainer || "--";
    const inspAddr = asset.cleared_by || roles.inspector || "--";
    els.signerMaintainer.textContent = maintAddr;
    els.signerInspector.textContent = inspAddr;

    if (asset.distinct_clearance === true) {
      els.sepBadge.className = "sep-badge ok";
      els.sepBadge.textContent = "VERIFIED DISTINCT CLEARANCE";
      els.signerMaintainerNote.textContent = `Attested repair rev ${asset.repair_revision ?? "--"}`;
      els.signerInspectorNote.textContent = `Cleared repair rev ${asset.cleared_revision ?? "--"} (different signer)`;
    } else if (asset.repairer && !asset.cleared_by) {
      els.sepBadge.className = "sep-badge pending";
      els.sepBadge.textContent = "AWAITING INSPECTOR CLEARANCE";
      els.signerMaintainerNote.textContent = `Attested repair rev ${asset.repair_revision ?? "--"}`;
      els.signerInspectorNote.textContent = "Authorized inspector must differ from repairer";
    } else if (asset.distinct_clearance === false) {
      const sameSigner = asset.repairer && asset.cleared_by && asset.repairer === asset.cleared_by;
      els.sepBadge.className = "sep-badge";
      els.sepBadge.textContent = sameSigner ? "SAME-SIGNER WARNING" : "REVISION MISMATCH";
      els.signerMaintainerNote.textContent = sameSigner
        ? "Repairer matches clearer"
        : `Attested repair rev ${asset.repair_revision ?? "--"}`;
      els.signerInspectorNote.textContent = sameSigner
        ? "Clearer matches repairer"
        : `Cleared rev ${asset.cleared_revision ?? "--"} differs`;
    } else {
      els.sepBadge.className = "sep-badge";
      els.sepBadge.textContent = "ROLE SEPARATION ACTIVE";
      els.signerMaintainerNote.textContent = "On-chain Maintainer role (RecordRepair)";
      els.signerInspectorNote.textContent = "On-chain Inspector role (ClearRepair)";
    }

    els.qrTagStatus.className = `status-badge ${statusClass(asset.status)}`;
    els.qrTagStatus.textContent = asset.status;
    els.qrTagId.textContent = asset.id;
    els.qrTagRev.textContent = `REV ${asset.revision}`;
    els.qrImg.src = `/api/qr?id=${encodeURIComponent(asset.id)}`;
    els.qrImg.alt = `QR code for ${asset.id} on Gno.land`;

    if (asset.status === "HELD" || asset.status === "REPAIR_RECORDED") {
      els.cliDesc.textContent = `Simulate IssueAsset at live revision ${asset.revision} to confirm the chain rejects reissue while ${asset.status}.`;
    } else if (asset.status === "CHECKED_OUT") {
      els.cliDesc.textContent = `Simulate IssueAsset at live revision ${asset.revision} to confirm the chain blocks double-issue while CHECKED_OUT.`;
    } else {
      els.cliDesc.textContent = `Simulate IssueAsset at live revision ${asset.revision} against onyx-1 (zero gas spent, read-only).`;
    }
    els.cliCode.textContent = buildSimulateCli(asset, state.desk);

    clearEl(els.historyBody);
    const history = Array.isArray(asset.history) ? asset.history : [];
    for (const row of history) {
      const tr = document.createElement("tr");
      const cells = [
        String(row.revision),
        row.transition,
        shortAddr(row.actor),
        String(row.height),
        formatTs(row.timestamp),
        String(row.fault_code ?? 0),
        String(row.repair_code ?? 0),
      ];
      cells.forEach((val, idx) => {
        const td = document.createElement("td");
        td.textContent = val;
        if (idx === 2 && row.actor) {
          td.title = row.actor;
        }
        tr.appendChild(td);
      });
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

  async function loadDesk() {
    if (state.loading) return;
    state.loading = true;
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
      state.desk = desk;

      const assets = Array.isArray(desk.assets) ? desk.assets : [];
      if (!state.selectedId) {
        const requested = getInitialAssetParam();
        if (requested && assets.some((a) => a.id === requested)) {
          state.selectedId = requested;
        } else if (assets.length > 0) {
          const priority =
            assets.find((a) => a.status === "HELD") ||
            assets.find((a) => a.status === "REPAIR_RECORDED") ||
            assets[0];
          state.selectedId = priority.id;
        }
      } else if (assets.length > 0 && !assets.some((a) => a.id === state.selectedId)) {
        state.selectedId = assets[0].id;
      }

      renderTopAndSummary(desk);
      renderBoard();
      renderRoles(desk);
      const selectedAsset = assets.find((a) => a.id === state.selectedId) || null;
      renderInspector(selectedAsset);
    } catch (err) {
      els.chainDot.className = "pulse-dot error";
      els.chainText.textContent = "onyx-1 unreachable";
      els.rpcBanner.textContent = `Unable to query live Onyx RPC (${err.message}). Retrying automatically.`;
      els.rpcBanner.classList.remove("hidden");
    } finally {
      state.loading = false;
    }
  }

  els.filterBar.addEventListener("click", (event) => {
    const btn = event.target.closest(".filter-chip");
    if (!btn) return;
    const nextFilter = btn.dataset.filter || "ALL";
    state.filter = nextFilter;
    for (const chip of els.filterBar.querySelectorAll(".filter-chip")) {
      const active = chip === btn;
      chip.classList.toggle("active", active);
      chip.setAttribute("aria-pressed", active ? "true" : "false");
    }
    renderBoard();
  });

  els.searchInput.addEventListener("input", () => {
    state.search = els.searchInput.value;
    renderBoard();
  });

  els.refreshBtn.addEventListener("click", () => {
    loadDesk();
  });

  els.copyCliBtn.addEventListener("click", () => {
    copyWithFeedback(els.cliCode.textContent, els.copyCliBtn, "Copy CLI");
  });

  els.printTagBtn.addEventListener("click", () => {
    window.print();
  });

  loadDesk();
  window.setInterval(loadDesk, 15000);
})();
