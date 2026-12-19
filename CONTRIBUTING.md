# Contributing to FloodTwin IITR

Thanks for contributing. FloodTwin uses a **mentor-controlled fork-and-branch workflow** to keep the shared project baseline reviewable.

## 1. Access and first contribution

1. The repository is public, so you can fork it directly. You do not need collaborator / write access to submit a pull request.
2. Fork the canonical repository to your GitHub account.
3. Clone your fork and add the canonical project as `upstream`:

   ```bash
   git clone https://github.com/<your-username>/FloodTwin-IITR.git
   cd FloodTwin-IITR
   git remote add upstream https://github.com/harshjang/FloodTwin-IITR.git
   git remote -v
   ```

4. Create a branch named exactly after your GitHub username:

   ```bash
   git switch -c <your-github-username>
   ```

5. For your **first contribution only**, add or revise `README.md` with a concise implementation proposal: the problem you will address, intended approach, data / tools needed, validation plan, and expected output. Keep this first proposal PR limited to `README.md`.
6. Commit and push the proposal branch to your fork:

   ```bash
   git add README.md
   git commit -m "Add <topic> implementation proposal"
   git push -u origin <your-github-username>
   ```

7. Open the first pull request against the canonical repository's **`main`** branch with a title beginning `[Initial Proposal]`. The automated check requires this proposal PR to change only `README.md`. Wait for mentor review and for the mentor to create your personal branch in the canonical repository. Do not begin the next phase until that branch exists.

## 2. All subsequent contributions

1. Fetch the canonical repository and its latest personal branch:

   ```bash
   git fetch upstream
   ```

2. Create a topic branch from your personal branch in the canonical repository. **Use a hyphen, not a slash**, because the personal branch itself is named after your username:

   ```bash
   git switch -c <your-github-username>-<short-topic> upstream/<your-github-username>
   ```

   Example: `aman-xtts-finetuning`.

3. Make a focused change, run relevant checks, and commit with a descriptive message.
4. Push the topic branch to your fork:

   ```bash
   git push -u origin <your-github-username>-<short-topic>
   ```

5. Open a PR to the canonical repository and set its **base branch to your personal branch** (`<your-github-username>`), not `main`.
6. Address review comments and keep the PR focused. The mentor decides when approved work is promoted from a personal branch into `main`.

## 3. Pull-request checklist

- [ ] The PR base is correct: `main` only for the initial README proposal; otherwise my personal branch.
- [ ] The change is small, focused, and connected to an agreed task.
- [ ] I have not committed secrets, credentials, private user information, or unapproved datasets.
- [ ] Data sources, licences, dates, CRS, units, and processing steps are documented where relevant.
- [ ] I have run the relevant tests / validation and described the result.
- [ ] Screenshots, maps, or sample outputs are synthetic or cleared for sharing.
- [ ] Documentation is updated where behaviour, data, or methodology changes.

## 4. Branch and commit conventions

- Personal branch: `<github-username>` (created by a mentor in the canonical repository).
- Topic branch: `<github-username>-<short-topic>` (hyphen-separated; do not use `<username>/<topic>`).
- Use descriptive commits, e.g. `Add DEM reprojection validation` or `Document rainfall data provenance`.
- Do not force-push shared branches unless a mentor explicitly instructs you to do so.
- Do not push directly to `main`.

## 5. Data and scientific integrity

Never commit raw, restricted, personally identifying, or very large datasets without prior approval. Record provenance and limitations. Preserve source values; document transformations. Label simulated and modelled outputs clearly. Do not claim a model is validated until the validation evidence is recorded.

## 6. Questions and task allocation

Use GitHub Issues for scoped tasks and bugs. Confirm assignment with a mentor before starting overlapping work. For methodological decisions that affect multiple workstreams, propose an ADR in `docs/decisions/`.
