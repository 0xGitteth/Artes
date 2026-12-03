// Diagnostic evidence only. Never used as a publication or training authority.
const OUTCOMES = new Set(['allowed', 'forbidden', 'review']);
const ACTION_OUTCOMES = new Map([
  ['approveAsIs', 'allowed'], ['approveWithTaxonomyCorrection', 'allowed'],
  ['approve', 'allowed'], ['rejectForbidden', 'forbidden'], ['reject', 'forbidden'],
]);

export const buildModerationDecisionEvidence = ({ aiResult = {}, uploadData = {}, reviewData = {}, finalOutcome, moderatorDecision } = {}) => {
  const sources = [
    ['ai_result', aiResult?.outcome],
    ['upload_snapshot', uploadData?.outcome],
    ['review_ai_summary', reviewData?.aiSummary?.outcome],
  ].filter(([, outcome]) => OUTCOMES.has(outcome));
  const distinct = new Set(sources.map(([, outcome]) => outcome));
  // Do not guess when historical evidence is missing or contradictory.
  const source = distinct.size > 1 ? 'conflicting' : sources[0]?.[0] || 'missing';
  const originalOutcome = distinct.size === 1 ? sources[0][1] : null;
  const action = moderatorDecision?.action;
  const humanOutcome = ACTION_OUTCOMES.get(action) === finalOutcome ? finalOutcome : null;
  const taxonomyCorrection = action === 'approveWithTaxonomyCorrection' && humanOutcome === 'allowed';
  return { version: 1, source, originalOutcome, humanOutcome, taxonomyCorrection };
};

export const summarizeModerationDecisionEvidence = (examples = []) => {
  const summary = {
    totalRecords: 0, excludedNonUpload: 0, excludedUnresolved: 0, excludedNonHuman: 0,
    legacyUnverified: 0, conflictingEvidence: 0, missingOriginalOutcome: 0,
    inconsistentEvidence: 0, comparable: 0, correctAllowed: 0, correctForbidden: 0,
    wrongfulRejection: 0, wrongfulAllowance: 0, reviewAllowed: 0, reviewForbidden: 0,
    taxonomyCorrections: 0,
  };
  for (const raw of examples) {
    const row = raw?.data && typeof raw.data === 'object' ? raw.data : raw;
    summary.totalRecords++;
    // Only explicit upload cases or legacy records with an upload link count.
    if (!(row?.caseType === 'upload' || (!row?.caseType && row?.uploadId))) {
      summary.excludedNonUpload++; continue;
    }
    if (row.learningStatus !== 'resolved') { summary.excludedUnresolved++; continue; }
    const expected = ACTION_OUTCOMES.get(row.moderatorDecision?.action);
    if (!expected || expected !== row.finalOutcome || row.source === 'userModerationAction') {
      summary.excludedNonHuman++; continue;
    }
    const evidence = row.decisionEvidence;
    // Old aiSnapshot.outcome may contain the moderator's final decision.
    // It must not be used as evidence of the original classifier result.
    if (evidence?.version !== 1) { summary.legacyUnverified++; continue; }
    if (evidence.humanOutcome !== expected) { summary.inconsistentEvidence++; continue; }
    if (evidence.taxonomyCorrection === true && row.moderatorDecision.action === 'approveWithTaxonomyCorrection') summary.taxonomyCorrections++;
    if (evidence.source === 'conflicting') { summary.conflictingEvidence++; continue; }
    if (evidence.source === 'missing' || !OUTCOMES.has(evidence.originalOutcome)) {
      summary.missingOriginalOutcome++; continue;
    }
    if (!['ai_result', 'upload_snapshot', 'review_ai_summary'].includes(evidence.source)) {
      summary.inconsistentEvidence++; continue;
    }
    summary.comparable++;
    const original = evidence.originalOutcome;
    if (original === 'review') summary[expected === 'allowed' ? 'reviewAllowed' : 'reviewForbidden']++;
    else if (original === expected) summary[expected === 'allowed' ? 'correctAllowed' : 'correctForbidden']++;
    else summary[expected === 'allowed' ? 'wrongfulRejection' : 'wrongfulAllowance']++;
  }
  return summary;
};
