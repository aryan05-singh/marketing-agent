# marketing-agent

*by Aryan Singh*

An AI content-generation-to-posting-to-learning loop for Twitter/X. Not a one-shot "post this tweet" script — a small closed-loop system: generate content grounded in your business and what's worked before, post it (only with explicit approval by default), measure how it actually performed, and feed that back into the next generation call.

## Why

Most "AI social media" tools generate content in a vacuum — the same generic prompt produces the same generic output every time, with no memory of what actually landed with your audience. This project treats content generation as a loop with a feedback signal, not a one-off API call:

```
generate (grounded in past performance) → post → collect metrics → feedback → generate (better)
```

## Design principles

- **Official API, not scraping.** Posting goes through Twitter/X API v2 via Tweepy (OAuth 1.0a User Context) — not session-cookie automation. This keeps it within Twitter's terms of service and safe to hand to anyone.
- **Approval by default.** `--generate` alone is a dry run. Posting requires the explicit `--post` flag. An AI agent posting to a real, public account without a human in the loop is a design decision that deserves to be deliberate, not a default.
- **The loop learns.** Every post's engagement (likes, retweets, replies, impressions) is tracked in SQLite. The next content-generation call is grounded in what's actually worked, not just the business description — a `feedback.py` module turns top-performing past posts into notes fed back into the prompt.

## Quick start

```bash
git clone https://github.com/aryan05-singh/marketing-agent.git && cd marketing-agent
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

cp config.example.yaml config.yaml
# edit config.yaml: your business description, audience, tone, and Twitter API keys

export ANTHROPIC_API_KEY="sk-ant-..."
.venv/bin/python agent.py --config config.yaml --generate            # dry run — see drafts, post nothing
.venv/bin/python agent.py --config config.yaml --generate --post     # actually publish
```

## Commands

```bash
python agent.py --generate                 # dry run: generate + print, nothing posted
python agent.py --generate --post           # generate and publish
python agent.py --collect-metrics           # fetch engagement for posts old enough to have some
python agent.py --collect-metrics --metrics-source syndication  # ...without API credentials (see below)
python agent.py --top-posts                 # show best-performing posts so far
```

## Getting Twitter/X API credentials

You need a [Twitter Developer](https://developer.twitter.com) app with OAuth 1.0a **User Context** access (read + write). Put the four keys in `config.yaml` (supports `${ENV_VAR}` interpolation, same as [linux-guardian](https://github.com/aryan05-singh/linux-guardian) — don't put raw secrets directly in the file).

**Note on the free tier:** X has tightened what the free API tier can actually do — some accounts get `402 Payment Required` on posting or `401 Unauthorized` reading their own tweet's metrics, even on a correctly configured app. Posting still needs the official API (there's no credential-free way to publish). But if metrics reads are blocked for your account, pass `--metrics-source syndication` — it pulls likes/replies from Twitter's public syndication CDN (the same endpoint embed widgets use), no credentials required. Trade-off: retweet count and impression count aren't exposed by that endpoint (reported as 0), only likes and replies — still enough to drive the feedback loop.

## Architecture

| File | Role |
|---|---|
| `content_generator.py` | One Claude call per batch — generates distinct tweet drafts grounded in business context + past performance notes |
| `twitter_client.py` | Thin Tweepy wrapper: post a tweet, fetch its public metrics via the official API |
| `syndication_metrics.py` | Credential-free fallback for metrics reads, via Twitter's public syndication CDN — likes/replies only |
| `history.py` | SQLite: every post + its engagement metrics over time |
| `feedback.py` | Turns top-performing posts into a plain-text summary fed into the next generation call |
| `agent.py` | CLI orchestrator tying the above together |

## Tests

```bash
.venv/bin/pip install pytest
.venv/bin/python -m pytest -q
```

16 tests, all using fake Anthropic/Tweepy/requests clients (dependency injection via `sys.modules` and simple stub objects) — no real API key or network call needed to run the suite.

## License

MIT — see [LICENSE](LICENSE).

## Author

Built by **Aryan Singh** — [GitHub](https://github.com/aryan05-singh)
