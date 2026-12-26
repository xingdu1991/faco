# SRI-01 · Spatial research interface prototype

An **isolated, fictional-data** interaction experiment. Do not use it as an inventory or evidence source. It has no API, database, data ingestion, AI layout, or production connection. No FACO data files, app routes, registry, or deployment configuration are changed.

Open `index.html` in a modern browser, or run from the repository root:

```sh
python -m http.server 8000
# http://localhost:8000/prototypes/sri/
```

## Explore
- Scroll or pinch to zoom continuously; the pointer/pinch midpoint remains anchored. Drag the background to pan. Use the +, − and reset controls, or keyboard +/−/Home and arrows.
- Select a domain to move from ecosystem to entities. Select an entity to reveal its fictional evidence records. Semantic content changes at two thresholds; opacity transitions overlap smoothly.
- Search by entity/domain name, description or metric. Press "/" to focus search; Enter chooses the first match. Map nodes, domain list and altitude buttons offer alternate non-gesture navigation.
- Relationship color and dash distinguish reported, estimate, and hypothesis. These are illustrative categories, **not calibrated confidence probabilities**.
- All 15 fictional entities, 14 illustrative relationships and 30 synthetic evidence records are embedded in `model.js`; stable IDs are local to this fixture only.

The small dependency-free HTML/CSS/JS/SVG implementation deliberately avoids adopting a full production framework before the interaction is validated. React/TypeScript/WebGL remain candidates for larger real-data mapping in SRI-02. The existing Streamlit interface remains unchanged; the prototype is neither integrated nor deployed.

## Verification

```sh
node --test prototypes/sri/tests/model.test.cjs
CHROME_BIN=google-chrome SRI_SCREENSHOT_DIR=/tmp/faco-sri-qa \
  node prototypes/sri/tests/browser-smoke.cjs
```

Chrome/Chromium and Node 22+ are required for the second command. Smoke checks semantic navigation, selected entity evidence, search, reset, panning, wheel zoom, mobile layout and alternate controls. It writes screenshots for visual review. Model tests cover fixture references, altitude continuity, projection/inversion, anchor-preserving zoom, and search.

## Stage acceptance
- User can move ecosystem → domain → evidence and return without losing navigational context.
- Visual confidence categories remain explicit; mock records are clearly flagged.
- No production data or permissions are affected.
- Validate the interaction with users before selecting a production frontend. Large graph scalability, real graph/evidence adapters, historical comparison, complete screen-reader and touch validation, and deployment are intentionally deferred.
