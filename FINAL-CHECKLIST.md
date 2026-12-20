# Final submission checklist — Subnet Pulse

Hackathon: 2026 Bittensor Global Hackathon (HackQuest), Track 2.
Checkpoint #2: SUBMITTED 20 Dec 2026.
**Final deadline: 19 Jan 2027 22:59 WIB** (verified in HackQuest dashboard).
Reward announcement: 23 Jan 2027. Track 2 pool: $3,000 USDC.

## Done (20 Dec 2026 maturation)
- [x] Strict input validation (types/ranges/duplicate UIDs/field paths)
- [x] Analytics: emission/incentive HHI+Gini, validator stake share,
      medians, grade, score-component breakdown, severity alerts
- [x] diff: health/active/validator deltas + alert transitions
- [x] CLI: `--fail-under` (exit 2), `--output`, stdin (`-`), `validate`
- [x] RPC errors wrapped cleanly (RpcError, no tracebacks)
- [x] 43 unit tests, all passing
- [x] Live chain probe verified twice 20 Dec 2026
      (`docs/chain-probe-evidence.md`)
- [x] README: real example output, architecture, Track 2 mapping, pitch/GTM
- [x] Logo (`assets/logo.svg` + `assets/logo.png`)
- [x] Pitch video file + script (`pitch.mp4`, `PITCH-SCRIPT.md`)
- [x] Code pushed to https://github.com/ferly7/subnet-pulse (verified public)

## Still needed before final submit (owner: Ferly)
- [ ] **TAO/Bittensor wallet address (public address only)** — required by
      the final HackQuest form for USDC payout. Never share the seed
      phrase/private key with anyone, including this project.
- [ ] Upload `pitch.mp4` to YouTube (unlisted or public) and paste the
      link into the final form — or reuse checkpoint demo
      https://youtu.be/a49narnKU1Y if preferred.
- [ ] X (Twitter) link for the final form, if the form asks for one.
- [ ] Update the HackQuest project page with the new README highlights,
      logo, and pitch-video link, then submit final before
      19 Jan 2027 22:59 WIB. KYC only if winning/payout (per rules).

## Honest limitations (keep in the submission text)
- Example fixtures are synthetic and labelled; live data so far is the
  chain-health probe, not a full live metagraph snapshot.
- RPC-native snapshot exporter is roadmap; today export uses the
  documented Bittensor SDK snippet (`docs/export-snapshot.md`).
