# Explain Review Implementation Plan
> REQUIRED SUB-SKILL: superpowers:executing-plans. **Spec:** `docs/superpowers/specs/2026-12-06-explain-review-design.md`
**Goal:** explain questions + teacher review + pending points + guide, 1.3.0.
Tests: `./run.sh -d school_test -u smart_school --test-tags /smart_school --http-port=8079`.

## Review Focus
1. Accept twice / accept a non-pending answer: no double points.
2. A student calling review methods: refused.
3. Replay with answers of several questions on the same skill, mastery reached by the accept.

### Task 1: explain type + grading (tests: ideas found/missing, normalisation, constraint, payload hides model answer and keywords)
### Task 2: review states, accept/reject, replay, pending points, news (tests for each + Review Focus)
### Task 3: UI (practice explain input/result, pending badge, panel, news; teacher list, class button) — manual Chrome check
### Task 4: sample S.3 + migration; guide page + menu; Arabic terms; version 1.3.0
### Task 5: fresh install with tests on a new DB; backup + update school20; merge main
