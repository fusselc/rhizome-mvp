# Secondary diagnostic | Whole-law upper bound

**Timing and scope.** This analysis was proposed after inspecting paired
coverage and resource means for development seeds 1–5. Frontier appeared
to decide more claims while finishing fewer laws. The following calculation
is fixed before computing the bound. It is exploratory and has no role in
selecting candidates, changing the study or applying its decision rules.

Could a better ordering alone account for all of the apparent gain? For
the same 150 stress cases compute the largest number of queries decidable
by **any** policy confined to buying complete laws at one check per record.
Grant a perfect trace, free scheduling and advance knowledge of which laws
can establish taint. The diagnostic uses public development reference
information on the evaluator side only. No investigator sees this information.

For each traced query let D be its set of laws. Form T from those laws in
D for which every admissible rule disagrees with at least one query source
of that law. For an affordable subset A the complete-law proof can resolve
the query if D is contained in A or T intersects A. Maximize this count
over all subsets, including the empty one, separately at each cap.
Cross-check T against the reference taint label. Check that no whole-law
Astra policy exceeds this ceiling.

I expect Frontier to exceed this bound on some packets. Report its signed
gap in mean coverage and counts above, tied and below, overall and by cap.
Also show Plan's distance from the bound. A positive gap establishes a
benefit outside this restricted class. It says nothing about optimal
record-level scheduling, different prices or general reasoning. The bound
does not cover methods that deduce anything from partially purchased laws.
