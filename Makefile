# StopTag: build, test and run commands. Targets use the toolchain that
# scripts/install-gno.sh pins to the release Onyx (onyx-1) runs.

GNO_VERSION ?= v1.8.1-rc.1
GNO_DIR     ?= $(HOME)/.gno
GNOROOT     ?= $(GNO_DIR)/src/gno-$(GNO_VERSION)
PATH        := $(GNO_DIR)/bin:$(PATH)
export GNOROOT PATH

REALM      := ./realm
SUBMISSION := ./realm/stoptag
PKGPATH    := gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp

MAINNET_RPC   := https://rpc.gno.land:443
MAINNET_CHAIN := gnoland-1
ONYX_RPC      := https://rpc.onyx.testnets.gno.land:443
ONYX_CHAIN    := onyx-1
KEY        ?= stoptag-admin

.DEFAULT_GOAL := help
.PHONY: help toolchain toolchain-check fmt fmt-check lint test test-scaffold gas audit check dev mainnet-status mainnet-simulate-deploy onyx-status onyx-simulate-deploy

help: ## List targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-22s %s\n", $$1, $$2}'

toolchain: ## Install gno, gnokey, gnodev, gnoweb and GNOROOT, pinned to GNO_VERSION
	GNO_VERSION="$(GNO_VERSION)" GNO_DIR="$(GNO_DIR)" sh scripts/install-gno.sh

toolchain-check: ## Verify offline that gno and GNOROOT match the pinned release (run by every gno target)
	@GNO_VERSION="$(GNO_VERSION)" GNO_DIR="$(GNO_DIR)" sh scripts/install-gno.sh --check

fmt: toolchain-check ## Format the realm sources in place
	gno fmt -w $(REALM)/...

fmt-check: toolchain-check ## Fail if a realm source is not formatted
	gno fmt -diff $(REALM)/...

lint: toolchain-check ## Type-check and lint the realm (the chain re-checks types when it enables the package)
	gno lint $(REALM)/...

test: toolchain-check ## Run the submission scenario tests
	gno test -v $(SUBMISSION)/...

test-scaffold: toolchain-check ## Run framework & acceptance scaffold tests
	gno test -v $(REALM)

gas: toolchain-check ## Print gas, memory and CPU metrics of the submission tests
	gno test -v -print-runtime-metrics $(SUBMISSION)/...

audit: toolchain-check ## Check production imports and scan the git history for secrets
	sh scripts/audit.sh

check: fmt-check lint test audit ## Run everything CI runs

dev: toolchain-check ## Local chain + gnoweb on http://127.0.0.1:8888 with the realm loaded
	gnodev local $(REALM)

onyx-status: ## Print the onyx-1 chain id, latest height and block time
	status_json="$$(curl -fsS "$(patsubst %:443,%,$(ONYX_RPC))/status")" && printf '%s\n' "$$status_json" | jq -e '.result | select(.node_info != null and .sync_info != null) | {network: .node_info.network, height: .sync_info.latest_block_height, time: .sync_info.latest_block_time, catching_up: .sync_info.catching_up}'

onyx-simulate-deploy: toolchain-check ## Simulate the Onyx deploy with KEY (default stoptag-admin); broadcasts nothing
	gnokey maketx addpkg -pkgpath "$(PKGPATH)" -pkgdir "$(SUBMISSION)" \
		-gas-fee 100000ugnot -gas-wanted 100000000 \
		-chainid "$(ONYX_CHAIN)" -remote "$(ONYX_RPC)" -simulate=only -insecure-password-stdin "$(KEY)"

mainnet-status: ## Print the gnoland-1 mainnet chain id, latest height and block time
	status_json="$$(curl -fsS "$(patsubst %:443,%,$(MAINNET_RPC))/status")" && printf '%s\n' "$$status_json" | jq -e '.result | select(.node_info != null and .sync_info != null) | {network: .node_info.network, height: .sync_info.latest_block_height, time: .sync_info.latest_block_time, catching_up: .sync_info.catching_up}'

mainnet-simulate-deploy: toolchain-check ## Simulate the mainnet deploy with KEY (default stoptag-admin); broadcasts nothing
	gnokey maketx addpkg -pkgpath "$(PKGPATH)" -pkgdir "$(SUBMISSION)" \
		-gas-fee 100000ugnot -gas-wanted 100000000 \
		-chainid "$(MAINNET_CHAIN)" -remote "$(MAINNET_RPC)" -simulate=only -insecure-password-stdin "$(KEY)"
