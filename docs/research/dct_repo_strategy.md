# DCT repository strategy: separate repo, monorepo, or fork with shared libraries

Investigator report 2026-12-05. Research only; no code changed. Evidence labels:
**[code f:l]** read in the repository; **[doc]** stated in a repo document; **[calc]** arithmetic on
repo numbers; **[opinion]** my judgement; **[recalled]** from my own knowledge of GitHub, npm and
Cloudflare behaviour, not re-checked this session (verify before acting). No web source was fetched.

## 0. Summary

- The card product and DCT share an *algorithmic* core (about 70 % of web/src by the earlier
  investigation [doc studio_architecture.md section 4]) but DCT will change the *contracts* of that
  core (region instead of a 47 x 36 window, profiles instead of `CARD`, 305 mm scale, fill media, new
  ops). Code that is shared in algorithm but unstable in contract is the worst case for a shared
  package [opinion].
- The card app is validated by one physical bench build only for the tray; most limits are
  *assumed* [doc AGENTS.md rule 4, MANUFACTURING.md]. The owner's top constraint is "do not
  destabilise the card workflow" [task statement].
- Recommendation: **a separate repository started as a history-preserving copy ("fork by copy",
  not a shared package), with an `UPSTREAM.md` ledger, and the card repo hardened first with a
  golden-kit test and branch protection.** Extract a shared package later only if a trigger in
  section 5 fires. Details and plan in "Recommendation".

## 1. What would be shared, and how stable each part is

Stability = how likely the file is to change in the next 6 months in the card repo (S0 stable,
S1 occasional, S2 active). DCT change = does DCT need an incompatible change.

| Module | Lines [measured, studio_architecture.md] | Card stability | DCT incompatible change? | Verdict |
|---|---|---|---|---|
| `web/src/engine/` raster, arcs, smooth, gaps | 711 | S0 to S1 (smoothing is being tuned; `smooth.ts` is the "styling pass") | Style engine will rewrite `smooth.ts`; others no | Shareable, but DCT will diverge in `smooth.ts` |
| `engine/outline.ts`, `ingest.ts` | 285 | S1 | `WINDOW_MM` constant [code outline.ts:10, ingest.ts:42] to region; process constants [code outline.ts:11-14] to profile; ingest must accept non-outline sources | Diverges |
| `core/graph.ts` (op log, replay) | 243 | S1 | `window_mm` to `region` (design-graph 0.4) [code graph.ts:13]; new ops (AI-proposed batches, fills, style) | Diverges: the contract itself changes |
| `core/checks.ts`, `crop.ts` | 303 | S0 | No | Shareable as is |
| `core/session.ts` | 55 | S0 | Format `pokecloisonne-project/0.3` [code session.ts:7,43] to `studio-project/1.0`, ink cap `4e6` px [code session.ts:46] (a 305 mm piece at 20 px/mm is 6100 px per side, so scale policy must change [calc]) | Diverges |
| `core/review.ts`, `gate.ts` | 280 | S1 (limits are tuned from bench feedback) | `LIMITS`/`GATE` are card-process numbers [code review.ts:10-18, gate.ts:15-25]; rectangular window assumed [code gate.ts:80, review.ts:100]; copper/enamel/sand/resin need other rules | Diverges: values and shape |
| `core/card.ts` | 29 | S0 | Replaced by piece profile | Card-only |
| `core/scad.ts`, `kit.ts`, `guide.ts`, `sheet.ts` | 1,186 | S1 to S2 (kit text and sheets are bench-driven) | Frames, README, guide text are card workflow (stamp-and-place D26-D31) [code kit.ts:246-255, guide.ts:52-59]; DCT has a different workflow (12 x 12 in copper, fills) | Generic halves shareable (stitch, findPins, per-wire sheets); text card-only |
| `web/src/cad/` worker | 200 | S0 | Part list is card kit [code cad/index.ts:24-36]; runner is generic | Shareable runner, card-only parts list |
| `main.ts`, `index.html` | 661 | S2 | DCT needs candidate strip, profile pickers, different crop | Card-only; DCT writes its own shell |
| `cad/*.scad`, `parts.json`, `cad/build/` | 1,541 | **Frozen** for tray/pads/`slot_clear` [doc AGENTS.md rule 7] | 305 mm pieces need new geometry (the tray is bench-validated for the 64.0 x 89.0 pocket only) [doc studio_architecture.md 1.3] | Must not be edited for DCT. DCT copies `config.scad`-style files into its own tree; frozen files stay card-owned |
| Python `engine/pcengine/` | 804 | S0 (reference; unused by web app) [doc AGENTS.md] | DCT AI prototyping may use it | Card keeps it; DCT may copy `outline.py`, `hierarchy.py` as research harness |
| Tests | web 1,279 lines | follows code | `guide.test.ts`, `scad.test.ts` import `CARD` [doc studio_architecture.md 4] | Travel with the code that is copied |

Reading: the *truly* stable shared set (`raster`, `arcs`, `gaps`, `checks`, `crop`, cad runner) is
roughly 1,200 of 3,836 lines [calc from the table], about a third. Everything the owner wants to
change for DCT sits in the other two thirds, which are also the files that carry the card's bench
evidence. [opinion]

## 2. Options evaluated

Scale used: low / medium / high risk or cost. The criteria are the owner's.

### (a) Separate repo, copy and diverge

- Card risk: lowest. No coupling; a DCT mistake cannot reach the card deployment [opinion].
- DCT speed: highest; no cross-package version dance, any contract can change on day one.
- Sync cost: manual. Bug fixes in `engine/` or `checks.ts` must be ported by hand. With a single
  maintainer and AI agents, a ledger file plus a "compare upstream since commit X" prompt is cheap
  (opinion); drift is the real price.
- CI: duplicated (web test + build, cad job). The cad CGAL job takes the 31 s CGAL build plus
  verify.py [doc ARCHITECTURE.md; code .github/workflows/ci.yml]; DCT can drop it initially.
- Licence/GPL: independent. DCT chooses its own licence; each repo carries `NOTICE.txt` for the wasm.
- Agent workflow: simplest. A Claude Code session is scoped to one repository (this repo is attached
  as `revdwd/pokecloisonne_v2` [session context]); a new repo means a new session scope, which is
  also a safety boundary: a DCT session cannot push to the card repo [opinion; verify the scoping
  in the Claude Code docs, `github.access` topic].

### (b) Monorepo with shared core (npm/pnpm workspaces)

Layout: `packages/core` (engine, graph, checks), `apps/card`, `apps/dct`, `cad/` shared.

- Card risk: medium to high. Any change to `packages/core` is, by construction, a change to the
  card build unless the card pins a published version, which defeats the workspace [opinion].
  Branch protection and required checks are per repository, not per path (`CODEOWNERS` can require
  review per path, but the owner is the only reviewer) [recalled].
- Deployment: two Workers from one repo is supported: each Workers Builds connection can set a root
  directory, and build watch paths can restrict triggers [recalled; verify in Cloudflare docs]. Risk:
  a shared-path change redeploys the card site on a DCT-driven edit unless watch paths are exact.
- Refactor cost now: high. `web/` has no workspace layout; imports are relative
  (`./core/...`, `./engine/...` [code main.ts:1-18]); `web/package.json` has three devDependencies
  and one dependency [code web/package.json], so the dependency side is easy, but moving files
  changes every path in a repo whose `AGENTS.md`, six docs and CI reference `web/src/...` [doc].
  Moving files now is exactly the "generalisation touching the card" the owner wants to avoid.
- DCT speed: slowed; every contract change in `core` forces a card migration or a core fork
  (`core-v2`) inside the monorepo [opinion].
- Licence: one repo, one licence for both products; GPL wasm notice shared. Cannot license the
  experimental platform differently.
- Agent workflow: one scope; a session editing DCT can edit card files. Needs AGENTS.md rules per
  directory (cheap but easy to forget).
- Benefit: single CI, one test suite for shared code, atomic changes. Real, but only when the
  shared surface is stable, which it is not yet.

### (c) GitHub fork with shared libraries

- A GitHub "fork" of a private repo stays tied to the parent network and is meant for upstream
  PRs [recalled]. For two products owned by one person it offers nothing a mirror clone does not,
  and a fork cannot be a separate repo visibility/licence story if the parent is later made public
  [recalled]. "Shared libraries" is then (a) or (d)/(e) below. Treat as (a) with extra coupling.

### Hybrids

| Option | What it is | Card risk | DCT speed | Sync cost | Verdict |
|---|---|---|---|---|---|
| (d) Publish core as private package (GitHub Packages npm registry) | `@revdwd/cloisonne-core` published from card repo or its own repo; both apps depend on a pinned version | Low if card pins | Medium; each DCT contract change needs a major release | Medium; release process, auth token in Cloudflare builds (a secret in the build environment) [recalled: npm packages in GitHub Packages need a token even to install] | Premature; core's contract is what DCT changes |
| (e) git subtree/submodule of a core directory | DCT embeds a path of the card repo | Low for card; high friction for agents (submodules are easy to leave dirty) [opinion] | Medium | Medium | Worse than (a) for an agent-driven flow |
| (f) Vendoring with a sync script | Script copies named files (`raster.ts`, `arcs.ts`, `gaps.ts`, `checks.ts`, `crop.ts`, cad runner) from a card tag into `dct/vendor/card/`; DCT never edits them in place | Lowest, one-way | High: copy is local, can be patched with an overlay file | Low: script prints a diff when the card changes; owner decides per file | Good complement to (a) for the stable third |
| (g) Fork now, extract later | Start as (a); after DCT's contracts settle and a second consumer needs the same code, extract `core` to a package or workspace | Lowest now | Highest now | Deferred | The recommended path |

## 3. Cross-cutting items

- **Cloudflare, two sites.** The card Worker is `pokecloisonne` with route
  `pokecloisonne.abbydavid.com` [code web/wrangler.jsonc]; DEPLOYMENT.md still says "never run" and
  "nothing deployed" [doc], but AGENTS.md says the owner deployed and used it [doc AGENTS.md section
  5]; reconcile when editing docs. A second repo gets its own `wrangler.jsonc` with a different
  `name` (for example `dct`) and its own custom domain on a second subdomain; separate Workers have
  separate deployments, rollbacks and Access policies [recalled]. This is the cleanest isolation
  Cloudflare offers: no shared build, no shared secrets [opinion]. DCT should start behind
  Cloudflare Access like the card site did [doc DEPLOYMENT.md], because it is experimental and has
  no validated rules.
- **Accidental deploys.** In (a) the risk is zero by repository. Also check that the card Workers
  Builds connection has `main` as its production branch and that DCT's connection is a different
  repo; rename `wrangler.jsonc` `name` in the copy *before* the first DCT deploy, or `wrangler
  deploy` from the copy would overwrite the card Worker [code web/wrangler.jsonc:4]. This is the
  single highest-impact accident in the plan.
- **Python engine.** Keep it only in the card repo. `layout.py` is brand-specific and unused
  [doc studio_architecture.md 1.4]; DCT copy should not carry it or `api.py` (D13 made it unused).
  DCT may copy `outline.py` and `hierarchy.py` as an AI/research harness, labelled reference.
- **`cad/` frozen geometry.** Rule 7 stays in the card repo only; the prebuilt manifest check
  (`--check-manifest`) already enforces byte-equality of the five prebuilt fixtures with sha256
  [code ci.yml cad job, cad/build/README.md]. DCT starts from a copy of `cad/` but renames the copied
  frozen files so no one believes DCT tooling is validated; new 305 mm tooling is "assumed,
  unvalidated" [doc STUDIO_PROPOSAL.md section 7 and risk table].
- **Licence.** The repo has no licence and says "all rights are reserved" [doc README.md:78]; Q5 is
  open [doc DECISIONS.md]. OpenSCAD wasm is GPL-2.0-or-later and is shipped as a separate file with
  `NOTICE.txt` [doc web/public/openscad/NOTICE.txt]. Two repos make the choice per product and per
  repo; a monorepo forces one. Keep `NOTICE.txt` and the wasm pin in both. Not legal advice.
  Choose DCT's licence before it is made public; a copy of code from the card repo carries the card
  repo's rights, which are the owner's, so relicensing is the owner's choice [opinion].
- **Rule 5 (original test art only).** Applies to both; copy the rule into DCT's `AGENTS.md` on day
  one, because "any artwork" is where a franchise image will tempt an agent.
- **Agent workflow.** Per-repo sessions mean each product has its own `AGENTS.md` state log; AGENTS.md
  section 5 is single-product. Give DCT its own, and a short "relationship to PokeCloisonne" section.
  The owner's preference for cheaper sub-agent models [doc AGENTS.md section 4] carries over; DCT
  exploration (AI, style) is the better place for it because the output is pictures reviewed by the
  owner, whereas anything that edits the card's kit text should be reviewed independently
  [doc AGENTS.md section 4].

## 4. Scoring (opinion; 1 worst, 5 best)

| Criterion | (a) separate copy | (b) monorepo, workspace | (c) fork | (d) private pkg | (f) vendor sync |
|---|---|---|---|---|---|
| Card safety | 5 | 2 | 4 | 4 | 5 |
| DCT experiment speed | 5 | 2 | 4 | 3 | 4 |
| Sync cost | 2 | 5 | 3 | 3 | 3 |
| CI duplication | 2 | 5 | 2 | 3 | 2 |
| Cloudflare isolation | 5 | 3 | 5 | 5 | 5 |
| Licence flexibility | 5 | 2 | 3 | 4 | 5 |
| Agent-friendliness | 5 | 3 | 4 | 3 | 4 |
| Cost to start this week | 5 | 1 | 4 | 2 | 4 |

(a) with the vendoring script (f) for the stable third scores highest on the criteria the owner
named first. The two criteria where (a) loses (sync cost, CI duplication) are costs in maintainer
time, and they can be measured later; the criteria where (b) loses are risks to a validated product.

## 5. When to extract a shared core

Extract (monorepo or package) only if **all** hold [opinion]:
1. The card has completed bench build A7 and its kit text and limits have stopped changing for
   about two months (so the shared files are S0).
2. DCT's region/profile contract has been used on a real second piece (so the abstraction is not
   speculative; both studio reports flag this) [doc studio_architecture.md 5.1].
3. At least three files have needed the same bug fix in both repos (ledger evidence), or a third
   consumer exists (CLI, local AI helper) [doc studio_architecture.md 3.7].
Then prefer a pnpm/npm workspace in a *new* third repo `cloisonne-core`, published as a git tag
dependency (`github:revDWD/cloisonne-core#v1.0.0`), over GitHub Packages, to avoid registry tokens in
Cloudflare builds [recalled; verify install of private git deps in Workers Builds]. The card
consumes it only by explicit version bump, after the golden kit test passes.

## Recommendation

**Option (a) plus the one-way vendor script (f); extraction deferred (g).**

Migration plan:

1. **Harden the card first (this week, card repo, no feature changes).**
   - Add a golden-kit test: build the kit for the demo design (`web/src/demo.ts`) with a fixed date
     (`main.ts:484` uses `new Date()`, so inject the date) and compare the cut list, README, guides,
     `pattern_data.scad` and sheet SVGs against checked-in snapshots (the existing tests cover text
     in pieces; there is no whole-kit byte test today [code grep of `*.test.ts`]). The
     prebuilt-STL manifest check already covers fixtures [code ci.yml].
   - Tag `card-v1-baseline` on the commit the owner deployed.
   - Branch protection on `main`: require the three CI jobs, no force-push [recalled GitHub setting].
   - Add `CODEOWNERS` entries for `cad/` and `web/src/core/{scad,kit,guide,sheet}.ts` (only useful
     as a prompt for agents; optional).
2. **Owner creates the DCT repo** (they act): GitHub, new private repo, name to decide (for example
   `revDWD/dct`), empty, no template. Then `git clone --mirror` the card repo and push to it so
   history and blame survive [opinion; or a fresh `git init` plus one import commit if the owner prefers
   a clean log]. Do not use GitHub's Fork button [section 2(c)].
3. **In the DCT repo, first commits (agent, DCT session)**: rename `wrangler.jsonc` `name` and route to
   the new subdomain *before anything else*; delete the card-specific surface that DCT will not
   use (`engine/pcengine/layout.py`, `api.py`, V1 colour experiment unless wanted, docs of the card
   workflow moved to `docs/from-card/`); write DCT `AGENTS.md`, `UPSTREAM.md` (source repo, commit
   sha copied, per-file status "vendored / diverged / deleted"), keep rule 5 and the evidence-label
   rule.
4. **Owner creates the Cloudflare project** (they act): in the dashboard, Workers & Pages, create from
   the new GitHub repo with Workers Builds, root directory `web`, build `npm ci && npm run build`,
   deploy `npx wrangler deploy` (the same recipe as card [doc DEPLOYMENT.md]); add the custom
   domain on a second subdomain of abbydavid.com; add an Access application allowing only the owner
   [doc DEPLOYMENT.md]. Verify the card Worker's builds are untouched.
5. **Vendor script**: `scripts/upstream-diff.sh <card-tag>` prints which of the stable-third files
   differ from the card tag; DCT never edits those files, it overlays (wraps) them. Everything else
   is DCT-owned and free to change.
6. **Card app stays frozen** except for bench-driven fixes. Fixes to shared stable files go to the
   card first, then are ported by the ledger; DCT-first fixes (for example in `checks.ts`) are
   proposed back only if the owner wants them in the card, after the golden-kit test.
7. **Review point after A7 and a first real DCT piece**: evaluate section 5 triggers; decide whether
   to extract.

First thing this week: step 1 (golden-kit test, tag, branch protection); nothing in DCT can start
safely before the baseline exists, and none of it needs a decision from the owner.

## Questions for the owner

1. Repository name and second subdomain for DCT, and is the working name final enough to put in
   `wrangler.jsonc`? (The name is a public URL.)
2. Should DCT start with full git history of the card repo (mirror) or a clean log?
3. Is DCT private and behind Cloudflare Access for now, and which licence (Q5) for each repo?
4. Do you accept a golden-kit snapshot test in the card repo, which will make any intentional kit
   text change require an explicit snapshot update?
5. Will you review ported bug fixes between the repos (`UPSTREAM.md`), or should an agent port and
   you only see the diff summary?
6. Does the card repo keep the `engine/` Python reference alone, or should DCT also carry the colour
   experiment for AI prototyping?
7. Is DCT allowed to depend on a model-weights download or a local helper (D13/rule 6), given it will
   be a separate deployment with its own rules? (If hosted inference is in scope, the repos' rule
   sets must diverge, which is another reason for separate repositories.)
