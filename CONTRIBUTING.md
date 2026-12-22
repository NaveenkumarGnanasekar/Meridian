# How we work
- `main` always runs. Never push to it directly.
- Branch names: `feat/<module>-<short-name>`, `fix/...`, `docs/...`.
- Every change goes through a pull request with at least one reviewer (see `.github/CODEOWNERS`).
- Agree API shapes in `docs/api-contracts.md` before building screens.
- Use the words in `docs/data-dictionary.md` (lead, conversion, disbursement, active customer).
- Definition of done: works in the shared app, tested, documented, metric reported.
- Never commit real customer data or keys. Only synthetic data and `.env.example`.
- Record big decisions in `docs/decisions/`.
