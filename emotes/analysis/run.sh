#!/usr/bin/env bash
# The whole pipeline. Steps on one line don't depend on each other and run together.
set -e
cd "$(dirname "$0")"
P=${PYTHON:-python}
par() { echo "== $*"; local pids=() p; for s in "$@"; do $P $s & pids+=($!); done; for p in "${pids[@]}"; do wait "$p"; done; }
S=${EMOTE_STATS:-$LOCALAPPDATA/strawwaffle/emote-stats}
mkdir -p "$S/work/emsg" "$S/work/base" "$S/work/out/ew" "$S/work/out/tr" "$S/out_site" "$S/tmp"
$P a3_tokens.py; $P a1_git_names.py; $P a2_gui_names.py; $P a4_names.py
par "b1_extract.py a 201[3-7]-*" "b1_extract.py b 2018-* 2019-* 2020-*" "b1_extract.py c 2021-* 2022-*" "b1_extract.py d 202[3-9]-*"
par c1_counts.py c2_pairs.py c6_nicks.py
par c3_combos.py c5_sample.py c7_users.py
$P c4_words.py -1 0
par "c4_words.py 0 3" "c4_words.py 1 3" "c4_words.py 2 3"
par "c8_streams.py 0 3" "c8_streams.py 1 3" "c8_streams.py 2 3"
par d1_typed.py d3_lag.py
par d2_typed_months.py d4_spoken.py d5_prep_text.py
for m in emb sent emo; do $P d6_models.py $m; done
$P e1_relations.py
par e2_mood.py e3_map.py e4_camps.py e6_eras.py e8_atlas.py
$P e5_guess.py; $P e7_guess_words.py
par "c9_hours.py 0 3" "c9_hours.py 1 3" "c9_hours.py 2 3"; $P c10_regulars.py; $P e9_occasions.py
$P f1_site_data.py; $P f2_check.py
