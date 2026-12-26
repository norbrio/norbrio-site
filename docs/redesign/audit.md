# W01 • Norbrio redesign preservation checklist

Baseline: [main at 9887c71](https://github.com/norbrio/norbrio-site/tree/9887c718b5be1eb91a6935fb23892f9708d60436), 24 December 2026. All paths below are relative to https://norbrio.eu. Regenerate with `python build.py` from the repository root and compare the recursive file list in `dist/` before W03. The build replaces dist. Public mode emits 34 files (20 top-level entries including two directories).

## Page routes

Preserve direct loads, navigation, deep links, focus order and back navigation. For W03 record a 200 response or a reviewed redirect with its destination for each route.

| Route | Purpose and behaviours to retain |
| --- | --- |
| `/`, `/index.html` | Same homepage. Canonical root. Product discovery at `#products`, benefits at `#why`, help at `#support`. Keep both forms of fragment links. |
| `/cadcleaner.html` | Available Revit product. Preserve `#features`, `#demo`, `#screenshots` with keyboard-accessible gallery and close control, `#guide`, `#pricing`, trial download and `#changes`. Retain compatibility, limits and install guidance. |
| `/loadbrio.html` | AutoCAD product preview. Expected 15 January 2027. Launch interest opens `mailto:support@norbrio.eu?subject=Loadbrio`. No sale or download. |
| `/thank-you.html` | Noindex order confirmation, Paddle receipt, machine code, activation and support instructions. Preserve independently of the direct checkout redirect. |
| `/terms.html` | Terms of Sale, buyer and reseller relationship, purchase and renewal conditions. |
| `/refund.html` | Refund Policy, 30-day guarantee and request process. |
| `/eula.html` | CadCleaner End User Licence Agreement v1.2, effective 22 December 2026. Keep installer and customer notice target intact. |
| `/professional-use.html` | Professional Use Notice, qualified review and project responsibility. |
| `/privacy.html` | Privacy Policy, processing, providers, retention and rights. |
| `/security.html` | Security & Support Policy, reporting and supported versions. |
| `/legal-notice.html` | Legal Notice (Aviso legal), business identity and contact. |

Keep all seven legal links in the footer. Require an empty diff of `src/legal/` and compare the generated legal main text including dates and seller substitutions. Header and footer changes must leave that text intact.

## Sales, activation and support

- Homepage product card and shared CadCleaner navigation lead to the product. “See pricing” jumps to `/cadcleaner.html#pricing`. Monthly EUR 8 and annual EUR 80 are the two checkout buttons. Keep EUR across products. Read plans from `src/products.json`.
- `buy_button` requires open sales, a configured client token and the matching plan ID. Otherwise the button is disabled. Preserve the plan-specific `button.buy[data-price]` mapping and `checkout_script` loading https://cdn.paddle.com/paddle/v2/paddle.js on the sales page. Each button opens Paddle.Checkout with one unit of its own plan in the English light overlay. Verify both overlays and close without paying.
- On `checkout.completed` with a transaction ID, wait 2.5 seconds and redirect to `https://license.norbrio.eu/activate?order=` plus the URL-encoded ID. Keep https://license.norbrio.eu/activate for manual activation and https://license.norbrio.eu/account for keys, renewal and cancellation.
- Preserve `/index.html#support`, `mailto:support@norbrio.eu` and the two-working-day response guidance. Keep `mailto:license@norbrio.eu` for licence delivery information.

## Installer integrity

Computed from the pinned MSI files and checked again in dist. The generated trial link uses the current file. The rollback is copied and directly addressable. There is no separate hash file in this build.

| Path | Role | SHA-256 |
| --- | --- | --- |
| `/downloads/CadCleaner-1.8.2.msi` | Windows trial, live | `392eabee20eaf1a713415d3baab1a71b135da43c2b579159205d07e1dc51ae6c` |
| `/downloads/CadCleaner-1.8.1.msi` | Rollback | `e38a0b5db9f0453e8f9eeb58a1673a7e8e9d4641953cbb81646989f9d9073d79` |
| `/downloads/CadCleaner-1.8.0.msi` | Rollback | `dd47aa17e83f5cb0a64669d3939eff0a4316de5d44c41e6a17327b0cffb38513` |

## Other output paths

- `/style.css`, `/favicon.ico`, `/favicon.svg`, `/og.jpg` provide shared styles, icons and the social preview.
- `/robots.txt` permits crawling and links to `/sitemap.xml`. Nine sitemap URLs cover root, CadCleaner and seven legal pages. Coming-soon and thank-you pages are omitted. Preserve per-page canonical and OG URLs and absolute preview image. `/CNAME` is deployment metadata for the domain.
- Keep the entire copied media directory, including older unlinked paths.

- `/img/cad-families.jpg`
- `/img/cad-health.jpg`
- `/img/cad-layers.jpg`
- `/img/cad-models.jpg`
- `/img/cad-tools.jpg`
- `/img/cadcleaner-demo.mp4`
- `/img/cadcleaner-files.jpg`
- `/img/cadcleaner-links.jpg`
- `/img/cadcleaner-purge.jpg`
- `/img/cadcleaner-ribbon.png`
- `/img/demo-confirm.jpg`
- `/img/demo-files.jpg`
- `/img/demo-poster.jpg`
- `/img/demo-result.jpg`

## Build and release checks

1. Reuse `build.py`, `src/site.json` and `src/products.json`. Check legal title comments, required assets, live/beta versus coming-soon routing and public flags. Private mode replaces the output with a holding page including a private-only 404 and optional test checkout. No such routes exist in this baseline. Noindex suppresses robots and sitemap generation.
2. The script blocks literal `{EFFECTIVE}` and `{RELEASE_DATE}` in source HTML, JSON, CSS and JS and generated HTML. Generated HTML also rejects U+0600–U+06FF, Iran, Tehran, +98, .ir and fa-IR per its regex. Add an independent check for other unresolved placeholders.
3. **Decision required before W03.** The current build has no personal-name gate. The existing seller name appears in terms, refund, EULA, privacy, security and legal notice. The four non-legal pages have no such matches. Agree the exact scope with Sam before enforcing an absolute ban. Preserve legal wording meanwhile.
4. Pages workflow runs on main pushes or manual dispatch and deploys dist. Do not dispatch for review. Test locally and keep the prototype isolated. Repeat link, fragment, SEO, checkout, legal and binary checks on the latest main. Verify keyboard interaction and Lighthouse homepage performance and accessibility (each at least 90).
5. BOQ has no route at this baseline. Include a coming-soon card in the prototype. Carry forward the BOQ team's actual card and any new routes from main at W03. Implementation waits for prototype acceptance, Claude review and Sam's merge approval.
