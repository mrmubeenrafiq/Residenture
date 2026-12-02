# Residenture / Dubai Property Nest website

Single-page static site (index.html). Brand: Dubai Property Nest now, converts to Residenture after licence.
Deploy: Hostinger, static, branch main.

## SEO pages (real URLs)
Every route (communities, off-plan, property types, about...) also exists as a real page, e.g. /communities/business-bay/.
They are generated from index.html by `node tools/build_pages.js`. Edit index.html only, never the generated folders.
A GitHub Action rebuilds them on every push to main. Inside #v keep the `<!--pre--><!--/pre-->` markers.
