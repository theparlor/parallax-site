---
title: parallax-site, intent
type: intent
product: parallax-site
maturity: draft
created: 2026-12-16
owner: brien
# Class and compliance profile (harness-discipline spec, section 2.5). The repo is one static page.
# If it ever gains a build step, a script that runs on a schedule, a server or a model call, change
# the class to composite and hold the repo to the code bar: a test suite gates the land and every
# entry point reports to Witness.
product_class: document-shaped
baseline_compliance:
  tdd: partial  # a lint check and its tests gate every land (tools/site_lint.py, tests/test_site_lint.py)
  observability: waivered  # nothing here runs outside a land, so nothing can emit
  distributed_tracing: waivered  # no process in this repo makes or receives a call
  operational_dashboards: waivered  # no job, server or nightly run
  rationale: "One static page and no running code, so a lint check at land stands in for a test suite and there is nothing to observe, trace or chart."
witness_actions: none (static site, one page; no job, hook, server or model call of its own; the one script is a lint that runs only inside a land, and the session kit reports each land)
---
# parallax-site, intent

## Purpose

Give Parallax one public page that states the coherence-stack hypothesis plainly enough for invited peers to challenge it, and nothing else.

## What must stay true

- The page stays out of search engines until the launch decision is made.
- The product decides what Parallax is and claims. This page follows it and never leads it.
- The repo is public, so nothing private is written in it.

The rules an edit must keep, and the check that holds them, are in `CONTEXT.md` at the repo root.
