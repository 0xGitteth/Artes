# Moderation decision evidence

3 December 2026. A defect in the old example builder means the original automated outcome and the final moderator decision are not reliably separated in historical snapshots. The call site passes the final moderator outcome as policyDecisionOutcome. Old mismatch analytics also conflates review routing with taxonomy disagreement.

The additive versioned decisionEvidence field records the original outcome from existing automated evidence and a consistent human outcome separately. Missing or conflicting source evidence is unverified. The aggregate in the existing read-only learning audit distinguishes review followed by approval/rejection, actual decision disagreements, and taxonomy corrections. Old fields are retained for existing readers. No automated moderation or training authority changes.

The audit counts records rather than unique images or all uploads; moderator-reviewed records are a selected sample, and historical records without verified evidence remain unknown. Do not interpret these counts as production false-positive/negative rates or reuse old final-decision snapshots to reconstruct classifier decisions. A separate bounded historical reconstruction and full upload-cohort measurement remain necessary. No production query is performed by this change.

CI uses synthetic metadata only. Real moderation accuracy still requires authorized, independent evaluation.
