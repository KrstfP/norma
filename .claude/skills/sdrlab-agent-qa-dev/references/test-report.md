# Test report

The outcome is `{test_artifacts}/test-report-<slug>/test-report-<slug>.md`, in French, where `<slug>` is the ticket or scope followed by the short commit. `{test_artifacts}` is `modules.tea.test_artifacts` from `resolve_config.py`. The sponsor decides from it whether to accept the story, and Amelia reproduces each anomaly from it, both without this conversation.

Keep the raw runner output beside the report and link to it. Take every figure from that output. Write a new report for each run instead of rewriting an old one.

## Contents

1. **Conclusion.** What is proven, what failed and what is not verified, in a few lines. Status is `Proposed`: the quality opinion belongs to Murat and acceptance to the sponsor.
2. **Run.** Commit (and uncommitted changes, if any), date in UTC, environment, hardware and software configuration, signal source and data, exact commands.
3. **Results.** One row per acceptance criterion: ID, test, expected result with its tolerance, measured result, status. Statuses are `réussi`, `échoué`, `bloqué` and `non exécuté`; the last two carry a reason. Keep criteria with no test in the table.
4. **Anomalies.** For each: an ID `<slug>-A1`, the criterion, steps to reproduce, expected and observed results, the evidence and the severity you propose.
5. **Limits.** What this run cannot prove: simulator instead of the SDR, checks left to the sponsor, and any lack of independence from the code's author. The author and the tester run on AI models that may share blind spots; say so when nothing else checked the result.

## Hand back

Give the conclusion, the report path and the next owner: Amelia for anomalies, Sofia for a disputed criterion, Murat for a disputed tolerance or a strategy gap, the sponsor for manual checks.
