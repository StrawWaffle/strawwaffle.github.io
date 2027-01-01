# How the emote stats are made

Makes the numbers for [/emotes/stats/](https://strawwaffle.dev/emotes/stats/). Not deployed. Runs on one PC with an
NVIDIA card (about 3 GB of its memory) and 8 GB of free RAM; nothing goes to a hosted service.

Everything heavy sits outside the repo in `EMOTE_STATS` (default `%LOCALAPPDATA%/strawwaffle/emote-stats`). It holds a copy of
the chat archive with usernames, so never commit or publish anything from it except `out_site/`.

1. Copy the archive's monthly Parquet files to `messages/`.
2. In `dgg-src/`, clone destiny.gg's public repos without their big files: `git clone --filter=blob:limit=80k --no-checkout
   --single-branch https://github.com/destinygg/website web2`, and `chat-gui` as `gui2`. They hold the emote lists up to Oct 2018.
3. Film times: save https://dinkdonk.mov/history/export.csv as `ext/movies.csv`. Stream times come from the `dgg-dvr` repo next to this one.
4. Python 3.12 with torch (CUDA), transformers, duckdb, pyarrow, pandas, scipy, scikit-learn, umap-learn, wordfreq, pillow.
5. `bash run.sh`, 20 to 45 minutes depending on what else the PC is doing. `e3` prints the groups on the map; `f1` names each by one typical emote (`CL`), so check the names still fit. Then `python ../stats/build.py`.

A rerun on the same data gives the same numbers (checked 24 Dec 2026, from an empty folder), except two things. The map is laid out
differently each time, though its groups and everyone's nearest emotes stay the same. The guesser's scores move by a few points.

| Step | What it does |
|---|---|
| `a*` | Which spelling was a live emote when: the site's code to Oct 2018, use in chat for the two years after, the emote history from Oct 2020 |
| `b1` | Pulls out every message with a live emote |
| `c*` | Counts, pairs in one message, combos, words beside emotes, a text sample, and chat lined up with the DGG DVR transcripts |
| `d*` | Words that go with each emote, typed (against the same month) and spoken (against the same stream); sentence embeddings, sentiment, emotions |
| `e*` | The four kinds of closeness, mood, the map, YEE and PEPE, the guessers, words by period, the pictures |
| `c9`, `c10`, `e9` | Emotes by hour, on air and off, at films, in debates and on big days. `E` and the lists under it in `e9` hold the days tried; 1 April and 4 July were tried and left off the page because their one emote each had no explanation, and the Dec 2025 Olympics because it ran past its own comparison days |
| `f1` | Writes `out_site/`. `f2` prints the numbers the page's text quotes; read them against the text after every run |

`words.py` decides which words may be published: no usernames, no slurs, no names of ethnic, religious or similar groups. Read the
word lists again after every run, because new usernames that look like words turn up.

Models: all-mpnet-base-v2 (embeddings), cardiffnlp/twitter-roberta-base-sentiment-latest (mood), SamLowe/roberta-base-go_emotions.
