# Laya Systemone

## Serving and held-out evaluation

Converge the serving role on a target and verify that Laya is healthy.

Run held-out evaluation through the scheduler, one target at a time. Its job
time limit must equal `laya_systemone_heldout_total_budget_seconds` (540 seconds
by default); task timeouts guard individual Ansible steps and do not bound the
whole component. The normal automation flow must supply inventory and required
secret inputs before scoring.

## Fine-tuning

Fine-tuning is an opt-in, two-run workflow. Converge the role normally first so
the Laya virtual environment, service unit, and pinned `laya-train` command are
installed. Run dispatch and collect against the same target, one target at a
time, by setting `laya_systemone_finetune_enabled=true` and selecting
`laya_systemone_finetune_action=dispatch` or `collect`.

Dispatch verifies the data and pinned base, stages the output directory, stops
Laya and a configured GPU peer when that peer was active, and starts the
`laya-finetune.service` transient unit with `systemd-run --no-block`. Training
output goes to the system journal. The Ansible run does not wait for training.
The role persists the peer state beside the staging data. Configure the
scheduler to run collect every 15 minutes so the peer is restored within about
15 minutes of training ending.

Collect is idempotent and returns successfully while the job is still running.
It validates and promotes a successful checkpoint, restores Laya and only the
peer recorded as active by dispatch, runs bounded health checks, and reports a
sanitized failure class.

Dispatch caps each dataset transfer at 30 seconds and the first-time pinned
base fetch at 420 seconds. The pinned base model is 843 MB; at 100 Mbit/s its
wire-time lower bound is about 70 seconds, while 25 Mbit/s is about 4.5 minutes,
before protocol overhead. A fetch slower than the cap fails dispatch and can be
retried later. Collect allows up to four minutes for each health check, keeping
both sequential waits under eight minutes.
