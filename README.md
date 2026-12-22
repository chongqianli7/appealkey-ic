# AppealKey

[Studionet contract](https://explorer-studio.genlayer.com/address/0xb0E36dF2aB5FAC5c623b66aA0e3C3e1136e75701) · [Python source](contract.py) · [Signed cases and receipts](evidence.json)

A candidate challenges a reading question because two different answers follow from the passage. Correcting only that person's score would leave other affected candidates with inconsistent grades. AppealKey applies one interpretation to every member of a countersigned batch. A publisher can propose the record but cannot choose the corrected answer or grant credit.

The fixed question is **Which single statement necessarily follows from the passage?** This limits the task to affirmative textual entailment. Opinion questions, outside knowledge, negative stems and selection of the most persuasive argument are outside this rubric.

## Two public cases

Each participant earned six points on nine other items. The disputed question carries one point and the passing threshold is 70%. Both participants confirm the source text, all alternatives, original answer, response roster and other scores before adjudication. Confirmation acknowledges the inputs, not the correctness of the original answer.

| Case | Original key | Accepted alternatives | A respondent | B respondent |
| --- | --- | --- | --- | --- |
| [Archive](https://explorer-studio.genlayer.com/transactions/0x597d6d1ff645ac40d1640b1de25e695167c4b15b608503965ea5bc715f9a32ab) | A | A and B | 7 → 7 | 6 → 7 |
| [Ferry](https://explorer-studio.genlayer.com/transactions/0x1313f57ae48f0e84c0444f6dfe588a92ad3275355879664b5bf9947d07db0cde) | A | B only | 7 → 6 | 6 → 7 |

Archive explicitly mentions free admission and an advance reservation requirement. Two distinct statements follow from the text. The second participant [claimed a passing credit](https://explorer-studio.genlayer.com/transactions/0xfccb701a2aa9a8ad4a3f790c824c59da3b8639ea3c2c60f974e9d0ba9dbc14e5). In Ferry the weekend option contradicts the stated schedule. Correcting the key changes both candidates' eligibility. These examples use synthetic statements and public development addresses.

## Consensus boundary

Each validator independently evaluates every option using only the passage and alternatives. The prompt omits the old key, student choices, addresses, grades and threshold. Those fields are still visible to blockchain observers. The model cannot send a grade, award credit or choose a payment.

| Interpretation | Consensus value | Consequence |
| --- | --- | --- |
| SUPPORTED | YES | The statement necessarily follows. |
| REFUTED or UNSTATED | NO | Neither can earn a point under the positive stem. |
| AMBIGUOUS | HOLD | Competing readings could change a grade. Freeze all credit. |

Nodes can disagree on whether an unsupported assertion is contradicted or simply missing. They must agree on the entire normalized credit vector. Even when the final pass count would coincide, changing an eligible option is a material disagreement. Invalid results and failed consensus leave the case READY. An agreed HOLD results in REVIEW and no claims.

A single supported option yields UPHELD or CORRECTED. Several yield MULTIPLE, which accepts any supported choice. With none, VOID removes the disputed point from both numerator and denominator. The pass test is integer comparison of 100 × points against threshold × total. A correction can lower a provisional grade. No provisional result can be claimed.

## Integrating a case

Deploy the single Python file without constructor arguments on Stable Studionet (61999). [evidence.json](evidence.json) contains complete positional arguments. All public methods return strings. The case key is the lowercase publishing address followed by a slash and the case-sensitive reference.

1. Call `open_case(ref, passage, options_json, original, other_items, threshold, roster_json)`. Use a unique 1–32 character ASCII alphanumeric reference, a 30–1,400 character passage, three to five short alternatives, 1–999 other items and an integer threshold of 1–100. Option indices are zero-based. Pass the options and roster as JSON strings.
2. Each roster row is `[address, chosen_index, other_points]`. Include two to eight distinct nonzero addresses separate from the publisher. Each address checks `appeal(key)`, then calls `confirm(key, true)` once. Any refusal permanently marks the case DISPUTED. An absent signature blocks adjudication.
3. Once READY, anyone can call `decide(key)`. A successful decision is terminal. Inspect `appeal(key)` for the normalized mask, accepted options, original marks and final results.
4. A passing participant calls `claim(key)` once. Read `credit(key, member)` for the bound record. Missing records return an empty string. A credit is an on-chain statement for this case only.

## Verification and limits

Use Node.js 24 and Python 3.12. Run `npm ci` and `npm test`. The local host double exercises both equivalent and materially different validator outputs, malformed verdicts, all grading modes, exact thresholds, refusals and claim replay. Check the source with `genvm-lint check contract.py` using genvm-linter 0.11.0.

`npm run verify` makes read-only calls to compare deployed source bytes, finalized transactions, signatures by address, encoded arguments and stored results. It independently recomputes grades from the signed roster and the consensus mask. It depends on the hosted network retaining those transactions.

The contract cannot prove that the publisher included a whole class, that addresses represent distinct people or that the agreed passage is accurate. Coordinated input manipulation and correlated model errors remain possible. Participants must review the exact record. A disputed or ambiguous record requires a fresh case for any revision. All calldata and grades are public. Use public practice material and synthetic profiles. No identity, accreditation or exam secrecy is provided.
