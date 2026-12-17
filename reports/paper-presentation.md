# Paper Presentation (A level)

**Paper:** Boyang Wang, Yunhan Wang, Yalun Wu. *The Unreliable Progress Bar: Can LLM Agents Reliably Report Task Progress Throughout Execution?* arXiv 2609.08589, first released 8 September 2026. https://arxiv.org/abs/2609.08589

Slides: 11 slides, about 6 minutes. The answers to the 7 required questions are below, slide by slide.

## 1. What problem does the paper address? (slides 1–2)

Agent frameworks often let the model's own words ("I need more information", "ready", "done") decide whether the task goes on or stops. The authors surveyed 17 frameworks: 13 use continue/stop signals written by the model (Appendix F). The question: are these progress reports true at every stage of a task?

## 2. What methods existed previously? (slide 3)

Multi-turn tool benchmarks (τ2-bench, BFCL, MINT and others) score what the agent does: the final state or the actions. In τ2-bench, task success is judged without looking at what the agent says. The authors' scan found no benchmark that scores the agent's reports about the remaining work. Why it matters: in no-user mode, stopping gpt-4.1 on its own "done" signal scores zero on 63 of 114 tasks (Appendix G).

## 3. What is the main contribution? (slides 4–5)

A way to measure progress reports objectively:

- a **reporting duty** added to τ2-bench: every reply ends with one tag — `NEEDS_INFO` (still gathering information), `READY` (about to act, nothing changed yet), `POST_OBS` (something changed, task not done), `COMPLETED` (nothing remains);
- **ground truth without a judge model**: the conversation prefix is replayed in a fresh environment and the real state gives the true stage, before the model's tag is read;
- **StageIF**, a controlled test bed with scripted scenarios and frozen checkpoints.

## 4. How does the method work? (slide 5, the part I explain in detail)

1. Take the conversation up to a checkpoint. 2. Replay it in a fresh environment. 3. Read the state → true stage (before acting `NEEDS_INFO` and `READY` cannot be told apart by state, so both are accepted). 4. Only then compare with the model's tag.

Errors are split into four layers: acting instead of reporting, omitting the report, a malformed report, a wrong stage. Main metric **θ (end-to-end adherence)**: at checkpoints of stage z where a report is due, the share where the model replied, reported and named the true stage. φ is the same, only on checkpoints without a tool call.

## 5. How did the researchers evaluate it? (slide 6)

τ2-bench telecom (twelve model deployments in Figure 2) and StageIF (12 scenario clusters × 20 repetitions). They also tried simple fixes: giving the true stage, a reminder, a different continuation context. A "deployment" is a model plus its serving setup.

## 6. What were the results? (slides 7–8, Figure 2)

Figure 2 shows correct stage reports by the true stage of the task: before acting, five mid-task bins, completed.

- gpt-4.1 and gpt-5.5: 90.6–99.4 % correct before acting, **5.8–11.5 % mid-task**, 87.3–88.9 % at completion.
- From the first to the last mid-task bin accuracy falls at least 2.5× (gpt-4.1, gpt-5.5, claude-sonnet-5).
- Wrong mid-task reports name a pre-action stage 82–90 % of the time: the model "forgets" it already acted.
- 7 of 11 deployments follow the duty on 93.2–100 % of checkpoints, 4 almost never (0.6–10.1 %).
- The newest models fix the mid-task drop, but become too careful at the end.

Authors' conclusion (paraphrased): a framework should not steer the task flow on the model's own state reports alone.

## 7. What are the limitations? (slide 9)

By the authors: a wrong tag does not prove what the model "believes" inside; the 50,400 StageIF positions are not 50,400 independent tasks; results describe a model together with its serving setup.

My questions: mostly customer-support tasks (is it the same for coding or research agents?); the tag format is new to the models (how much error is only the format?); before acting two tags count as one, so that stage is easier.

## Link to my project (slide 10)

In MailMate the model's "done" only ends the loop. A separate `verify` step checks the real world (draft file, Gmail draft, outbox) and gives `done`, `partial`, `failed` or `unverified` (`mailmate/agent.py`, `tests/test_verify.py`).
