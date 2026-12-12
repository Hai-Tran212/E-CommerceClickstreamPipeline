# Two reproduced failure investigations

Both cases below were deliberately injected on December 12, 2026 in a fresh
checkout using synthetic data and isolated state. They are lab experiments, not
production incidents. The [machine-readable handoff evidence](phase6_validation.json)
contains the actual failed controls and verified recovery results. The trusted
main fixture publication remained five accepted lines/value 40 throughout.

## Incident 1 — Complete API snapshot rejected by an incorrect expectation

**Reproduction input / run:** `blocked-arrival-demo` in the separate
`phase5-report-demo` environment. Its expectation deliberately says four articles;
the frozen [catalog fixture](../tests/fixtures/phase1/articles.csv) has three.
The real database and HTTP API complete acquisition before the input gate runs.

**Expected result:** stop dependent processing if actual arrivals disagree with
independent expectations; retain the previous trusted publication.

**Observed symptom:** task `input_gate` fails with
`Incomplete articles: observed 3; expected 4`. Silver, Gold and publication remain
blocked. There is no workflow completion for the failed run.

**Hypothesis A:** transport paging stopped early, so a fourth article is missing.

**Hypothesis B:** the configured expectation disagrees with the actual immutable
fixture snapshot.

**Smallest distinguishing check:** compare the completed HTTP window and frozen
catalog with the independent count. The API health reports three articles and
the expected snapshot checksum; the acquisition window is completed and contains
three records. The registered fixture itself also has three. This rules out an
unreceived fourth fixture record and establishes the deliberately wrong count.

**Established cause:** an incorrect arrival oracle, not a failed transport or
missing required catalog page. A valid HTTP response alone would not establish
business completeness; here the snapshot and fixture supply the extra evidence.

**Fix:** use the justified three-article expectation in a new run identity,
`arrival-recovered`. The recovery keeps its own environment/checkpoint, includes
the already completed October 28 transaction window and acquires October 29.
It does not edit the failed run's bound settings or delete its evidence.

**Actual recovery:** the complete workflow publishes five accepted lines/value
40, with the same accepted event identities and values as the trusted fixture.
The failed attempt's copied trusted pointer was unchanged during failure. The
main `lab` publication and completion checksums remain unchanged after recovery.

**Prevention:** expected counts/versions plus completed-window and checksum checks
at [input_gate](../src/orchestration/gates.py); immutable settings/run identity in
[start_attempt](../src/ingestion/bronze.py). The independent expectation must be
maintained from evidence; changing it only to silence an error defeats the gate.

**Remaining limit:** a count can miss a changed identity/payload. The project also
uses snapshot checksums and downstream event/payload reconciliation. This test
establishes bounded fixture behavior, not upstream production completeness.

## Incident 2 — An inner product join drops a valid sale

**Reproduction input / run:** the same published five-line/value-40 fixture and
its pinned Silver release. In a separate Gold output directory, the verifier
replaces the builder with an actual inner join to known article IDs. Application
source code and the trusted publication are not changed.

**Expected result:** preserve all accepted Silver identities and exact value, even
when descriptive article context is missing.

**Observed symptom:** the candidate Gold has four rows/value 33. Reconciliation
reports one missing ID and a value difference of 7, saves a FAILED audit, and
refuses the release completion.

**Hypothesis A:** a date-window mismatch excludes the October 3 sale.

**Hypothesis B:** the inner article join removes the accepted reference `0999`
because that article is absent from the selected catalog.

**Smallest distinguishing check:** inspect the missing ID
`e11f44a9139ae56ad460fc8b5a2b5ee00a5c2401800c629d6012a8d144a7582b`.
It is source row 3, dated October 3, with article `0999` and value 7. Another
October 3 event, row 5/ID
`91e569169778394fe744bd54e40cefce3a2d475f41a567b44e66feddacf39594`,
survives the same candidate join. The loss follows article coverage, not the date.

**Established cause:** the actual inner join drops a valid missing-lookup sale.
`DISTINCT` or an adjusted expected total would not restore it.

**Fix:** remove the injected mutation and use the existing unique-lookup left
join with the real Unknown article member (`article_key=-1`). Retry the same
unchanged Gold run. Its failed attempt is retained; recovery writes attempt 2.

**Actual recovery:** attempt 2 publishes five rows/value 40, with accepted IDs and
per-event values equal to the baseline. The absent article's original ID is
retained and its value 7 survives. The original trusted publication and completion
are still readable and their checksums are unchanged.

**Prevention:** [per-join conservation](../src/gold/model.py),
[ID/payload/count/exact-value reconciliation](../src/gold/controls.py),
and existing [Gold regression tests](../tests/phase3/test_pipeline.py).
The verifier checks both the failed absence of a completion and real recovered
data, rather than treating an exception message as sufficient evidence.

**Remaining limit:** these are unchanged lookup snapshots and a complete-star
rebuild. Late lookup repair is separately exercised by the Phase 3 gate; no
historical SCD behavior is inferred from static source snapshots.

## Reproduce and explain

Follow [the isolated handoff steps](handoff.md#5-inspect-record-lineage-and-two-recovered-failures).
The [verifier](../scripts/phase6/verify_handoff.py) preserves the failed artifacts,
runs both real recoveries and asserts accepted identities/values and trusted
state. Choose a fresh checkout/project for an independent repeat.

For an interview, explain the symptom, two hypotheses, distinguishing check,
cause, justified fix, and recovery evidence. Label the injected fault explicitly.
Avoid presenting the earlier Phase 3 workbook's loss of 15 from value 60 as this
handoff's loss of 7 from value 40: they are different fixtures.
