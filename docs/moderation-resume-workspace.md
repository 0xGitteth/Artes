# Resume October moderation work

Run the read-only workspace inventory from the original Codespace before new inference or training. It checks known legacy paths and grouped paths from the October organizer. It reports only file presence and fixed numeric fields from existing aggregate reports. It does not read media or individual score caches, execute the old Python environment, modify files, or query model APIs.

```bash
cd /workspaces/Artes
git fetch origin chatgpt/moderation-integration-december
git show FETCH_HEAD:vision-service/audit_moderation_workspace.py | python3 -B -
```

Share the terminal JSON only. Missing files mean missing at the known locations, not necessarily deleted. Existing report values are unverified historical results; file presence does not establish label provenance, current training eligibility, model compatibility or release readiness. Do not start new training until the actual existing artifacts and remaining gaps are known.

Model investigation (3 December): NVIDIA's Nemotron 3.5 Content Safety model card confirms multimodal custom-policy support, but OpenMDW 1.1 and Gemma terms apply and 4B inference costs must be measured. Qwen3.5-0.8B is Apache-2.0 and intended for prototyping/task-specific fine-tuning, not established Artes safety performance. Both are research candidates only. Compare against already retained local baselines first.
- https://huggingface.co/nvidia/Nemotron-3.5-Content-Safety
- https://huggingface.co/Qwen/Qwen3.5-0.8B
