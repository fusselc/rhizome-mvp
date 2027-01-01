# Prior art and theoretical challenge

Independent challenger group, Genesis Phase 1C. Written before any challenger code.

## How the references were checked

Each reference below was looked up in a bibliographic index (SciSpace, DBLP, an author's page) and
its record and abstract were retrieved. **Full texts were not read.** Every statement attributed
to a paper is limited to what its title and abstract support. Where a statement goes further, it
is marked *(background)* and rests on general knowledge, not on a check made here. Two records
need care:

- Doyle's TMS record is the 1987 reprint. The original is from 1979 *(background)*.
- Chow (1970) was confirmed only second-hand, through Herbei and Wegkamp's abstract.

This was a targeted review, not a systematic one: no database protocol, no screening log. It can
show that an idea is old. It cannot show that an idea is new, and it claims no novelty for anyone.

## The problem, restated without Rhizome's vocabulary

A Genesis law is a finite hypothesis class `H` (about 7,000 parameter settings for one input,
5,000 for two), a list of observations, and a bound `K = 2` on how many observations may be wrong.
For a rule `h` let `m(h)` be the number of observations `h` misses. Then

- the admissible set is `V = {h : m(h) <= K}`,
- a record is contradictory, consistent or undetermined when all, none or some of `V` miss it,
- a claim is tainted when, for some law it rests on, every rule in `V` misses at least one of its
  records from that law; sound when no rule in any law does; indeterminate otherwise,
- a law is determined when all of `V` are the same function.

This is a **k-version space**: "hypotheses consistent with all but k instances"
([Smirnov, Nalbantov and Nikolaev 2010][kvs]). The same object is the solution set of bounded-error
estimation with a bounded number of outliers ([Jaulin et al. 2002][omne];
[Sliwka, Jaulin and Ceberio 2011][sliwka]), the q-intersection of constraint-based estimation
([Carbonnel, Trombettoni and Vismara 2014][qint]) and the set of "all the instances of a parametric
model that can explain at least q observations within a given tolerance"
([Neveu, de La Gorce and Trombettoni 2015][neveu]). In database terms it is
`GROUP BY rule HAVING COUNT(miss) <= K`.

So the task itself is established. What is left to claim is *how* it is computed.

## Three propositions that frame the challenge

These are elementary. They are stated because the experiments are built on them.

**P1. Miss counts are a sufficient and self-maintainable state.** Every label above is a function
of `V` and of which rules in `V` miss which records, and `V` is a function of the counts `m`.
Inserting a record adds its 0/1 miss vector to `m`; withdrawing it subtracts the same vector. The
subtraction is exact whatever the order of events. So a system that keeps the counts and the live
records needs no dependency history to undo a record.
*Consequence:* a reversible ledger can only win on constant factors, or on a task whose state is
not a count. Counting-based view maintenance is standard ([Gupta, Mumick and Subrahmanian
1993][gms]; [Mohania and Kambayashi 2000][selfm]).

**P2. A conflict bound is a substitute for evaluating a record, not an addition to it.** Let `S` be
a set of records and `c(S)` any lower bound on the faults in `S` obtained by comparing records with
each other. Then `c(S) <= min over h of m_S(h)`. If every rule has been evaluated on `S`, pruning
with the true counts removes every rule that pruning with `c(S)` removes. The bound carries
information only about records whose values have been *read* but not yet *evaluated against the
rules*. It can therefore pay only when evaluation is expensive relative to reading.
*Consequence:* when evaluating one record against all rules costs one bitmap operation, the saving
should vanish.

**P3. Partial-proof certificates survive insertion and do not survive withdrawal.** Let
`U = {h : m_S(h) <= K}` for a set `S` of records already read. `V` is contained in `U` whatever the
unread records say, so "all of `U` agree" proves the label. Adding records only shrinks `V`, so the
certificate stays valid. Withdrawing a record of `S` can enlarge `U`, and the certificate then
proves nothing. Example: readings 5, 5, 5, 9 at one input with `K = 2`. Every admissible rule
passes through 5 (it misses one record; a rule through 9 misses three), so the record 9 is
contradictory. Withdraw one 5 and a rule through 9 misses only two: the record 9 is now
undetermined.
*Consequence:* partial proof and evidence withdrawal interact. A verdict cached from a partial
proof must be tied to the counts that support it. Neither historical group tested this.

## Technique by technique

| Rhizome mechanism | Established counterpart | Relation |
|---|---|---|
| Hypothesis bounds kept while evidence is unread (Group A) | Certain answers over incomplete databases; anytime algorithms; online aggregation | Same semantics: report what holds in every completion |
| Scheduling checks to settle queries early (Group A) | Stochastic Boolean function evaluation; query by committee; adaptive query processing | Same optimisation problem, with known limits on what adaptivity can gain |
| Conflict bound from replicated inputs (Group B) | Fault-tolerant interval sensors; cardinality lower bounds in constraint propagation | Same bound |
| Reversible evidence ledger (Group B) | Truth maintenance; counting view maintenance | Lazy view maintenance with stored reasons; for a count, a decrement replaces it |
| Plural commitment and abstention | Selective classification; possible/certain answers | Reject option with the strictest threshold |
| Evidence graph and path search | Transitive closure; why-provenance | Reachability; edge weights play no role in the answer |
| One bit per rule | Bitmap and bit-sliced indexes | Same data structure; also already in this repository (see below) |

### Constraint propagation
Mackworth ([1977][mack], *Artificial Intelligence* 8(1):99–118) is the standard source for
consistency in constraint networks. Global constraints with dedicated filtering are well developed
([Régin 1994][regin]). Solving when not all constraints can hold is partial constraint satisfaction
([Freuder and Wallace 1994][fw]). The q-intersection is described as "a filtering operator for soft
constraints that model measurements subject to outliers" ([Carbonnel et al. 2014][qint]). Group B's
"at least this many records at this input must be wrong" is a lower bound of this kind, used to
tighten a cardinality budget.

The same bound appears in sensor fusion. Given `n` interval sensors of which at most `f` are
faulty, [Jayasimha 1994][jaya] gives an `O(n log n)` algorithm and derives results that "narrow
down the search to detect faulty sensors", following [Marzullo 1990][marz].

### Truth maintenance, dependency-directed and assumption-based reasoning
Recording the reasons for beliefs so they can be withdrawn is the definition of a truth maintenance
system ([Doyle][tms]). Dependency-directed backtracking goes back to [Stallman and Sussman
1976][ss]. De Kleer's [ATMS][atms] manipulates *assumption sets* so that "context switching is
free, and most backtracking (and all retraction) is avoided". [Martins and Shapiro 1984][ms] give a
belief-revision system in the same spirit.

The costs are also known. [Provan 1988][provan] states that determining minimal supports is
exponential in the number of assumptions for almost all Boolean expressions, and that label
manipulation is a considerable overhead in space and time. [Reiter and de Kleer 1987][cms]
characterise the computation as prime implicants. [Selman and Levesque 1990][sl] study how much of
the difficulty remains when only small answers are returned.

For Genesis, an ATMS label for "rule `h` is admissible" would be every set of `n - K` records that
`h` matches. One small counter per rule, together with the records themselves, answers the same
question.

Diagnosis is the closest whole-system precedent. The General Diagnostic Engine reasons about
multiple faults from conflicts ([de Kleer and Williams 1986][gde86]), and the 1987 journal version
("Diagnosing multiple faults", [*Artificial Intelligence* 32(1):97–130][gde87]) chooses the next
measurement by expected entropy *(background)*. Conflicts, revisable assumptions and
information-driven probing in one architecture therefore have a precedent from the 1980s.

### Incremental computation and view maintenance
Counting-based maintenance "tracks the number of alternative derivations" and applies them to
insertions and deletions ([Gupta et al. 1993][gms]). [DBSP][dbsp] gives a general algorithm for
maintaining any program in a rich language, and [differential dataflow][dd] covers nested
iteration. The mechanism most relevant here is the simplest: a `COUNT` can be maintained from its
own value and the change.

### Belief revision
AGM theory ([1985][agm]) formalises contraction and revision, and [Dixon and Foo 1993][df] show an
ATMS can be simulated in it. Genesis withdrawal is easier than belief contraction: the withdrawn
item is a base fact named explicitly, so there is no choice of what to give up. Algorithms for the
hard case buy nothing here.

### Anytime algorithms and metareasoning
[Dean and Boddy 1988][db] introduced algorithms that "can be interrupted at any point" with an
answer. [Zilberstein and Russell 1995][zr] study composing them, and [Principles of
metareasoning][meta] studies choosing computations. [Online aggregation][oa] brings progressive
answers to `GROUP BY` queries. A general warning from this line of work applies directly: the
deliberation is itself a cost, so a scheduler must be charged for its own time.

### Query planning
Choosing an evaluation order from statistics before running is as old as [System R][sel]. Changing
it during execution is [Eddies][eddy]. Group A's prefix, plan and frontier policies fall on this
static-to-adaptive axis.

### Information gain and active learning
[Query by committee][qbc] queries where hypotheses disagree most. With noisy observations, greedy
bisection "can perform very poorly" and a corrected criterion is near-optimal
([Golovin, Krause and Ray 2010][ec2]). [Dasgupta 2011][dasg] surveys the theory.

The sharpest result for Group A is about *adaptivity*. Deciding "does this rule miss at most `K` of
`n` records" is evaluating a k-of-n function when each test costs something. For k-of-n functions
with independent tests, the best fixed order costs at most twice the best adaptive strategy, and 2 is tight
([Nielsen, Rohwedder and Schewior 2025][kofn]). For richer formulas the gap can be larger
([Hellerstein, Kletenik and Liu 2022][gap]), and approximation algorithms exist for the general
problem ([Deshpande, Hellerstein and Kletenik 2013][sbfe]). A Genesis query is a combination of
thousands of *dependent* k-of-n functions, so the factor 2 does not transfer. But the prior
expectation should be that a good fixed order captures much of the gain, and that has to be tested
rather than assumed away.

### Symbolic reasoning and consensus
Maximum-consensus fitting generates candidate models from minimal subsets and verifies them
([Fischler and Bolles 1981][ransac]). Exact variants exist by [branch and bound][li] and [tree
search][chin]. With at most `K` faults, `K + 1` disjoint minimal subsets must contain a clean one
(pigeonhole), so a finite set of candidates is exhaustive. This avoids enumerating `H` at all.

### Bitmaps and counting
Representing a row set by a bitmap and a column by bit slices is standard
([O'Neil and Quass 1997][oq]). Adding bit-sliced columns is [published arithmetic][bsi]. Counting
how many of `n` bitmaps contain a row, and thresholding it, is studied directly by
[Kaser and Lemire 2014][kl14] and [2016][kl16]. Genesis's admissible set is such a threshold query.

### Provenance and traceability
Why-provenance is a special case of [semiring annotation][green]. The record set under a claim is
reachability. [Meliou et al. 2010][meliou] study responsibility, which is the graded version of
"would this answer change without that record".

### Correlated evidence
That voting fails when sources copy each other is well documented
([Dong, Berti-Equille and Srivastava 2009][dong]; [Pochampally et al. 2014][poch]). A bound on the
number of false *records* assumes that faults arrive one record at a time.

### Abstention
Trading coverage for accuracy is [selective classification][ew]; the reject option is credited to
Chow (1970) by [Herbei and Wegkamp 2006][hw]. Answering only what every possible world supports is
certain-answer semantics ([Imieliński and Lipski 1984][il]; [Abiteboul, Kanellakis and Grahne
1987][akg]). "Commit only if unanimous" is the strictest point on a curve, not the only defensible
one.

## Verdict

**Established.** Each mechanism taken alone: k-version spaces, outlier bounds from
replicated readings, recorded reasons for withdrawal, counting maintenance, interruptible
answers, query scheduling by information, abstention, provenance by reachability.

**Combinations of known techniques.** Conflicts with revisable assumptions and information-driven
measurement is the structure of 1980s model-based diagnosis. Adding a budget makes it anytime.
Adding a stream makes it view maintenance. The integrated architecture is a combination whose parts
all have published counterparts. That does not make it useless. It means its value has to be shown
as measured synergy against the cheapest conventional version of each part.

**Possibly open. Not verified as open, and not claimed as novel for anyone.** We did not find
direct treatments of the following, in a search that was not exhaustive:

1. Scheduling *shared* evidence across many queries whose certificates are dependent k-of-n
   functions, with a proved bound on the value of adaptivity.
2. Keeping partial-proof certificates valid under *deletion* at a cost below recomputing them.
3. Certain answers when the fault bound is itself uncertain and faults are correlated, so that the
   unit of fault is a source and not a record.

A Rhizome contribution would be most credible in one of these three, stated as a theorem or as a
measured effect against a counting baseline.

## Lineage inside this repository

Representing the hypothesis class as one bit per rule is not our idea and not Group A's. The
official generator already does it (`genesis/generator/space.py`), and Group A compiles a similar
index. Our competitor is independent in code and design, not in having never seen the idea.

[kvs]: https://scispace.com/papers/k-version-space-multi-class-classification-based-on-k-2yxoaex0nj
[omne]: https://scispace.com/papers/guaranteed-robust-nonlinear-estimation-with-application-to-wlo3t7uada
[sliwka]: https://scispace.com/papers/processing-interval-sensor-data-in-the-presence-of-outliers-3y9cvye3zr
[qint]: https://scispace.com/papers/q-intersection-algorithms-for-constraint-based-robust-227lznecy9
[neveu]: https://scispace.com/papers/improving-a-constraint-programming-approach-for-parameter-cdydqbw7q2
[gms]: https://scispace.com/papers/maintaining-views-incrementally-oorukhvxpg
[selfm]: https://scispace.com/papers/making-aggregate-views-self-maintainable-ihyqwx9lpj
[mack]: https://www.cs.ubc.ca/~mack/Publications/b2hd-AI77.html
[regin]: https://scispace.com/papers/a-filtering-algorithm-for-constraints-of-difference-in-csps-21djqla2z3
[fw]: https://scispace.com/papers/partial-constraint-satisfaction-j4oo67x1cq
[jaya]: https://scispace.com/papers/fault-tolerance-in-a-multisensor-environment-9bpk3sb7i8
[marz]: https://scispace.com/papers/tolerating-failures-of-continuous-valued-sensors-2wh1khgmd2
[tms]: https://scispace.com/papers/a-truth-maintenance-system-pim519w5js
[ss]: https://scispace.com/papers/forward-reasoning-and-dependency-directed-backtracking-in-a-2w3qd207fw
[atms]: https://scispace.com/papers/assumptionbased-truth-maintenance-39p2bpvp91
[ms]: https://scispace.com/papers/a-model-for-belief-revision-3xi2ths4yr
[provan]: https://scispace.com/papers/the-computational-complexity-of-truth-maintenance-systems-2qy0272nrg
[cms]: https://scispace.com/papers/found-ations-of-assumption-based-truth-maintenance-systems-19nluvih0e
[sl]: https://scispace.com/papers/abductive-and-default-reasoning-a-computational-core-4sbsq6rwqk
[gde86]: https://scispace.com/papers/reasoning-about-multiple-faults-1ns02bka5a
[gde87]: https://dblp.dagstuhl.de/rec/journals/ai/KleerW87.html
[dbsp]: https://scispace.com/papers/dbsp-automatic-incremental-view-maintenance-for-rich-query-3cvets01
[dd]: https://scispace.com/papers/differential-dataflow-5cfaay8ju5
[agm]: https://scispace.com/papers/on-the-logic-of-theory-change-partial-meet-contraction-and-1ymmv30c3w
[df]: https://scispace.com/papers/connections-between-the-atms-and-agm-belief-revision-13eq9ck1rj
[db]: https://scispace.com/papers/an-analysis-of-time-dependent-planning-vvfg3p847c
[zr]: https://scispace.com/papers/approximate-reasoning-using-anytime-algorithms-3aos31yvy7
[meta]: https://scispace.com/papers/principles-of-metareasoning-5dx5bneaqa
[oa]: https://scispace.com/papers/online-aggregation-1oeav3ao6d
[sel]: https://scispace.com/papers/access-path-selection-in-a-relational-database-management-24mjd6l5pv
[eddy]: https://scispace.com/papers/eddies-continuously-adaptive-query-processing-1weemjg20w
[qbc]: https://scispace.com/papers/query-by-committee-4zho3j04ax
[ec2]: https://scispace.com/papers/near-optimal-bayesian-active-learning-with-noisy-57z537yc17
[dasg]: https://scispace.com/papers/two-faces-of-active-learning-49yw4n8awy
[kofn]: https://scispace.com/papers/non-adaptive-evaluation-of-k-of-n-functions-tight-gap-and-a-fwjd8fxgxklf
[gap]: https://scispace.com/papers/adaptivity-gaps-for-the-stochastic-boolean-function-2x0sadjb
[sbfe]: https://scispace.com/papers/approximation-algorithms-for-stochastic-boolean-function-3xm2dps3va
[ransac]: https://scispace.com/papers/random-sample-consensus-a-paradigm-for-model-fitting-with-qa2gm9f83r
[li]: https://scispace.com/papers/consensus-set-maximization-with-guaranteed-global-optimality-11o8h1ltnb
[chin]: https://scispace.com/papers/efficient-globally-optimal-consensus-maximisation-with-tree-1btq5k8hkw
[oq]: https://scispace.com/papers/improved-query-performance-with-variant-indexes-3x8qrr3f1x
[bsi]: https://scispace.com/papers/bit-sliced-index-arithmetic-1dykaiek8r
[kl14]: https://scispace.com/papers/threshold-and-symmetric-functions-over-bitmaps-1hlv5nmlde
[kl16]: https://scispace.com/papers/compressed-bitmap-indexes-beyond-unions-and-intersections-2i89h41iqo
[green]: https://scispace.com/papers/provenance-semirings-1kuwkcse8g
[meliou]: https://scispace.com/papers/the-complexity-of-causality-and-responsibility-for-query-1tlrrr98j7
[dong]: https://scispace.com/papers/integrating-conflicting-data-the-role-of-source-dependence-4of0povr2b
[poch]: https://scispace.com/papers/fusing-data-with-correlations-9x23d60wla
[ew]: https://scispace.com/papers/on-the-foundations-of-noise-free-selective-classification-1sts3alim7
[hw]: https://scispace.com/papers/classification-with-reject-option-1uukddq65z
[il]: https://scispace.com/papers/incomplete-information-in-relational-databases-3p9jd8fljg
[akg]: https://scispace.com/papers/on-the-representation-and-querying-of-sets-of-possible-4sct0vrpnc
