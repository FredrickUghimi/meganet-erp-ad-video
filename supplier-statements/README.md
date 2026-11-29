# Supplier Statements tutorial build

`run_demo.sh` (needs `SP`, a scratch dir containing `venv/` with the backend requirements, Postgres running, and checkouts of mega-net-erp-cloud and mega-net-erp-cloud-web in `$ERP_HOME`) builds a throwaway database (`ss_demo`), seeds fictional data (`seed_demo.py`: the purchases-video seed plus Sample Supplier A Ltd's two purchases, two payments and one return on real dates) and runs `capture.mjs` (Playwright, real front end, 1700 px wide desktop layout; it fails if any table text is cut off or a currency symbol / country name is on the page).
`voice.py <scratch>/voice` makes the narration (edge-tts, en-NG-AbeoNeural), `render.py <scratch>` builds `supplier_statements_tutorial_voiced.mp4` (add `--stills` for PNG frames only).
`probe_statement.py` (run with `manage.py shell`, throwaway database) wrote `evidence/api_probe_statement.json`: what the backend answered for no-activity, long lists, boundary dates, future-dated entries, an overpaid and a deactivated supplier, roles, tenant isolation, exports, audit.
`evidence/capture_log.json` is what the real screens showed. Tokens/passwords are random per run and kept outside the repo.
