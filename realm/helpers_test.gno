package stoptag

import (
	"testing"

	"gno.land/p/nt/testutils/v0"
)

// Test helpers.
//
// testing.SetRealm patches the frame that calls it. Call it in the same
// function that makes the cross-call, never through a wrapper helper:
//
//	testing.SetRealm(testing.NewUserRealm(tDesk))
//	Issue(cross(cur), testLabel, 1, tBorrower)

// Synthetic unit-test wallets. The real Onyx role wallets are listed in README.md.
var (
	tAdmin      = adminAddress
	tDesk       = testutils.TestAddress("desk")
	tBorrower   = testutils.TestAddress("borrower")
	tMaintainer = testutils.TestAddress("maintainer")
	tInspector  = testutils.TestAddress("inspector")
	tStranger   = testutils.TestAddress("stranger")
)

// testLabel is the asset most scenarios use.
const testLabel = "AV-TRIPOD-01"

// proxyRealm is a code realm used to check that relayed calls are refused.
const proxyRealm = "gno.land/r/test/proxy"

// resetState clears all realm state, as after a fresh deploy.
func resetState() {
	assets = nil
	staff = nil
}

// grantStandardRoles has the admin grant the demo roles through GrantRole:
// desk to tDesk, maintainer to tMaintainer, inspector to tInspector.
func grantStandardRoles(cur realm) {
	testing.SetRealm(testing.NewUserRealm(tAdmin))
	GrantRole(cross(cur), tDesk, "desk")
	GrantRole(cross(cur), tMaintainer, "maintainer")
	GrantRole(cross(cur), tInspector, "inspector")
}

// setupScenario is the shared starting point of the acceptance scenarios: a
// fresh realm, the standard roles, and testLabel registered at revision 1.
// It needs Register (Day 3); until then the scenarios skip before calling it.
func setupScenario(cur realm) {
	resetState()
	grantStandardRoles(cur)
	testing.SetRealm(testing.NewUserRealm(tAdmin))
	Register(cross(cur), testLabel)
}

// seedAsset stores an asset directly, bypassing Register, so read paths can be
// tested before the lifecycle is implemented.
func seedAsset(a *Asset) {
	assets = append(assets, a)
}
