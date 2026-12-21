# Alignment entries

One file per change that other roles rely on, named
`<yyyy-mm-dd>-<task-id>.md` and created from `_template.md`.
The procedure for agents is in `docs/agents/alignment.md`.

- `status: open` — still to be handled
- `status: resolved` — follow-up done, with a short resolution

## Lifecycle

1. **Created** by the task that makes the change, in its own merge request,
   with `status: open`. The MR has an `## Alignment impact` section that links
   the entry and, in CI, the `alignment-needed` label.
2. **Reviewed** by designer once the MR is merged: the specs in `docs/design/`
   are updated, one box per follow-up action is written under "Follow-up
   actions", and `decision-needed: yes` is set when the user must decide.
   When nobody has anything to adapt, designer resolves the entry.
3. **Ticked** box by box: each task that does an action ticks its box
   (`- [x]`) in the same MR as the work. Boxes for `user` and boxes that say
   `none` are ticked by the user.
4. **Resolved** by the MR that ticks the last box: `status: resolved` and one
   or two lines under "Resolution". When two MRs tick the last two boxes at
   the same time, the CI resolves it in an MR of its own
   (`ci/alignment-resolve.sh`).

In a local session the main session runs the whole lifecycle. In CI the
user starts the designer review and the follow-up tasks: an issue per box,
or `python3 scripts/alignment.py audit --apply` for one `request` issue per
box that no open issue covers.

## Where they stand

- `python3 scripts/alignment.py audit`: every unticked box and whether a task
  covers it
- `python3 scripts/dispatch.py`: the entries to resolve and the boxes nobody
  will do
- `grep -l "^status: open" docs/alignment/*.md`: the open entries
