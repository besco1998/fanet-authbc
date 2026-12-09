#!/bin/bash
# Node 4 with the TP-Link TL-WN722N (RTL8188EUS) hosted on the Raspberry Pi 3 B+ (pi-d) instead of
# BeagleBone Blue 2 (Mohamed, 2026-12-07: the B+'s own radio stays 14-25 dB down at pi-A in every
# layout tried, W1t-W1z). run_window_plan_tplink.sh line for line, except where the host differs:
#   * the B+ leaves and rejoins its LAN as the Pis do (run_window_plan2.sh, revert_adhoc.sh:
#     NetworkManager and wpa_supplicant), not through Blue 2's iwd; its own radio is off the air;
#   * the driver is reloaded just before the join. On Blue 2 a fresh boot gave the empty scan list
#     the join needs; the Pis are not rebooted (F129), and the BSSID check below still guards it;
#   * every window's ctr file also records the B+'s throttle state before and after, since the
#     adapter now draws from the B+'s 5 V;
#   * mid-window, the Pis' signal at the TP-Link (`iw station get`; the driver's rssi % - 100,
#     os_dep/linux/ioctl_cfg80211.c, on Realtek's scale, not Broadcom's) in rssi_node4.jsonl.
# Node 4 is not in the plan's "# nodes:" line (as plan_w1h.txt): the Pis would ping it 12 s after
# their own join and abort, long before this station joins.
#
# J1 (predictions/J1.md, 2026-12-08) adds, and changes nothing the windows did before:
#   * a plan line labelled J is a rejoin slot, its senders 0. At the first J of a run of them the
#     TP-Link is left as the revert leaves it, then joined exactly as at the start (join_cell); at
#     the next J it idles. The question is whether the TP-Link's same-slot state (F148) is drawn at
#     each join, so a rejoin must be the session's join, repeated;
#   * at each join, before any window: the driver's whole state (drv_node4_join<n>.txt) and
#     meta_node4_join<n>.json (the first join keeps meta_node4_join.json, which the reducers read);
#   * in each window, at 6, 13 and 19 s, the registers F148's candidates live in, through the
#     driver's read_reg, and its peer table, one JSON line each (drv_node4.jsonl). Registers:
#     EDCA VO/VI/BE/BK 0x500-0x50C (BE is rewritten every 2 s by Turbo EDCA, hal/hal_dm.c), SIFS
#     0x514, slot 0x51B, response SIFS 0x63C, CCK carrier-sense threshold 0xA0A and gain 0xC50
#     (phydm), CCK false-alarm counts 0xA58/0xA5C (partial: phydm resets them every 2 s);
#   * a window's senders are the plan's fourth column alone (the power column no longer leaks into
#     the ctr record: CI run 47953686094);
#   * DRY=1 prints the schedule and changes nothing; windows must be 25 s (node 4 ignores the
#     plan's seconds column, so a plan that sets another length is refused rather than desynced).
#
# J2 (predictions/J2.md) adds, and changes nothing the windows did before:
#   * a plan line labelled P<v> (v two decimal digits, as J2's P56 and P59) holds the TP-Link's
#     gain 0xC50 at v for that window. One digit is never a gain: W1h's long run labels windows P9
#     (records per frame), and those must not pin (found at W1ab's registration, 2026-12-09). 3 s
#     before it opens, if v differs from the pin held, DIG is paused at v through the driver's
#     phydm console (odm/cmd "pause 0 1 1 <hex>", hal/phydm/phydm.c phydm_pause_func; while paused
#     phydm_dig returns before touching the gain). A held pin is resumed first ("pause 0 3 1"): a
#     pause at a level not above the current one fails. Never resumed without a pin held: a resume
#     writes the stored pre-pin value, which is stale (possibly 0) if nothing was pinned. The next
#     session's driver reload clears any pin, so the revert does not touch it;
#   * the EDCCA thresholds 0xC4C are read with the other registers: phydm_adaptivity sets them from
#     the gain (L2H = 70 - gain in all of J1's joins), so a pin moves them too;
#   * odm/adaptivity in the per-join dump.
#
# Option 2 (docs/revision/2026-12-08_option2_plan.md) adds, and changes nothing the windows did
# before:
#   * a plan header line "# timing <LABEL> slot=0x<hh> be=0x<hhhhhhhh>" gives windows labelled
#     LABEL a MAC timing. 3 s before such a window opens, if that timing is not the one held, Turbo
#     EDCA is stopped (dis_turboedca 1: hal/hal_dm.c returns before it writes or restores 0x508),
#     then the BE parameters 0x508 and the slot 0x51B are written through the driver's write_reg
#     and all three are read back. The order matters: with Turbo EDCA running, 0x508 would be
#     rewritten within 2 s;
#   * a join writes 0x51B and 0x508 itself (core/rtw_wlan_util.c update_capinfo, WMMOnAssocRsp)
#     and the driver reload before it resets dis_turboedca, so the held timing is dropped at every
#     join and re-applied before the next timed window;
#   * a window with no timing after a timed one is refused unless a rejoin (J) lies between: only
#     a reload returns the driver to its defaults. The revert leaves the timing in place; the next
#     session's reload clears it.
#
# W1ac (predictions/W1ac.md) adds, and changes nothing a plan without the header did before:
#   * the live stop. With a plan line "# watch: 4", after each window's record node 4 checks the
#     BSSID that record holds: empty, or the driver's own cell (02:11:87:), means it has left the
#     Pis' cell (W1ab run 1: from window 27 on, never back, the EDCA words rewritten after). It then
#     logs "LIVE STOP after window <tag>", runs no more windows and reverts; the Pis stop when they
#     receive none of its frames (run_window_plan2.sh, chip_check.sh). The rule alone:
#     <this> left-cell <bssid>  -> exit 1 and the reason if out of the cell, else exit 0, silent;
#   * DRY prints "watch <node>" first when the header is set.
#
# Text from Blue 2's runner, kept as it was:
#
# Probe 3's script (results/hw/channel24/probe4c_2026-11-05/node4/blue_probe_iw.sh), whose join,
# windows and revert are kept as they ran there (F125, F126), plus the safeguards W1f registers:
#   * every window's files are synced to the card before the next window, and before the exit
#     (probe 3 lost its last window's files to a reset after its revert, F126);
#   * every window's ctr file records the boot ID before and after, the BSSID and rate_ctl, so a
#     reset, a cell of its own or a rate that is no longer fixed makes that window unusable;
#   * at join: the BSSID (02:11:87:... is the driver's own cell, core/rtw_mlme.c l. 518), rate_ctl
#     and which of the Pis answered, in meta_node4_join.json.
# The driver: aircrack-ng/rtl8188eus af3bf004, adapter named tplink0 (F125). Start Blue 2 from a
# fresh boot so that the driver's scan list is empty and it JOINS the Pis' cell (rtw_do_join,
# core/rtw_ioctl_set.c l. 99-151), and join after the Pis have formed it: 40 s before the first
# window. The Blue's own radio is off the air during the session; a deadman brings it back.
#
# Run as root:  systemd-run --collect --unit=authbc-w1f <this> <start-epoch> <plan-file>
#               <this> revert          (what the deadman calls)
#               DRY=1 <this> <start-epoch> <plan-file>
set -u
O="$(dirname "$(readlink -f "$0")")"
L="$O/session.log"
IW=/usr/sbin/iw
NODE=4
IP="10.0.0.$NODE"
MEASURE=25
SLOT=30
REJOIN=J
READ_REGS="500:4 504:4 508:4 50c:4 514:4 51b:1 63c:4 a0a:1 c50:1 a58:4 a5c:4"
EXTRA_REGS="c4c:4"     # J2: the EDCCA thresholds phydm sets from the gain
DUMPS="ap_info qos_option ht_option mlmext_state dis_turboedca rate_ctl all_sta_info mac_reg_dump bb_reg_dump odm/adaptivity"
TPLINK_MAC=d0:37:45:2b:23:b0
log() { echo "[$(date -Is)] $*" >>"$L"; }
tplink() {   # the TP-Link's interface, found by its hardware address
    for i in /sys/class/net/*; do
        [ "$(cat "$i/address" 2>/dev/null)" = "$TPLINK_MAC" ] && { basename "$i"; return; }
    done
}
boot_id() { cut -c1-8 /proc/sys/kernel/random/boot_id; }
bssid() { $IW dev "$1" link 2>/dev/null | awk '/Joined IBSS/ {print $3; exit}'; }
ratectl() { tr '\n' ' ' <"/proc/net/8188eu/$1/rate_ctl" 2>/dev/null | sed 's/ *$//'; }
thr() { vcgencmd get_throttled 2>/dev/null | cut -d= -f2; }
OWN_CELL=02:11:87:   # the driver's own cell (core/rtw_mlme.c l. 518), as analysis/dsss_w1f.OWN_CELL
left_cell() {   # $1 = node 4's BSSID after a window: exit 1 and the reason if not in the Pis' cell
    local b=${1,,}
    if [ -z "$b" ]; then echo "no BSSID: out of every cell"; return 1; fi
    if [[ "$b" == "$OWN_CELL"* ]]; then echo "BSSID $b: the driver's own cell"; return 1; fi
    return 0
}

tp_leave() {   # the TP-Link as the revert leaves it: auto rate, out of the cell, down, managed
    echo "0xff" >"/proc/net/8188eu/$1/rate_ctl" 2>/dev/null
    $IW dev "$1" ibss leave 2>/dev/null
    ip addr flush dev "$1" 2>/dev/null
    ip link set "$1" down 2>/dev/null
    $IW dev "$1" set type managed 2>/dev/null
}

revert() {
    pkill -f "bcast_(tx|rx).py" 2>/dev/null
    local t; t=$(tplink)
    [ -n "$t" ] && tp_leave "$t"
    ip link set wlan0 up 2>/dev/null
    systemctl start wpa_supplicant                 # as revert_adhoc.sh: before NM can associate
    nmcli dev set wlan0 managed yes >>"$L" 2>&1
    sleep 3
    nmcli con up preconfigured >>"$L" 2>&1 || nmcli dev connect wlan0 >>"$L" 2>&1
    sleep 10
    if ip -4 addr show 2>/dev/null | grep -q '192\.168\.1\.'; then
        systemctl stop authbc-w1f-revert.timer 2>/dev/null
        log "reverted OK: back on the home Wi-Fi, deadman disarmed"
    else
        log "revert: LAN address not back yet, deadman left armed"
    fi
    sync
}
if [ "${1:-}" = revert ]; then revert; exit 0; fi
if [ "${1:-}" = left-cell ]; then left_cell "${2:-}"; exit $?; fi

START="$1"
PLAN="$2"
PIS=$(grep -m1 '^# nodes:' "$PLAN" | cut -d: -f2 | tr -d ' ')
WATCH=$(grep -m1 '^# watch:' "$PLAN" | cut -d: -f2 | tr -d ' ')
mapfile -t WINDOWS < <(grep -vE '^\s*(#|$)' "$PLAN")
declare -A TIMING   # label -> "slot be", from the plan's "# timing" lines
while read -r _ _ _label rest; do
    s=""; b=""
    for kv in $rest; do
        case "$kv" in slot=*) s=${kv#slot=} ;; be=*) b=${kv#be=} ;; esac
    done
    [[ "$s" =~ ^0x[0-9a-f]{2}$ && "$b" =~ ^0x[0-9a-f]{8}$ ]] \
        || { echo "bad timing line: # timing $_label $rest" >&2; exit 2; }
    TIMING[$_label]="$s $b"
done < <(grep -E '^# timing ' "$PLAN")
timed=""
for spec in "${WINDOWS[@]}"; do
    read -r _label _rate _bytes _senders sec _ <<<"$spec"
    [ "${sec:-$MEASURE}" = "$MEASURE" ] || { echo "node 4 runs $MEASURE s windows only: $spec" >&2; exit 2; }
    if [ "$_label" = "$REJOIN" ]; then timed=""
    elif [ -n "${TIMING[$_label]:-}" ]; then timed=1
    elif [ -n "$timed" ]; then
        echo "an untimed window after a timed one needs a rejoin between them: $spec" >&2; exit 2
    fi
done
SESSION_S=$(( ${#WINDOWS[@]} * SLOT + 120 ))

pin_of() {   # $1 label: the gain a P<v> window holds, or nothing
    [[ "$1" =~ ^P([0-9]{2})$ ]] && echo "${BASH_REMATCH[1]}"
}

action() {   # what node 4 does in window $1: rx, rx+tx, rejoin or idle
    local label senders prev=""
    read -r label _ _ senders _ <<<"${WINDOWS[$1]}"
    [ "$1" -gt 0 ] && read -r prev _ <<<"${WINDOWS[$(( $1 - 1 ))]}"
    if [ "$label" = "$REJOIN" ]; then
        if [ "$prev" = "$REJOIN" ]; then echo idle; else echo rejoin; fi
    elif [[ ",$senders," == *",$NODE,"* ]]; then echo rx+tx
    else echo rx; fi
}

if [ "${DRY:-0}" = 1 ]; then
    [ -n "$WATCH" ] && echo "watch $WATCH"
    echo "join 0 at $((START - 40))"
    for k in "${!WINDOWS[@]}"; do
        read -r label rate bytes senders _ <<<"${WINDOWS[$k]}"
        pin=$(pin_of "$label")
        tm=${TIMING[$label]:-}
        echo "window $k $label open $((START + k * SLOT)) seconds $MEASURE rate $rate bytes $bytes" \
             "senders $senders${pin:+ pin $pin}${tm:+ timing ${tm% *}/${tm#* }} action $(action "$k")"
    done
    echo "session_s $SESSION_S"
    exit 0
fi

systemctl stop authbc-w1f-revert.timer 2>/dev/null
systemd-run --on-active=$((SESSION_S + 300)) --unit=authbc-w1f-revert "$0" revert >/dev/null 2>&1
T=$(tplink)
log "deadman armed: revert in $((SESSION_S + 300)) s | start=$START windows=${#WINDOWS[@]} plan sha=$(sha256sum "$PLAN" | cut -c1-12) | tplink=$T driver=$(basename "$(readlink -f "/sys/class/net/$T/device/driver")") boot=$(boot_id) uptime=$(cut -d' ' -f1 /proc/uptime)s"
[ -n "$T" ] || { log "TP-Link not found"; revert; exit 1; }

reached=()
declare -A PEER_MAC
join_cell() {   # $1 = join index: reload the driver, join the Pis' cell, find the peers, record
    local n=$1 k t0 meta
    t0=$(date +%s.%N)
    modprobe -r 8188eu >>"$L" 2>&1; sleep 2; modprobe 8188eu >>"$L" 2>&1; sleep 5
    T=$(tplink)
    TIMING_HELD=""   # the reload reset the driver; the join below rewrites 0x51B and 0x508
    [ -n "$T" ] || { log "TP-Link not found after the driver reload (join $n)"; return 1; }
    log "driver reloaded: tplink=$T srcversion=$(modinfo -F srcversion 8188eu 2>/dev/null) (join $n)"
    for i in /sys/class/net/wlan*; do [ "$(basename "$i")" != "$T" ] && ip link set "$(basename "$i")" down; done
    ip link set "$T" down
    $IW dev "$T" set type ibss >>"$L" 2>&1
    ip link set "$T" up
    sleep 2
    $IW dev "$T" ibss join authbc-mesh 2462 fixed-freq >>"$L" 2>&1
    echo "0x00 0" >"/proc/net/8188eu/$T/rate_ctl" 2>>"$L"
    ip addr add "$IP/24" dev "$T" >>"$L" 2>&1
    sleep 10
    reached=()
    PEER_MAC=()
    for k in ${PIS//,/ }; do
        if ping -c 3 -W 2 "10.0.0.$k" >/dev/null 2>&1; then
            reached+=("$k")
            PEER_MAC[$k]=$(ip neigh show "10.0.0.$k" dev "$T" 2>/dev/null | grep -oE 'lladdr [0-9a-f:]{17}' | cut -d' ' -f2)
            log "peer 10.0.0.$k reachable, mac ${PEER_MAC[$k]:-unknown}"
        else log "peer 10.0.0.$k UNREACHABLE"; fi
    done
    B0=$(boot_id)
    meta="$O/meta_node4_join.json"; [ "$n" -gt 0 ] && meta="$O/meta_node4_join$n.json"
    printf '{"bssid":"%s","rate_ctl":"%s","boot":"%s","peers_reachable":[%s],"join":%d,"t_start":"%s","t_done":"%s"}\n' \
        "$(bssid "$T")" "$(ratectl "$T")" "$B0" "$(IFS=,; echo "${reached[*]}")" "$n" "$t0" "$(date +%s.%N)" >"$meta"
    log "after join: $(cat "$meta")"
    drv_dump "$n"
    sync
}

drv_dump() {   # $1 = join index: the driver's whole state after a join, before any window
    local e
    {
        echo "=== host"
        echo "$(vcgencmd measure_temp) $(vcgencmd measure_clock arm) throttled=$(thr) uptime=$(cut -d' ' -f1 /proc/uptime)"
        for e in $DUMPS; do echo "=== $e"; cat "/proc/net/8188eu/$T/$e" 2>&1; done
    } >"$O/drv_node4_join$1.txt"
    drv_line "join$1" join
}

reg() {   # $1 hex address, $2 bytes: one register through the driver's read_reg
    echo "$1 $2" >"/proc/net/8188eu/$T/read_reg" 2>/dev/null && sed -n 's/.*)=//p' "/proc/net/8188eu/$T/read_reg"
}

drv_line() {   # $1 tag, $2 when: the named registers and the peer table, one JSON line
    local regs="" a v peers
    for a in $READ_REGS $EXTRA_REGS; do
        v=$(reg "${a%%:*}" "${a##*:}")
        regs+="\"0x${a%%:*}\":\"${v:-error}\","
    done
    peers=$(grep -oE "sta's macaddr:[0-9a-f:]{17}" "/proc/net/8188eu/$T/all_sta_info" 2>/dev/null \
        | cut -d: -f2- | grep -v '^ff:ff:ff:ff:ff:ff$' | paste -sd, -)
    echo "{\"tag\":\"$1\",\"when\":\"$2\",\"t\":\"$(date +%s.%N)\",\"node\":$NODE,\"regs\":{${regs%,}},\"peers\":\"$peers\",\"turbo\":\"$(sed 's/.*://' "/proc/net/8188eu/$T/dis_turboedca" 2>/dev/null)\"}" \
        >>"$O/drv_node${NODE}.jsonl"
}

rssi_line() {   # $1 tag: each reached Pi's signal at the TP-Link, one JSON line (as the Pis' rssi_line)
    local peers="" k v
    for k in "${reached[@]}"; do
        v=$([ -n "${PEER_MAC[$k]}" ] && $IW dev "$T" station get "${PEER_MAC[$k]}" 2>/dev/null \
            | awk '/signal:/ {print $2; exit}')
        peers+="\"10.0.0.$k\":{\"mac\":\"${PEER_MAC[$k]}\",\"rssi\":\"${v:-error: no reading}\"},"
    done
    echo "{\"tag\":\"$1\",\"when\":\"mid\",\"t\":\"$(date +%s.%N)\",\"node\":$NODE,\"peers\":{${peers%,}}}" \
        >>"$O/rssi_node${NODE}.jsonl"
}

PIN_HELD=""
pin_gain() {   # $1 = gain (decimal), $2 = tag: hold DIG at it; the result to the log, the reads to jsonl
    local c="/proc/net/8188eu/$T/odm/cmd" out
    if [ -n "$PIN_HELD" ]; then echo "pause 0 3 1" >"$c" 2>>"$L"; log "unpin $PIN_HELD: $(tr '\n' ' ' <"$c")"; fi
    echo "pause 0 1 1 $(printf '%x' "$1")" >"$c" 2>>"$L"
    out=$(tr '\n' ' ' <"$c")
    if [[ "$out" == *"set_result = 1"* ]]; then PIN_HELD=$1; log "pin $1 for $2: $out"
    else PIN_HELD=""; log "PIN FAILED $1 for $2: $out"; fi
    drv_line "$2" pin
}

TIMING_HELD=""
set_timing() {   # $1 = "slot be", $2 = label, $3 = tag: stop Turbo EDCA, write BE and the slot, read back
    local s=${1% *} b=${1#* } d="/proc/net/8188eu/$T" r508 r51b tb
    echo 1 >"$d/dis_turboedca" 2>>"$L"
    echo "508 ${b#0x} 4" >"$d/write_reg" 2>>"$L"
    echo "51b ${s#0x} 1" >"$d/write_reg" 2>>"$L"
    r508=$(reg 508 4); r51b=$(reg 51b 1); tb=$(sed 's/.*://' "$d/dis_turboedca" 2>/dev/null)
    if [[ "$r508" =~ ^0x[0-9a-fA-F]+$ && "$r51b" =~ ^0x[0-9a-fA-F]+$ ]] \
            && (( r508 == b && r51b == s )) && [ "$tb" = Disable ]; then
        TIMING_HELD=$1; log "timing $2 (slot $s be $b) for $3: read 0x508=$r508 0x51b=$r51b turbo=$tb"
    else
        TIMING_HELD=""; log "TIMING FAILED $2 (slot $s be $b) for $3: read 0x508=$r508 0x51b=$r51b turbo=$tb"
    fi
    drv_line "$3" timing
}

live_stop() {   # $1 tag, $2 the BSSID its record holds: return 1, logged, if node 4 left the cell
    [ "$WATCH" = "$NODE" ] || return 0
    local why
    why=$(left_cell "$2") && return 0
    log "LIVE STOP after window $1: $why; node 4 runs no more windows"
    sync
    return 1
}

# Join 40 s before the first window: the Pis' cell exists by then, so this station joins it.
wait_s=$((START - 40 - $(date +%s)))
[ $wait_s -gt 0 ] && sleep $wait_s
nmcli dev set wlan0 managed no >>"$L" 2>&1        # leave the LAN as run_window_plan2.sh does
systemctl stop wpa_supplicant >>"$L" 2>&1
sleep 2
join_cell 0 || { revert; exit 1; }

nj=0
for k in "${!WINDOWS[@]}"; do
    read -r label rate bytes senders _ <<<"${WINDOWS[$k]}"
    open=$((START + k * SLOT))
    tm=${TIMING[$label]:-}
    if [ -n "$tm" ] && [ "$tm" != "$TIMING_HELD" ]; then
        wait_s=$((open - 3 - $(date +%s)))
        [ $wait_s -gt 0 ] && sleep $wait_s
        set_timing "$tm" "$label" "$(printf "%02d_%s_%sfps" "$k" "$label" "$rate")"
    fi
    pin=$(pin_of "$label")
    if [ -n "$pin" ] && [ "$pin" != "$PIN_HELD" ]; then
        wait_s=$((open - 3 - $(date +%s)))
        [ $wait_s -gt 0 ] && sleep $wait_s
        pin_gain "$pin" "$(printf "%02d_%s_%sfps" "$k" "$label" "$rate")"
    fi
    wait_s=$((open - $(date +%s)))
    [ $wait_s -gt 0 ] && sleep $wait_s
    tag=$(printf "%02d_%s_%sfps" "$k" "$label" "$rate")
    act=$(action "$k")
    if [ "$act" = rejoin ] || [ "$act" = idle ]; then
        b0=$(boot_id); th0=$(thr)
        if [ "$act" = rejoin ]; then
            nj=$((nj + 1))
            log "rejoin $nj in window $tag"
            tp_leave "$T"
            join_cell "$nj" || { revert; exit 1; }
            [ "$(date +%s)" -lt $((open + 2 * SLOT)) ] || log "REJOIN $nj OVERRAN: done after the next window's open"
        fi
        bs=$(bssid "$T")
        printf '{"tag":"%s","node":%d,"senders":"%s","bytes":%s,"action":"%s","join":%d,"boot_before":"%s","boot_after":"%s","bssid":"%s","rate_ctl":"%s","throttled_before":"%s","throttled_after":"%s"}\n' \
            "$tag" "$NODE" "$senders" "$bytes" "$act" "$nj" "$b0" "$(boot_id)" \
            "$bs" "$(ratectl "$T")" "$th0" "$(thr)" >"$O/ctr_node${NODE}_$tag.json"
        sync
        log "window $tag done ($act)"
        live_stop "$tag" "$bs" || break
        continue
    fi
    tp0=$(cat "/sys/class/net/$T/statistics/tx_packets"); td0=$(cat "/sys/class/net/$T/statistics/tx_dropped")
    rp0=$(cat "/sys/class/net/$T/statistics/rx_packets"); b0=$(boot_id); th0=$(thr)
    python3 "$O/bcast_rx.py" --seconds "$MEASURE" --self "$IP" --out "$O/rx_node${NODE}_$tag.json" >>"$L" 2>&1 &
    rx_pid=$!
    ( sleep $((MEASURE / 2)); rssi_line "$tag" ) &
    ( sleep 6; drv_line "$tag" 6s; sleep 7; drv_line "$tag" 13s; sleep 6; drv_line "$tag" 19s ) &
    drv_pid=$!
    sleep 1         # every receiver is bound before any sender starts
    if [ "$act" = rx+tx ]; then
        python3 "$O/bcast_tx.py" --rate "$rate" --bytes "$bytes" --redraw --seed "$((NODE * 1000 + k))" \
            --seconds "$((MEASURE - 3))" --out "$O/tx_node${NODE}_$tag.json" >>"$L" 2>&1
    fi
    wait "$rx_pid" "$drv_pid"
    bs=$(bssid "$T")
    printf '{"tag":"%s","node":%d,"senders":"%s","bytes":%s,"tx_packets":%d,"tx_dropped":%d,"rx_packets":%d,"boot_before":"%s","boot_after":"%s","bssid":"%s","rate_ctl":"%s","throttled_before":"%s","throttled_after":"%s"}\n' \
        "$tag" "$NODE" "$senders" "$bytes" \
        $(( $(cat "/sys/class/net/$T/statistics/tx_packets") - tp0 )) \
        $(( $(cat "/sys/class/net/$T/statistics/tx_dropped") - td0 )) \
        $(( $(cat "/sys/class/net/$T/statistics/rx_packets") - rp0 )) \
        "$b0" "$(boot_id)" "$bs" "$(ratectl "$T")" "$th0" "$(thr)" >"$O/ctr_node${NODE}_$tag.json"
    sync
    log "window $tag done (senders $senders)"
    live_stop "$tag" "$bs" || break
done

log "at end: bssid=$(bssid "$T") rate_ctl=$(ratectl "$T") boot=$(boot_id)"
sync
revert
