# Deployment on Cloudflare

**Deployed by the owner (2026-12-09); subdomain `dct.abbydavid.com`.** DCT is one static site. There is no Worker code, API, Container,
R2 or D1 (DCT9). `web/dist` is the whole product.

## The one rule

DCT and the card app must never share a Worker name or a route.
- `web/wrangler.jsonc` names the Worker `davids-cloisonne-tool` with the route
  `dct.abbydavid.com` (chosen by the owner, 2026-12-09).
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

3. **Optional: keep the site private (Cloudflare Access).** Without this, anyone who knows the
   address can open the tool. Nothing private is stored on the site (projects stay in your
   browser), so this only keeps an unfinished tool out of view. Access is part of Cloudflare's
   "Zero Trust" section, which is free for a few users.
   - First time only: in the Cloudflare dashboard open **Zero Trust** and complete its setup (a
     team name and the Free plan).
   - Then **Workers & Pages** > `davids-cloisonne-tool` > **Access** tab > **Protect this Worker
     behind Access** > **All traffic**, allow your own email, **Apply Access**.
   - This covers every address the Worker answers on (the custom domain, `workers.dev` and
     previews). Test in a private window: you should get a sign-in page.
   - Dashboard names checked against Cloudflare's documentation on 2026-12-09; they change.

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
