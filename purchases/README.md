# Purchases tutorial build

`run_demo.sh` (needs `SP`, a scratch dir containing `venv/` with the backend requirements, Postgres running, and checkouts of mega-net-erp-cloud and mega-net-erp-cloud-web in `$ERP_HOME`) builds a throwaway database (`pur_demo`), seeds fictional data (`seed_demo.py`) and runs `capture.mjs` (Playwright, real front end).
`voice.py <scratch>/voice` makes the narration (edge-tts), `render.py <scratch>` builds `purchases_tutorial_voiced.mp4` (add `--stills` for PNG frames only).
`probe.py` and `probe2.py` (run with `manage.py shell`) wrote `evidence/api_probe*.json`, the backend answers behind the risks in the report.
Tokens/passwords are random per run and kept outside the repo.
