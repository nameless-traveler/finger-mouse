# How changes are made here

The user pushes to GitHub themselves, and the assistant that built this project could not touch their files. So every change reaches them as a **patch file**: real Git commits written out with `git format-patch`. The user makes a branch, applies the patch with `git am`, pushes the branch and opens a pull request. A patch is a commit, so it exists only on the branch where it is applied. Nothing runs as a script and nothing is applied to every branch.

If you can edit the user's checkout directly, still work on a branch, show the diff and let them push. The rest of this page is for when you can only hand over files.

## What you hand over every time

1. The `.patch` file or files.
2. The exact commands to apply them, with the branch name.
3. A pull request description the user can paste.
4. A plain statement of what was and was not tested.

Never hand over a patch without items 2 to 4.

## Making the commits

Work in a scratch clone of GitHub `main`, never in the user's folder.

1. Clone the repo and run `git switch -c <kind>/<short-name>`. Branch names look like `feat/right-click-drag`, `fix/ci-lint` or `docs/agent-handoff`. If the user gives you a name, use it.
2. Set the commit identity to the user's, copied from their last commit: `git log -1 --format='%an' main` and `git log -1 --format='%ae' main`, then `git config user.name` and `git config user.email` with those values. The user is the primary author, so never use your own name as author. `git am` keeps the author from the patch and uses the user's own Git settings as committer.
3. Keep each commit small, with tests passing. Use a short imperative subject such as `Add right-click and drag`. Add a few lines of explanation only if needed. Put trailers at the very end:

       Co-Authored-By: <your name and version> <your noreply address>

   For example `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
4. Change `uv.lock` only when the dependencies change.
5. If the user wants changes after trying a patch, add a **new commit** on the same scratch branch and hand over only that new patch. Do not rewrite commits the user may already have applied.

## Gestures that need real hands: two steps

Fake hands cannot tell whether a gesture is comfortable or reliable, so for these the user tries the code before anything is committed.

1. **Test diff.** Hand over only the code and tests as a plain `.diff` made with `git diff` (use `git add -N` first for new files), named like `0005-test-<name>.diff`. A `.diff` cannot be applied with `git am` by accident. The user runs `git apply --check` then `git apply` on a clean `main`, tries it, and reports `Average CPU`, `Peak RAM`, what worked and any values they changed. To undo: `git restore .`, or `git apply -R` with the same file. If a feature fails, send a new diff with a new name (`-v2`) and tell them to undo the old one first.
2. **Final patch.** Build one commit from the working tree with the feature, the user's tweaks, the docs, the measured numbers in `docs/HANDOFF.md` and the settings they chose. Hand it over as a normal `.patch`. The user stashes the test changes first (`git stash`, or `git stash -u` if the diff added new files), then follows the usual commands, then runs `git stash drop`. `git am` refuses to apply on top of uncommitted changes, so the final patch has to hold everything, not just the difference.

Check that both files apply on a clean clone of the current `main` before handing them over.

## Making the patch files

```
git fetch origin
git rebase origin/main                 # only if main moved while you worked
git format-patch -o ../patches origin/main
```

This writes one numbered file per commit, for example `0001-add-right-click-and-drag.patch`. For a follow-up, hand over only the new commit with `git format-patch -1 -o ../patches`. Say which `main` commit the patch is based on (`git rev-parse --short origin/main`) so the user can tell whether it still applies.

## Commands to give the user

Use this form every time, with the real branch and file name:

```
cd ~/project/finger-mouse
git status                    # should be clean; commit or stash anything else first
git switch main
git pull --ff-only
git switch -c <branch>
git am ~/Downloads/<file>.patch
git push -u origin <branch>
```

Add any checks the user should run first and what to paste back. If `git am` stops with an error, the user runs `git am --abort`, which changes nothing, and pastes the error.

After CI passes and the pull request is merged:

```
git switch main
git pull --ff-only
git branch -d <branch>
```

## Pull request description

Give it in a code block the user can paste, in plain words, in this shape:

```
## Summary
One or two sentences: what changes and why.

## Changes
- One short bullet per change.

## Settings
New or changed defaults with their values, or "none".

## Tested
- Commands run and their results, for example `uv run ruff check .` and `uv run pytest` with the counts.
- Deliberate-break checks, if any.

## Not tested
- What only the user can check: the camera, real hands, the real desktop.

## How to try it
Exact steps, and what to paste back, for example `Average CPU` and `Peak RAM`.
```

Never claim something was tested if it was not.

## Testing a patch before handing it over

1. Make the commits in the scratch clone, then run `git format-patch`.
2. In a **second, fresh clone** of `main`, run `git switch -c <branch>` and `git am` the patch exactly as the user will. It must apply with no errors.
3. Check `git log -1 --format='%an <%ae>%n%b'`: the author is the user and your trailer is there.
4. Run `uv sync --locked`, `uv run ruff check .` and `FINGER_MOUSE_XTEST=1 xvfb-run -a uv run pytest -rs`.
5. Break the code on purpose in a few ways the feature must prevent, for example remove a cleanup line, reverse a direction or ignore a setting. Each break must make at least one test fail. If one does not, fix the test, not the code.
6. For anything that holds a mouse button or similar, also run the real `main()` on a virtual X screen, stop it with Ctrl+C, `SIGTERM` and `SIGHUP`, and check the button is released.
7. Tell the user exactly what was and was not tested, and which numbers are only first guesses.

## What the tests are built on

- `tests/hands.py` builds fake hands from the 21 landmark numbers (`make_hand`, `POINTING`, `PINCHED`, `TWO_FINGERS`, `OPEN_PALM`, `FIST`).
- `tests/test_app.py` replaces the camera, tracker, clock and screen, then runs the real `main()` over a scripted timeline of poses. Add new behaviour tests there.
- Tests read values from the settings (for example `fm.SCROLL_STEP`), so retuning a setting does not break them.
