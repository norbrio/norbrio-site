# Releasing a product or update on norbrio.eu

Target rhythm: a new product or an update about every two weeks.

## 1. Update the site data
- New product: add an entry to `src/products.json` (copy an existing one). Set `status` to `beta` until it is ready, then `available`.
- Update: change `version`, add one line at the top of `changelog` (`["version", "YYYY-MM-DD", "what changed"]`). Mark security fixes with "Security:".
- Design/engineering tools (e.g. FSM): set `"professional_notice": true`.
- Run `python3 build.py`. The build fails if any page contains Persian text or an Iran reference.

## 2. Release checklist (the legal & compliance agent checks this)
- [ ] Features, Revit versions, price and trial on the page match the real build
- [ ] Release notes line added; security fixes marked
- [ ] EULA shown at install/first run; About window: "<Product> by Norbrio — Sam Tavosi (autónomo), Spain · norbrio.eu · support@norbrio.eu"
- [ ] In-app "preliminary, check by a qualified engineer" notice for design tools
- [ ] Destructive actions ask for confirmation and are undoable; tested in Revit
- [ ] Signed IP assignment + NDA from everyone who wrote code
- [ ] Open-source components listed; licences allow commercial sale
- [ ] Iran/Persian check passed and logged in the tracker
- [ ] Product name checked in TMview
- [ ] Paddle product and prices set
- [ ] Licence product registered in the central licence system

## 3. Publish
Commit and push to `main`. GitHub Pages publishes `dist/` automatically.

## Opening sales for a product
Set `"sales_open": true` in src/products.json only after the final build passes the release checklist (public key set, licence test in Revit, no Persian/Iran content). Until then the buy buttons show "Coming soon" and paddle.js is not loaded.
