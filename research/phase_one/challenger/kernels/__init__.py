"""Three candidate kernels behind one interface.

A kernel holds the evidence about one law:

    add(record), retract(record)   change the evidence
    report(k)                      ("empty" | "determined" | "underdetermined", rules, labels)
    touch(record_ids, k)           do "all", "some" or "none" of the admissible rules miss
                                   at least one of these records?

Adding then retracting a record restores the previous answers exactly. k, the assumed
bound on false records, is given with the question and not with the evidence.
"""
