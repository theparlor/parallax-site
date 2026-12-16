# parallax-site

The public page for **Parallax**: the overhead view of a coherence stack.

> **Status: v0, pressure-test. Not a public launch.** This is a marked surface for peer
> pressure-testing ahead of any launch. A `noindex` tag on the page and a `Disallow` rule in
> `robots.txt` keep it out of search. The URL is for sharing with invited peers (for example,
> an architecture review), not for announcement. A full public launch still needs every
> launch-gate condition met and Brien's explicit go-ahead.

## What this is
A single navigable v0 page that states the coherence-stack hypothesis and is built to be
*challenged*. It surfaces the open questions, the three articulation gates, and the honest
"serviceable market of one" framing. The narrative comes from the Parallax product's own
working notes and the stack's unifying narrative.

## How it relates
- **Source and internals:** the Parallax product's own repo (private). Specs, decisions and
  pressure-tests live there.
- **This repo:** the public published HTML only (no internals).
- **Render layer:** the Foundry type system. A future pass re-renders this page through
  Foundry's portfolio identity (Playfair, Spectral). v0 currently uses Parallax's derived
  Montserrat scaffold.
- **Front-door role:** Parallax is the overhead index that links the other product pages
  (intent-site and the rest), following the portfolio publishing pattern.

## Deploy
GitHub Pages from `main`, root folder. `.nojekyll` is present.

## Checks
`python3 tools/site_lint.py` and `python3 -m unittest discover -s tests -q` run before every
land. What each file is for: `CONTEXT.md`.
