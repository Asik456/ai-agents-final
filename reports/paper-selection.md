# Research Paper Selection — Semester Week 14 (A level)

## Title

The Unreliable Progress Bar: Can LLM Agents Reliably Report Task Progress Throughout Execution?

## Authors

Boyang Wang, Yunhan Wang, Yalun Wu

## Original Public Release Date

8 September 2026 (arXiv v1)

## Paper Link

https://arxiv.org/abs/2609.08589

## Relevance and Technical Contribution

Many agent frameworks let the model itself say "I need more info" or "I am done", and the code uses this to decide whether to continue or stop. The paper checks if these reports are true.

They add a rule to τ2-bench (a customer support benchmark with tools): every reply to the customer must end with one tag: NEEDS_INFO, READY, POST_OBS or COMPLETED. The correct tag is not judged by another model. They replay the conversation in a clean environment and read the real state. They also build StageIF, a small testbed with scripted scenarios and frozen checkpoints.

Main finding: models are good at reporting progress before they act and after they finish, but bad in the middle. For example gpt-4.1 and gpt-5.5 are correct on 90.6–99.4% of checkpoints before acting, but only 5.8–11.5% mid-task. When they are wrong mid-task, in 82–90% of cases they report a state from before the action, so they "forget" that they already did something.

Why I chose it: my agent MailMate also stops when the model says it is done. This paper shows why the code should check the real result (for example, that the draft file really exists) instead of trusting the model's words. I want to use this idea in week 15 (output verification).

## Figure, Algorithm, or Experiment to Explain

Figure 2: correct progress reports for twelve models, split by the true stage of the task (before acting, five points in the middle, completed). Most lines go down in the middle and come back up at the end. I will explain how the "true stage" is computed by replaying the environment, and the four kinds of failure they count: acting instead of reporting, no report, broken report format, wrong value.
