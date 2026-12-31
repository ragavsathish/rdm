# This repository's harness configuration: everything the shared module files must not
# know by heart.
#
# FORMAT. Every line is KEY=value, one line each, no arrays, no command substitution and
# no reference to another variable. Keep the exact 7-variable configuration surface shared
# across all sibling repositories (verified by harness/modules.sh).

# APP_DIR: where the gate's two entry points (test.sh and start.sh) live, relative to root.
# Read by harness/verify.sh.
APP_DIR=impl

# PORT: the port the gate boots the application on and probes over HTTP.
# Read by harness/verify.sh, and passed to APP_DIR/start.sh as its only argument.
PORT=8905

# PLAN_DIR: where the product spec lives, relative to the repository root.
# Must agree with harness/hjson.clj (docs/plan), which symlinks directly to .pi/spec/*
# so one source of truth serves both RDM and the Löyly harness.
PLAN_DIR=docs/plan

# APP_MARKER: cheap first identity check on the served root response.
# Read by harness/verify.sh; the real domain identity proof is APP_PROBE below.
APP_MARKER=rdm

# APP_PROBE: this repository's real domain-behaviour identity probe.
# Read by harness/verify.sh, which runs it as "APP_PROBE URL" after boot.
APP_PROBE=harness/probe.sh

# FENCED_PATHS: what a clean-room clone must not contain, space separated.
# Read by harness/fence.sh, which deletes each entry from the clone and proves it is
# unreachable in the object graph:
#   impl            the gate adapter / clean-room build directory
#   rdm             the prior Python implementation
#   tests           the prior test suite
#   harness/cycles  all prior cycle scores and checklists
FENCED_PATHS="impl rdm tests harness/cycles"

# SIBLING_REPOS: sibling repositories carrying the same 11 SHARED harness files.
# Read by harness/check.sh.
SIBLING_REPOS="../loyly ../saunavuoro ../kalibra ../chartroom"
