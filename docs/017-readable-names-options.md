# 017 - Readable names beyond petnames: options discussed (2026-11-07/08, undecided)

Follows docs/012. The question: how can people use `dia`, `thereisnottime` or `example.com` instead of a
32-hex site id, for sites and for apps?

## Built already
- Petnames (local), names from followed directories with first-use pinning (012).
- Gateway and terminal: `y-0-x.com/s/NAME`, launcher names (`room`, `mc`, ...) in the terminal address line.
- Word aliases: 4 pronounceable words = first 44 bits of the site id (`alternet/words.py`). Display and
  convenience only; they select among sites the node already stores, a collision is refused, never guessed.
  They cannot recover an unknown id (128 bits would need 12 words).

## Ideas considered
1. **Name-based UUIDs (v3/v5).** A hash of namespace+name. Deterministic, but still unreadable hex, and
   anyone can compute the same id for any name, so it gives no ownership. Rejected. (Generator websites are
   calculators only: no registry, no lookup.)
2. **DNS-verified names (`example.com`).** Owner publishes `https://DOMAIN/.well-known/alternet.json` naming
   the site/apps and the owner key; client checks the key matches. Reuses DNS uniqueness. Cost: depends on
   DNS and the domain owner; needs one HTTPS request (does not resolve offline unless cached). Not built.
3. **Flat names (`dia`) via a default directory, first-come claims.** Owner signs a claim; the directory
   accepts the first valid claim per name, owner may update with the same key. 3-32 chars [a-z0-9-], per-key
   quota, reserved list. Rivals allowed; clients pin on first use and show both owners if directories
   disagree. Soft authority = whoever runs the default directory (y-0-x.com). Works offline from cache.
   Not built.
4. **Blockchain registry.** (a) Existing chain (ENS/Namecoin/Handshake style): global agreement without an
   operator, but fees per name, squatting market, chain dependency, needs chain data (poor offline).
   (b) Own chain: heavy to run and defend. (c) Anchor a directory's hash on a chain: makes a dishonest
   operator detectable, does not decide ownership. A claim is already a signed record, so a directory
   could later read from, or anchor to, a chain without changing clients.

## Constraint (Zooko's triangle)
A name cannot be readable, globally unique and controlled by no central party at once. Every option picks.

## Recommendation (not yet agreed)
Start with 3 (first-come directory on y-0-x.com), keep 2 as an optional add-on for people who own a domain,
and revisit 4 only if squatting or trust in the default directory becomes a real problem.

## Open
- Is y-0-x.com acceptable as the first naming authority?
- Claim fee or rate limit against squatting; reserved-name list contents.
- How `name/app` resolves (name -> host address -> `/app`).
