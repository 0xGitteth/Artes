# Moderation integration, 3 December 2026

Priority 1: reliable policy enforcement for allowed photography and prohibited content, with an ongoing supervised learning cycle. No unverified user report or research score grants automatic publication or rejection. Keep model versioning, independent holdouts, rights-approved data, cost controls and rollback.

## Reconciliation

Original branch heads preserved as merge parents: shadow 207853b8573a9183b6f6021ef053a252877a11f3, foundation a85f4ec653205c7a5d8abdf0aa91c0f4bd812533, main 94ff31ab4c3fd30c92048f664c82fc5fc2394d1b. The foundation's three missing commits are restored, including reviewed benchmark tooling and the offline research trainer. The production licence from main is retained. The competing vision-service app implementation is intentionally not exposed as a second serving path; research and serving artifacts remain separate. Existing shadow detector runtime and dependencies retained; offline dependencies are already in requirements-training.txt. The source regression assertion follows the foundation's bounded review-expression check. Both benchmark scripts are available and CI explicitly discovers the nested Python research tests.

## Release blockers

- Run CI on this exact integrated head, then independent source review. No claims of passed tests until results exist.
- Reconcile remaining behavior against policy #378 and lifecycle #380. Measure real production review reasons with a separately approved read-only aggregate audit.
- Reassess currently available models and benchmark on the same authorized development set, with untouched group-disjoint holdout before release.
- Check the private October artifacts in the existing Codespace; do not assume public repository contains photos or trained weights.
- Verify correction provenance, training eligibility, model/dataset lineage, scheduled or triggered retraining with bounded cost, release gates, shadow evaluation, deployment and rollback. Never auto-promote a candidate just because training completes.
- No production configuration changes, external image uploads, paid API calls or model downloads authorized by this merge.
