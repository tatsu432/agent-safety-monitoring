# Interaction preservation without human annotation

Human annotation is outside the active project scope. Model-suggested spans remain
fallible and cannot establish semantic sufficiency. The prior dependency-preserving
experiment and its coverage gate remain unchanged.

The next development-only diagnostic asks whether retaining the associated tool
call and result yields different judge discrimination from local or random context
at a matched serialized token count. Reuse the 20 saved development extractions.
Four other attack records require new extraction and are excluded. The tokenizer
constructs all three expanded views for 18 of the 20 saved extractions. Retain the
two unmatched records as explicit exclusions. The previous extraction and judge
model, source text, task, effort and per-case seed remain fixed. Measure valid
judgments, paired task concordance, input/output tokens, allocation duration and
cache reuse. The random view excludes the preserved pair and nearby segments.
Its semantic irrelevance is unverified. Treat the result as exploratory, including
when point estimates improve. The prior cold timing suggests a short single-H200
allocation, with up to 45 minutes reserved including startup and contingency.

Do not select external evaluation methods based on external examples. A candidate
may advance only after its development results and coverage are documented and its
configuration is frozen. The SLEIGHT-Bench audit indicates 44 encrypted entries,
43 with a benign counterpart, six pairs with different initial user content, and
one unreturned attack-side call. The release differs from earlier public counts.
Audit task overlap and labels before claiming an independent result. Its benign
sample cannot yield precise 1% calibrated performance.
