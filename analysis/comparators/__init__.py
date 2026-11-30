"""Published broadcast-DCF models, implemented to compare with the unified closed-form model
(work package A of `docs/prompts/MODEL_IMPROVEMENTS_PROMPT.md`, registration `prereg-UCMP`).

One module per comparator. Each module has two layers:

* the model **as published**, with the paper's own inputs, used only to reproduce a published
  number (`reproduce()`), and
* `loss(n, f, tf_s, acc)` — the model **adapted** to our scenario: one collision domain of N
  stations, broadcast with no retry, a constant window, our PHY constants and airtime. Every
  adaptation is listed in `ADAPTATIONS` with its reason; nothing is tuned.

`capacity(loss_fn, f, tf_s, eps, acc)` in `common` turns any loss into a capacity by the same
crossing rule as the unified model: the real N at which the loss equals ε.
"""
