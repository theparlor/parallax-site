# Agent handoff: site-wording-2026-11-23

- Status: complete
- Provider/agent: claude
- Objective: Correct the public page's wording to the measured account, show working names by purpose, and remove dash and arrow glyphs from the page. (The session recorded no objective. Filled on 2026-12-16 from the two land commits, `b069a0e` and `888363d`.)
- Worktree and branch: `../parallax-site-wt-2026-11-23-site-wording-2026-11-23`, `agent/claude/2026-11-23-site-wording-2026-11-23`
- Base and head commits: base `e240671`; head recorded at merge.
- Owned paths: `index.html`
- Changed paths: `index.html` (`b069a0e`: 40 lines replaced, wording and glyphs; `888363d`: one CSS line added so the two diagrams scroll inside their own box at phone width). Filled on 2026-12-16 from `git show --stat`.
- Canonical inputs: none recorded
- Generated outputs: none
- External reads: none recorded
- External writes: none
- Checks and results: none recorded by the session. Checked on 2026-12-16: the committed `index.html` passes the site lint (noindex tag in the head, no banned character written literally or as a character reference).
- Decisions made: Public wording changed, as the diff of `b069a0e` shows. The status line now reads "unlisted: public page, search engines asked to stay away" in place of "not public, not indexed". Em dashes became colons, commas and full stops. The arrow in the cost-shift figure became the word "becomes".
- Unresolved risks or decisions: none recorded
- Signal: none, wording-only correction to the public page; the two commit messages say what changed and no rule or direction changed with it.
- Safest next action: none needed
