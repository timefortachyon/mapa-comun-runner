# MAPA COMÚN — episode draft runner

This repository creates **unpublished episode-script drafts** for six countries using a temporary local Gemma model on GitHub-hosted Actions runners.

## Editorial schedule
- México, Colombia, Argentina, Brasil, Chile and Perú.
- One daily Resumen per country (6–8 minutes).
- A Fondo on Monday and Friday per country (30–40 minutes).
- Brazilian source research is in Portuguese; scripts are drafted in Spanish.

## Run it

### 1. Test one country first
1. Open **Actions → Test Gemma on one MAPA COMÚN country**.
2. Choose **Run workflow**.
3. Keep the first test on **MX + E2B** (the smaller model). You can select another country.
4. Leave the publication date blank to use today's Houston date.
5. The workflow researches one country, drafts only one Resumen, validates it, and saves the mapa-comun-gemma-smoke artifact.
6. Review the script and its source links. Then repeat with E4B to compare quality.

### 2. Generate the six-country batch
After the one-country run works, open **Actions → Draft MAPA COMÚN episodes with local Gemma** and choose **Run workflow**. Select E4B for the first full quality run or E2B for the smaller fallback. Optionally enter a publication date (Houston time, YYYY-MM-DD). Download the mapa-comun-gemma-drafts artifact after the run succeeds.

Both workflows are manual-only. They do not publish, synthesize audio, or deploy a website.

## Compute and privacy
- Gemma runs locally in a temporary GitHub-hosted runner; no hosted model API key is used.
- The model server is stopped at the end of each job.
- Raw extracted article text stays inside the ephemeral job and is not uploaded as an artifact.
- Draft artifacts include scripts and selected source links; treat them as pre-publication editorial material.
- Keep this repository public to use GitHub's standard public runners without consuming private-repository included minutes.
- Do not add voice reference recordings, API keys, personal data, or raw research dumps.

## Important editorial safeguard
Automated checks are not fact-checking. A person must verify claims against the linked publishers, check local context and balance, and approve every script before publication. A failed or insufficiently sourced country batch is held rather than padded with invented content.

## Files
- .github/workflows/gemma-smoke-test.yml: one-country, one-Resumen smoke test.
- .github/workflows/gemma-drafts.yml: manual six-country Gemma workflow.
- scripts/build_episode_batch.py: deterministic six-country schedule.
- scripts/fetch_country_research.py: RSS discovery leads.
- scripts/enrich_country_research.py: publisher article extraction.
- scripts/generate_episode_scripts.py: local Gemma prompts and checks.
- scripts/merge_country_drafts.py: six-country assembly.
- scripts/validate_episode_batch.py: schedule and source-count validation.
- tests/test_episode_batch.py: planner tests.

## License
Review and add an explicit repository license before redistributing this code. The Gemma model has its own separate license and terms.
