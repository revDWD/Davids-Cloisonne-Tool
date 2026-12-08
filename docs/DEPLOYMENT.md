# Deployment on Cloudflare

**Nothing is deployed yet.** DCT is one static site. There is no Worker code, API, Container,
R2 or D1 (DCT9). `web/dist` is the whole product.

## The one rule

DCT and the card app must never share a Worker name or a route.
- `web/wrangler.jsonc` names the Worker `davids-cloisonne-tool` and, until the owner picks the
  subdomain, has **no route**.
- The card app's Worker is `pokecloisonne`, on `pokecloisonne.abbydavid.com`.
- Before any deploy, read `web/wrangler.jsonc` and confirm it says `davids-cloisonne-tool`.

## Owner's steps

1. **Choose the subdomain**, for example `dct.abbydavid.com` (DCT1 says "its own subdomain"; the
   name is the owner's choice). Then add it to `web/wrangler.jsonc`:

   ```jsonc
   "routes": [{ "pattern": "dct.abbydavid.com", "custom_domain": true }]
   ```

2. **Build and deploy** from your own machine, logged in to Cloudflare:

   ```bash
   cd web && npm ci && npm run build
   ```

   ```bash
   npx wrangler deploy
   ```

   - The first deploy creates the Worker.
   - With `custom_domain: true` it also creates the DNS record and certificate. The zone must be
     on the same account.

3. **Access.** In Zero Trust, add an Access application for the hostname and allow your email
   while the tool is owner-only, as for the card app.

4. **Optional: Git-connected builds.**
   - Workers Builds settings: root directory `web`, build `npm ci && npm run build`, deploy
     `npx wrangler deploy`.
   - Pick the branch to deploy from. This repository's only branch so far is
     `claude/eager-turing-sidecm`; renaming it to `main` first is cleaner.

## What ships

- Static assets only.
- The fixture builder (OpenSCAD wasm) and the card's prebuilt STLs were removed: at 300 mm
  nothing fits a printer bed. The build package is PDFs and an SVG made in the browser.
- Model files (SlimSAM and others, roadmap phase 3) will add static downloads later. Check them
  against the 25 MiB per-file cap for static assets when they arrive.
