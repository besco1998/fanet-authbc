#!/bin/bash
# Before each window: is this board's radio still in the cell? Mohamed, 2026-11-23: "if it locks up
# during the session, stop that board's windows and record it" (docs/DECISIONS.md). pi-B's chip
# locked once, in the revert after W1p (2026-11-22); a locked chip sends nothing and may drop out of
# the cell, so a board that ran on would only add windows with no frames of its own.
#
#   chip_check.sh <freq MHz> <frames the interface sent in the previous window, or - if not a sender>
#                 [<node>:<frames this board received from it in the previous window>, or -]
#   -> exit 0, nothing printed: carry on;   exit 1, the reason on stdout: stop this board's windows
#
# W1ac (predictions/W1ac.md) adds the third argument, and changes nothing a two-argument call did:
# the live stop. A plan's "# watch: 4" makes each Pi pass node 4's count when node 4 was a sender;
# none of its frames received means node 4 has left the cell (W1ab run 1, window 27 on), so the
# rest of the run could measure nothing. Over the 18 TP-Link sessions before it, the fewest frames
# a Pi received from node 4 in a window it sent in was 2 382.
#
# IW overrides the iw binary (tests). Reads only; changes nothing on the board.
set -u
FREQ="$1"
SENT="${2:--}"
WATCHED="${3:--}"
IW="${IW:-/usr/sbin/iw}"

info=$("$IW" dev wlan0 info 2>&1)
if ! grep -q "type IBSS" <<<"$info"; then
    echo "not in the ad-hoc cell: $(tr -s ' \t\n' ' ' <<<"$info")"
    exit 1
fi
if ! grep -q "(${FREQ} MHz)" <<<"$info"; then
    echo "not on ${FREQ} MHz: $(tr -s ' \t\n' ' ' <<<"$info")"
    exit 1
fi
if [ "$SENT" != "-" ] && [ "$SENT" -eq 0 ] 2>/dev/null; then
    echo "sent nothing in the previous window, though it was a sender"
    exit 1
fi
if [ "$WATCHED" != "-" ]; then
    # a malformed count must stop, not pass: a silent pass would disable the stop unseen
    if ! [[ "$WATCHED" =~ ^([0-9]+):([0-9]+)$ ]]; then
        echo "bad watch argument '$WATCHED'"
        exit 1
    fi
    if [ "${BASH_REMATCH[2]}" -eq 0 ]; then
        echo "node ${BASH_REMATCH[1]} sent nothing this board received in the previous window, though it was a sender"
        exit 1
    fi
fi
exit 0
