# Postfiatd TxQ admission and fee-escalation assessment (gap-closed revision)

Pinned postfiatorg/postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
[source]/[modelled] labels on every claim. This revision audits the
prior TxQ fee-escalation coverage against admission, queue-full,
displacement, retry/escalation, sequence-ordering and
manifest-tamper cases, and fills every gap in one pack.

## Gap audit

| Required coverage | Prior pack | This revision |
|---|---|---|
| Admission below capacity | partial | case=admit in harness log |
| Queue-full rejection | missing | case=queue-full |
| Higher-fee displacement | missing | case=displace |
| Per-account cap | missing | case=per-account-cap |
| Same-account sequence order | missing | case=sequence-order |
| Retry fee escalation | partial | case=retry-low-fee, case=retry-escalated |
| Manifest tamper abort | missing | case=manifest-tamper + CI step order |

## Inventory [source]

| Element | Evidence |
|---|---|
| retrySequencePercent = 25 | https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/app/misc/TxQ.h#L97 |
| minimumTxnInLedger = 32, targetTxnInLedger = 256 | https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/app/misc/TxQ.h#L103-L109 |
| maximumTxnPerAccount = 10 | https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/app/misc/TxQ.h#L148 |
| Fee-level ordering descending, then sequence | https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/app/misc/TxQ.h#L637-L658 |
| Escalated series fee level computation | https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/app/misc/detail/TxQ.cpp#L234 |
| canBeHeld admission check | https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/app/misc/detail/TxQ.cpp#L384 |
| Retry displacement requires fee above required retry level | https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/src/xrpld/app/misc/detail/TxQ.cpp#L910-L913 |

## Harness [modelled]

Capacity scaled to 4 for legibility; per-account cap uses the
source value 10. Cases: admit, queue-full, displacement,
per-account-cap, sequence-order, retry-low-fee, retry-escalated,
manifest-tamper (digest mismatch aborts before regeneration),
manifest-valid. Full SHA-256 digests printed for the tamper case.

## Findings

1. **MEDIUM** [source] Fee-level ordering means queue admission
   under load is a fee auction: low-fee transactions can be
   displaced indefinitely during congestion (TxQ.h#L637-L658,
   TxQ.cpp#L910-L913).
2. **MEDIUM** [modelled] Per-account cap 10 bounds single-account
   queue flooding but not multi-account Sybil flooding; admission
   fairness depends on fee level alone.
3. **LOW** [source] retrySequencePercent=25 ties retry eligibility
   to ledger progress; slow consensus delays retries
   (TxQ.h#L97).

Remediation: monitor queue depth and displacement rate per fee
band, alert on sustained queue-full rejection, publish fee-level
guidance for clients.

Claim index: inventory→permalinks above, gap audit→table above,
cases→evidence/harness.log, digests→evidence/SHA256SUMS verified
in CI before regeneration; tamper abort→case=manifest-tamper log
line plus ci.yml step order.
