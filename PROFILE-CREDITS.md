# Profile graphics credits

This profile is customized for Harsh Pal from the user-provided free
**GitHub Profile, Alive** resource by [Yadavbalbir (@sudoengineer.ai)](https://github.com/Yadavbalbir).

Original resource: https://github.com/Yadavbalbir/sudoengineer-resources/tree/main/github-profile

Original repository notice: Copyright (c) 2026 Yadavbalbir (@sudoengineer.ai).
The original repository states that its guides are licensed CC BY-NC 4.0.
The notice also says third-party names, logos and code remain under their own licenses.
This attribution does not grant or change any license for third-party code.

Adaptations include Harsh's public projects, colors, custom skills tiles,
real initial public contribution data, and an updater with a public-data fallback.

The Inter and Space Grotesk font files are distributed with their respective
SIL Open Font License notices in `scripts/profile_alive/fonts/`.

## Maintenance

- To update the animated project/intro panels after editing `profile.json`, run
  `python scripts/profile_alive/build_panels.py profile.json .` from the repository root.
- To regenerate both contribution cards locally, run
  `python scripts/profile_alive/refresh.py` with network access; GitHub Actions
  attempts its built-in token first and uses public GitHub data if GraphQL is unavailable.
- Contribution stats cover the available public calendar and public owned, non-forked repos.
  Language percentages represent code bytes, not proficiency.
