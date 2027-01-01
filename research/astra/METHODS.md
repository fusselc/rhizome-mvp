# What can be proved before all evidence is checked?

[Protocol](PREREGISTRATION.md) · [Expanded design](SUPPLEMENT.md) · [Investigator](solver.py) · [Tests](test_astra.py)

## Problem and boundary

A Genesis law has a finite public domain and finite parameterized rule set.
A world promises at least one possible explanation for every law, at most
$K=2$ erroneous records per law, and independent choices across laws. Here
“independent” means every combination of admissible rules is permitted. There
is no probability distribution over possibilities. The same rule must explain
**all** records of a law. The target of a claim judgment is the reliability
of its source set, even if arithmetic would cancel an error in its value.

Astra treats the public packet as two structures. One is a directed acyclic
graph for tracing provenance. The other is a collection of finite constraint
problems connected by sets of required evidence. All newly implemented
policies use exactly the same provenance search. This comparison cannot
identify a better route finder.

### Provenance

For query $q$, let $S_q$ be all reachable records along `derived_from`
edges, and $S_{q\ell}$ the subset belonging to law $\ell$. Ignore mentions.
Run a breadth-first search per query, saving the first path to each visited
node. Charge every followed link, including links to seen nodes. Building
paths from the query down avoids propagating known sources back up edges.
Discard an incomplete trace and abstain on that query. A complete trace
earns separate credit even if the logical verdict is unresolved.

This is a lossy projection of provenance. It keeps a witness path per source
and discards alternative derivations. [Green, Karvounarakis and Tannen
(2007)](https://scispace.com/papers/provenance-semirings-1kuwkcse8g)
show how a richer algebra preserves alternatives and joint contributions.
The Genesis contract requires one chain per source. In a disputed historical
record, competing chains might be exactly what a reviewer needs to see.

## 1. Compile the hypothesis space

Identify rules that agree everywhere on the finite input domain $D$. Keep
one witness for each distinct signature $h=(f(x))_{x\in D}$. This preserves
the agreement pattern with every possible record and the ability to exhibit
two **different functions**. Equal predictions at sampled points alone would
be insufficient. This is a finite fault-tolerant version space in the sense
of [Mitchell's concept learning approach](https://scispace.com/papers/version-spaces-an-approach-to-concept-learning-1km7hi67yw).

For each input $x$ sort the distinct predicted values. Store cumulative
sets $P_x(t)=\{h:h(x)\le t\}$ as bitmaps. For record $r=(x,y,\epsilon)$
take a closed interval by two binary searches and one bitmap difference.

$$
M_r=P_x(y+\epsilon)\setminus P_x(y-\epsilon-1).
$$

All outputs are integers. For the first $j$ checked records of a law, let
$B_j(k)$ contain the functions with at most $k$ disagreements. Initialize
$B_0(k)=H$ for $0\le k\le K$, and $B_j(-1)=\varnothing$. On the next record
update the levels in descending order.

$$
B_{j+1}(k)=(B_j(k)\cap M_r)\cup B_j(k-1).
$$

A matching function keeps its previous count. Any function with a spare
fault can survive a miss. This proves the invariant by induction. The outer
set at completion is the exact admissible space. This uses established
[bitmap threshold operations (Kaser and Lemire)](https://scispace.com/papers/threshold-and-symmetric-functions-over-bitmaps-1hlv5nmlde).
There is one metered group comparison per checked record. All subsequent
judgments combine stored masks, without further model predictions.

| Arity | Parameter tuples | Distinct functions | Domain points | Distinct output bins summed over inputs |
| --- | ---: | ---: | ---: | ---: |
| One | 7,067 | 6,547 | 10 | 2,506 |
| Two | 5,070 | 5,005 | 36 | 3,060 |

These counts use all six families. For both arities together, a cold build
evaluates **253,190** parameter-tuple/input pairs before a single observation
is checked. The packet meter charges none of that preparation. With $H$
functions, $J$ parameter tuples, $d$ inputs, at most $v$ outputs per input
and word width $w$, signature construction takes $Jd$ evaluations. Index
storage costs $O(dv\lceil H/w\rceil)$ words plus temporary signatures and
representatives. The implementation builds bins with Python big integers,
so even setting one bit can copy multiple words. A check and threshold update
take $O(\log v+(K+1)\lceil H/w\rceil)$ operations. Retaining $n$ agreement
masks costs $O(n\lceil H/w\rceil)$ words. Enumeration becomes prohibitive
for richer languages. This is a deliberate time and memory trade.

## 2. Certify conclusions from a prefix

After $j$ of $n$ checks write $m=n-j$. Define

$$
U=B_j(K), \qquad
L=\begin{cases}B_j(K-m)&m\le K\\ \varnothing&m>K.\end{cases}
$$

The final space $V$ obeys $L\subseteq V\subseteq U$. Future records can
only add misses, and even $m$ misses cannot eliminate a member of $L$.
Thus one member of $U$ proves determination given existence. Two members
of $L$ prove underdetermination. These are sufficient tests. They can abstain
even when a stronger procedure could conclude more. The general use of
upper and lower logical approximations predates this study
([Selman and Kautz, 1996](https://scispace.com/papers/knowledge-compilation-and-theory-approximation-3buzbdrx5f)).

For one law and query, intersect $U$ with the stored match masks for the
**checked** members of $S_{q\ell}$ to get $G$. Evaluate in this order.

| Condition | Local result | Reason |
| --- | --- | --- |
| $G=\varnothing$ | tainted | No remaining function supports even the checked subset. |
| Some required record unread | unresolved | Its future agreement is unknown. |
| $G=U$ | sound | All possible functions support every required record. |
| $L\cap G\ne\varnothing$ and $L\setminus G\ne\varnothing$ | indeterminate | Two guaranteed survivors certify both outcomes. |
| Otherwise | unresolved | Insufficient proof. |

Use the singleton test for a checked record. Across laws, a single tainted
component proves taint. Otherwise, if all are resolved, the claim is sound
when all components are sound and indeterminate when at least one is
indeterminate. The Cartesian-product assumption is essential for combining
local witnesses. If two laws share a latent constraint, individually feasible
choices might conflict. With no existence promise even the singleton test
could be vacuous. The distinction between a universally valid conclusion and
a missing proof follows the concern with semantics raised by
[Libkin (2015)](https://scispace.com/papers/how-to-define-certain-answers-5bxhlazjpn).

**Small counterexample.** Take three affine readings of the same input,
with exact values $0,1,0$. Each of the first two has supporting and opposing
rules under the two-fault allowance. Together they can never agree with
one function. After only the first two checks their joint query is certainly
tainted. A system propagating only marginal record labels loses this proof.
The test suite includes this example and a distractor mention.

## 3. Decide where to spend the next check

Write $c_\ell$ for the remaining checks of a law, $D_q$ for the remaining
dependencies of an open traced query and $Q$ for the set of such queries.
Adaptive chooses the affordable law maximizing

$$
s_\ell=\frac{1}{c_\ell}\sum_{q\in Q:\ell\in D_q}\frac{1}{|D_q|}.
$$

Each query distributes one vote over unfinished dependencies. Retire it as
soon as proved. Frontier recomputes the votes after **each record** and
removes locally decided dependencies. It can start a law too large to finish.
It selects the unread record occurring in most still-relevant source sets of
that law. Idle capacity goes to the cheapest remaining law. Cost then ID
break law ties and record ID breaks record ties. A simple implementation
rescans the query incidences and sorts the chosen law's remaining records
per decision. This bookkeeping consumes CPU even though the contract only
charges record checks and traversal. [The expanded protocol](SUPPLEMENT.md)
specifies the fixed-priority, shuffled, delayed-decision and output ablations.

The strong conventional control Plan chooses $A$, a set of complete laws,
by solving

$$
\max_{A:\sum_{\ell\in A} c_\ell\le b}
\sum_q \mathbf{1}\{\{\ell:S_{q\ell}\ne\varnothing\}\subseteq A\}.
$$

This is a [set-union knapsack problem](https://scispace.com/papers/the-set-union-knapsack-problem-440cucy113).
It maximizes guaranteed structural coverage before observing conflicts.
Early taint can yield additional verdicts. With $a$ laws and $t$ queries, the
implementation tests up to $2^a$ subsets and spends $O(at)$ on coverage
and incidence per subset. This is practical here at $a=8$.
Prefix keeps its plan, spends leftover checks and applies the same partial
certificates as Frontier. Comparing these controls distinguishes schedule
quality from extra inference made possible by the representation.

**No greedy approximation guarantee.** A query needing laws A and B has
zero structural gain from B alone and gain one from B given A. Marginal
value increases. The diminishing returns condition in [Golovin and Krause
(2011)](https://scispace.com/papers/adaptive-submodularity-theory-and-applications-in-active-bxo0rq4zkk)
therefore fails even in a deterministic special case. No prior is given for
query resolution. The score is a heuristic, with no interpretation as
expected entropy reduction.

## 4. Alternatives deferred by design

* **Revision ledger.** Store inclusion-minimal supports for each derived
  statement and minimal inconsistent assumption sets. For a retraction
  remove supports containing that premise and rederive affected nodes.
  [De Kleer's assumption-based truth maintenance](https://scispace.com/papers/assumptionbased-truth-maintenance-39p2bpvp91)
  is the relevant precedent. An evaluation would need time-ordered edits,
  full-recompute parity and a count of support sets, potentially exponential.
* **Active measurement.** Given an explicit prior on explanations and a
  noise channel, maximize expected reduction in entropy of the query outcome
  per unit test cost. Compare to fixed sampling with the same paid tests.
  [Golovin, Krause and Ray (2010)](https://scispace.com/papers/near-optimal-bayesian-active-learning-with-noisy-57z537yc17)
  motivate reasoning about equivalence classes under noisy tests. Genesis
  supplies already-collected observations and no intervention oracle.
* **Rule synthesis.** Search typed expression trees by increasing code length,
  retain candidates meeting the error bound and test prediction on unseen
  inputs. Equivalent shorter expressions and spurious fits complicate
  identification. Genesis restricts admissible witnesses to its public
  grammar, so such a study needs a separate evaluation design.

These connections identify prior art and assumptions. They provide no
evidence of a new general algorithm. The contribution here is the controlled
comparison and the concrete certificates for this task.
