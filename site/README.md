# trackcheck.sarati.io

The product site of Sarati TrackCheck: static pages in `cloudflare/`, served by Cloudflare Pages (project `trackcheck`, direct upload) at `https://trackcheck.sarati.io`. It keeps the rules of the Sarati AgentReady site (`agentready.sarati.io`), no scripts of its own and a strict Content-Security-Policy, with a look of its own: three overlapping circles for the code, the tracking plan and the data, the three things an audit compares.

- `cloudflare/` is exactly what is uploaded. Pages serves `how-it-works.html` at `/how-it-works`, applies `_headers` and `_redirects`, and serves `404.html` for unknown paths.
- The CSS is one file, `style.css`, so the CSP allows styles from the site itself only (`style-src 'self'`), with no inline styles.
- The CSP is set twice: in `_headers`, and in a `<meta http-equiv>` tag on each page, which also covers previews served without `_headers`. Browsers enforce both, so change them together (the meta tag can't carry `frame-ancestors`).
- The pages use root-relative links (`/style.css`, `/how-it-works`), so preview them through a server that maps clean URLs, such as `npx serve site/cloudflare`, not by opening the files.

## Deploying

Upload the folder as a new production deployment of the `trackcheck` project:

```bash
npx wrangler pages deploy site/cloudflare --project-name trackcheck --branch main
```

(`wrangler login` first, with an account that can edit the project.)

## Cloudflare settings this host relies on

The `sarati.io` zone also serves the Sarati website and AgentReady, so zone-wide settings apply here too.

- DNS: `trackcheck` is a proxied CNAME to the project's `pages.dev` address, attached as a custom domain of the project.
- A configuration rule for `http.host eq "trackcheck.sarati.io"` turns Email Obfuscation and Rocket Loader off. The zone has Email Obfuscation on, and the pages' CSP blocks Cloudflare's decoder script, so the contact address would otherwise show as "[email protected]". The pages also carry `<!--email_off-->` markers.
- Web Analytics is on for the zone with automatic setup, so Cloudflare adds its beacon script to every page here. The CSP allows that and nothing more: the script from `static.cloudflareinsights.com` (`script-src`), and its reports (`connect-src`), which go to `/cdn-cgi/rum` on this host, or to `cloudflareinsights.com` when the beacon's settings carry no version. Without these the CSP blocks the beacon, and the host shows no visits.
- Always Use HTTPS is on for the zone. Before adding a zone-wide rule, check it against this host, or limit it to its own host.

## Before changing a claim

Every number and capability on the pages comes from `ts/README.md` (Accuracy, Supported code, Network and memory). Change them together.
