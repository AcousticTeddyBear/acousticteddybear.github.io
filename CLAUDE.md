# acousticteddybear.github.io

GitHub Pages serves this whole repo from branch `main`, folder `/` (root). The repo is public, so
never add anything private. Don't change the Pages source folder: the pages below share it.

- `splitsteps-project-tracker/`: read-only dashboard for the private `splitsteps-docs` repo. No build step.
- `sealion6-guide/`: car guide, generated from `sealion6-guide-src/`.

All pages share one web address, so they also share browser storage, where the tracker keeps a
GitHub token. Never insert outside data into any page as raw HTML.

## Sealion 6 Owner's Guide (static PWA)

Phone-first offline guide to the BYD Sealion 6 DM-i, live at `/sealion6-guide/`.
Full details: `sealion6-guide-src/SEALION6_GUIDE_HANDOFF.md` (read it before changing the guide).

- Edit only `sealion6-guide-src/` (content in `content/*.md`, styles and script in `assets/`).
  `sealion6-guide/` is generated, so never edit it by hand, and don't rename it: installed phones use that address.
- After any change: `python sealion6-guide-src/build.py`, then `python sealion6-guide-src/tests/check_site.py`.
  Commit both folders together (the build re-versions the offline cache).
- Facts must match the BYD Sealion 6 DM-i owner's manual. When a fact changes, update the source
  table in the handoff, §7. Don't add the manual PDF to the repo.
- Keep all site paths relative. Theme key: localStorage `sealion6-theme`. Renaming a `##` heading
  changes its #id, so check the links listed in the handoff, §6.
- Never add a plate number, VIN, home location, loan/payment details or personal phone numbers.
