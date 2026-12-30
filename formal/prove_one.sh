#!/usr/bin/env bash
# Prove formal/authbc_one.spthy (predictions/A6b.md).
#   formal/prove_one.sh            one process per lemma and variant, four at a time
#   formal/prove_one.sh whole      the whole file, once per variant
# Run it under scripts/capped.sh with a 6G cap. Every process keeps its complete output in
# formal/proofs/. The first form writes formal/proofs/authbc_one.csv and exits non-zero if any
# verdict differs from the registered one; a lemma that runs out of heap or time is "not settled".
set -u -o pipefail
export LANG=C.UTF-8
cd "$(dirname "$0")"
model=authbc_one.spthy
mkdir -p proofs/one

if [[ "${1:-}" == whole ]]; then
    bad=0
    for variant in plain TIME; do
        define=(); [[ $variant == TIME ]] && define=(-D=TIME)
        /usr/bin/time -f "wall %e s, peak %M kB, exit %x" tamarin-prover "${define[@]}" \
            --derivcheck-timeout=0 --prove "$model" +RTS -N4 -M4g -s -RTS \
            > "proofs/authbc_one_$variant.out" 2>&1 || bad=1
    done
    exit $bad
fi

version="$(tamarin-prover --version 2>/dev/null | grep -m1 '^Tamarin version' | cut -d' ' -f3)"
maude_version="$(maude --version)"
sha="$(sha256sum "$model" | cut -d' ' -f1)"
export model version maude_version sha

one() {
    variant="$1"; lemma="$2"; define=(); [[ $variant == TIME ]] && define=(-D=TIME)
    out="proofs/one/${variant}_$lemma.out"
    /usr/bin/time -o "$out.time" -f "%e %M" timeout "${TAMARIN_SECONDS:-600}" tamarin-prover \
        "${define[@]}" --derivcheck-timeout=0 --prove="$lemma" "$model" \
        +RTS -N1 -M"${TAMARIN_HEAP:-1g}" -RTS > "$out" 2>&1
    code=$?
    read -r seconds peak < <(tail -1 "$out.time"); rm -f "$out.time"
    line="$(grep -E "^  $lemma \(" "$out" | tail -1)"
    if [[ $code -ne 0 || -z "$line" ]]; then verdict="not settled"; steps=""
    else
        verdict="$(sed -E 's/^[^:]*: (.*) \([0-9]+ steps\)$/\1/' <<< "$line")"
        steps="$(sed -E 's/.*\(([0-9]+) steps\)$/\1/' <<< "$line")"
    fi
    echo "$variant,$lemma,$verdict,$steps,$seconds,$((peak / 1024)),$code,$version,$maude_version,$sha"
}
export -f one

# the lemmas in file order; the last one exists only with TIME
lemmas="$(sed -n 's/^lemma \([A-Za-z0-9_]*\).*/\1/p' "$model")"
only_time="$(sed -n '/^#ifdef TIME/,/^#endif/s/^lemma \([A-Za-z0-9_]*\).*/\1/p' "$model")"
jobs_list() {
    for v in plain TIME; do for l in $lemmas; do
        [[ $v == plain && " $only_time " == *" $l "* ]] || echo "$v $l"
    done; done
}
csv="proofs/authbc_one.csv"
header="variant,lemma,verdict,steps,seconds,peak_mb,exit,tamarin,maude,model_sha256"
rows="$(jobs_list | xargs -P 4 -L 1 bash -c 'one "$0" "$1"')"
{ echo "$header"; jobs_list | while read -r v l; do grep "^$v,$l," <<< "$rows"; done; } > "$csv"

# the registered verdicts: everything verified, but no delayed frame once the window is there
bad=0; n=0
while IFS=, read -r v l verdict _; do
    want=verified; [[ $v == TIME && $l == delayed_frame_accepted ]] && want="falsified - no trace found"
    n=$((n + 1))
    [[ "$verdict" == "$want" ]] || { echo "DIFFERS: $v $l: '$verdict', registered '$want'"; bad=1; }
done < <(tail -n +2 "$csv")
[[ $n -eq 43 ]] || { echo "DIFFERS: $n rows, 43 expected"; bad=1; }
echo "$n lemmas and variants, $([[ $bad -eq 0 ]] && echo 'every verdict as registered' || echo 'NOT as registered')"
exit $bad
