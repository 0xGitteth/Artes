import test from 'node:test';
import assert from 'node:assert/strict';
import { buildCommonModerationExample } from '../moderationExampleBuilder.js';
import { summarizeModerationLearningCandidates } from '../moderationLearningAudit.js';
import { buildModerationDecisionEvidence, summarizeModerationDecisionEvidence } from '../moderationDecisionEvidence.js';

const make = (original, final, extra = {}) => buildCommonModerationExample({
  source: 'moderatorDecide', uploadId: 'private-upload', uploaderUid: 'private-user',
  aiResult: { outcome: original }, policyDecisionOutcome: final,
  decision: final === 'allowed' ? 'approved' : 'rejected',
  moderatorDecision: { action: final === 'allowed' ? 'approveAsIs' : 'rejectForbidden' },
  ...extra,
});

test('recorded original AI review is distinct from human approval even when legacy snapshot is overwritten', () => {
  const row = make('review', 'allowed');
  assert.equal(row.aiSnapshot.outcome, 'allowed');
  assert.deepEqual(row.decisionEvidence, { version: 1, source: 'ai_result', originalOutcome: 'review', humanOutcome: 'allowed', taxonomyCorrection: false });
});

test('conflicting source outcomes are unknown; final policy decision never fills a missing AI outcome', () => {
  const conflict = make('review', 'allowed', { uploadData: { outcome: 'forbidden' } });
  assert.equal(conflict.decisionEvidence.source, 'conflicting');
  assert.equal(conflict.decisionEvidence.originalOutcome, null);
  const missing = make(null, 'forbidden');
  assert.equal(missing.decisionEvidence.source, 'missing');
  assert.equal(missing.decisionEvidence.originalOutcome, null);
  assert.equal(buildModerationDecisionEvidence({ reviewData: { aiSummary: { outcome: 'review' } } }).originalOutcome, 'review');
});

test('aggregate distinguishes false rejection, false allowance, review routing and taxonomy corrections', () => {
  const rows = [
    make('forbidden', 'allowed'), make('allowed', 'forbidden'),
    make('review', 'allowed'), make('review', 'forbidden'),
    make('allowed', 'allowed'), make('forbidden', 'forbidden'),
    make('allowed', 'allowed', { moderatorDecision: { action: 'approveWithTaxonomyCorrection' } }),
  ];
  const report = summarizeModerationLearningCandidates(rows).decisionEvidence;
  assert.equal(report.comparable, 7);
  assert.equal(report.wrongfulRejection, 1);
  assert.equal(report.wrongfulAllowance, 1);
  assert.equal(report.reviewAllowed, 1);
  assert.equal(report.reviewForbidden, 1);
  assert.equal(report.correctAllowed, 2);
  assert.equal(report.correctForbidden, 1);
  assert.equal(report.taxonomyCorrections, 1);
  assert.doesNotMatch(JSON.stringify(report), /private-upload|private-user/);
});

test('legacy, contradictory, unresolved, report and uploader-correction records do not become verified decisions', () => {
  const old = make('review', 'allowed');
  delete old.decisionEvidence;
  const rows = [
    old, make(null, 'allowed'), make('review', 'allowed', { uploadData: { outcome: 'forbidden' } }),
    { ...make('allowed', 'allowed'), caseType: 'report' },
    { ...make('allowed', 'allowed'), learningStatus: 'active' },
    { ...make('allowed', 'allowed'), source: 'userModerationAction' },
    { ...make('allowed', 'allowed'), moderatorDecision: { action: 'acceptCorrection' }, finalOutcome: 'correction_accepted' },
    { ...make('allowed', 'allowed'), decisionEvidence: { version: 1, source: 'ai_result', originalOutcome: 'allowed', humanOutcome: 'forbidden' } },
  ];
  const report = summarizeModerationDecisionEvidence(rows);
  assert.equal(report.comparable, 0);
  assert.equal(report.legacyUnverified, 1);
  assert.equal(report.missingOriginalOutcome, 1);
  assert.equal(report.conflictingEvidence, 1);
  assert.equal(report.excludedNonUpload, 1);
  assert.equal(report.excludedUnresolved, 1);
  assert.equal(report.excludedNonHuman, 2);
  assert.equal(report.inconsistentEvidence, 1);
});
