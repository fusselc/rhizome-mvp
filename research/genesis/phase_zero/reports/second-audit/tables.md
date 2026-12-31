<!-- Written by genesis.characterize. Do not edit by hand. -->
Pooled over dev seeds 1, 2, 3, 4, 5, 6, 7, 8, 9, 10. Work is self-reported, in thousands of units for inference.

| Profile | Varies | System | Rules | Conflict F1 | Record labels | Exact tracing | Claim labels | Clean chains | Inference k | Traversal |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline | baseline | table | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 147.8 | 3423 |
| baseline | baseline | table_conflict | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 147.8 | 4491 |
| baseline | baseline | symbolic | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 251.9 | 2908 |
| baseline | baseline | graph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.636 | 328.4 | 3423 |
| baseline | baseline | graph_degree | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.636 | 334.6 | 5974 |
| baseline | baseline | rhizome | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.818 | 331.8 | 5974 |
| baseline | baseline | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.636 | 339.0 | 5974 |
| rules-few | hypothesis space | table | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.824 | 40.6 | 3304 |
| rules-few | hypothesis space | table_conflict | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.824 | 40.6 | 4421 |
| rules-few | hypothesis space | symbolic | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.529 | 119.7 | 2861 |
| rules-few | hypothesis space | graph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.824 | 82.1 | 3304 |
| rules-few | hypothesis space | graph_degree | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.765 | 90.8 | 5899 |
| rules-few | hypothesis space | rhizome | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.765 | 87.7 | 5899 |
| rules-few | hypothesis space | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.824 | 91.0 | 5899 |
| records-few | observation sparsity | table | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.875 | 134.4 | 3331 |
| records-few | observation sparsity | table_conflict | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.875 | 134.4 | 4239 |
| records-few | observation sparsity | symbolic | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.375 | 219.8 | 2843 |
| records-few | observation sparsity | graph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.938 | 326.9 | 3331 |
| records-few | observation sparsity | graph_degree | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.938 | 310.9 | 5648 |
| records-few | observation sparsity | rhizome | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.938 | 302.5 | 5648 |
| records-few | observation sparsity | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.875 | 318.4 | 5648 |
| records-many | observation sparsity | table | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.700 | 181.0 | 3306 |
| records-many | observation sparsity | table_conflict | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.700 | 181.0 | 6704 |
| records-many | observation sparsity | symbolic | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.900 | 339.1 | 2952 |
| records-many | observation sparsity | graph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.700 | 355.1 | 3306 |
| records-many | observation sparsity | graph_degree | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.700 | 359.5 | 8445 |
| records-many | observation sparsity | rhizome | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 355.0 | 8445 |
| records-many | observation sparsity | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.700 | 347.8 | 8445 |
| noise-none | noise | table | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.500 | 143.2 | 3407 |
| noise-none | noise | table_conflict | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.500 | 143.2 | 4634 |
| noise-none | noise | symbolic | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.375 | 235.1 | 2911 |
| noise-none | noise | graph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.750 | 214.1 | 3407 |
| noise-none | noise | graph_degree | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.750 | 207.9 | 6119 |
| noise-none | noise | rhizome | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.875 | 207.8 | 6119 |
| noise-none | noise | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.750 | 204.1 | 6119 |
| noise-most | noise | table | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.333 | 152.4 | 3295 |
| noise-most | noise | table_conflict | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.333 | 152.4 | 4444 |
| noise-most | noise | symbolic | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.333 | 264.3 | 2890 |
| noise-most | noise | graph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.833 | 395.8 | 3295 |
| noise-most | noise | graph_degree | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 419.4 | 5971 |
| noise-most | noise | rhizome | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 404.4 | 5971 |
| noise-most | noise | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 414.8 | 5971 |
| faults-none | contradiction | table | 1.000 | n/a | 1.000 | 1.000 | 1.000 | n/a | 149.5 | 3388 |
| faults-none | contradiction | table_conflict | 1.000 | n/a | 1.000 | 1.000 | 1.000 | n/a | 149.5 | 4581 |
| faults-none | contradiction | symbolic | 1.000 | n/a | 1.000 | 1.000 | 1.000 | n/a | 295.3 | 2921 |
| faults-none | contradiction | graph | 1.000 | n/a | 1.000 | 1.000 | 1.000 | n/a | 322.4 | 3388 |
| faults-none | contradiction | graph_degree | 1.000 | n/a | 1.000 | 1.000 | 1.000 | n/a | 334.4 | 6101 |
| faults-none | contradiction | rhizome | 1.000 | n/a | 1.000 | 1.000 | 1.000 | n/a | 334.4 | 6101 |
| faults-none | contradiction | rhizome_shuffled | 1.000 | n/a | 1.000 | 1.000 | 1.000 | n/a | 334.4 | 6101 |
| faults-max | contradiction | table | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.885 | 145.3 | 3340 |
| faults-max | contradiction | table_conflict | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.885 | 145.3 | 4381 |
| faults-max | contradiction | symbolic | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.615 | 250.4 | 2866 |
| faults-max | contradiction | graph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.769 | 328.3 | 3340 |
| faults-max | contradiction | graph_degree | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.577 | 330.3 | 5832 |
| faults-max | contradiction | rhizome | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.885 | 323.6 | 5832 |
| faults-max | contradiction | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.654 | 332.3 | 5832 |
| open-rare | ambiguity | table | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.692 | 141.6 | 3423 |
| open-rare | ambiguity | table_conflict | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.692 | 141.6 | 4491 |
| open-rare | ambiguity | symbolic | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.692 | 210.3 | 2908 |
| open-rare | ambiguity | graph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.615 | 300.2 | 3423 |
| open-rare | ambiguity | graph_degree | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.538 | 308.9 | 5974 |
| open-rare | ambiguity | rhizome | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.692 | 302.9 | 5974 |
| open-rare | ambiguity | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.615 | 307.9 | 5974 |
| open-common | ambiguity | table | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 150.2 | 3423 |
| open-common | ambiguity | table_conflict | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 150.2 | 4491 |
| open-common | ambiguity | symbolic | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 281.3 | 2908 |
| open-common | ambiguity | graph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.636 | 342.0 | 3423 |
| open-common | ambiguity | graph_degree | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.636 | 346.5 | 5974 |
| open-common | ambiguity | rhizome | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.818 | 348.0 | 5974 |
| open-common | ambiguity | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.545 | 343.4 | 5974 |
| chains-flat | evidence chains | table | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | n/a | 147.8 | 1996 |
| chains-flat | evidence chains | table_conflict | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | n/a | 147.8 | 3064 |
| chains-flat | evidence chains | symbolic | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | n/a | 251.9 | 2425 |
| chains-flat | evidence chains | graph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | n/a | 328.4 | 1996 |
| chains-flat | evidence chains | graph_degree | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | n/a | 334.6 | 4546 |
| chains-flat | evidence chains | rhizome | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | n/a | 331.8 | 4546 |
| chains-flat | evidence chains | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | n/a | 339.0 | 4546 |
| chains-deep | evidence chains | table | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.787 | 147.8 | 6332 |
| chains-deep | evidence chains | table_conflict | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.787 | 147.8 | 7400 |
| chains-deep | evidence chains | symbolic | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.613 | 251.9 | 3931 |
| chains-deep | evidence chains | graph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.827 | 328.4 | 6332 |
| chains-deep | evidence chains | graph_degree | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.840 | 334.6 | 8882 |
| chains-deep | evidence chains | rhizome | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.947 | 331.8 | 8882 |
| chains-deep | evidence chains | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.787 | 339.0 | 8882 |
| chains-wide | evidence chains | table | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.735 | 147.8 | 9476 |
| chains-wide | evidence chains | table_conflict | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.735 | 147.8 | 10544 |
| chains-wide | evidence chains | symbolic | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.571 | 251.9 | 7223 |
| chains-wide | evidence chains | graph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.653 | 328.4 | 9476 |
| chains-wide | evidence chains | graph_degree | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.763 | 334.6 | 13124 |
| chains-wide | evidence chains | rhizome | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.913 | 331.8 | 13124 |
| chains-wide | evidence chains | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.717 | 339.0 | 13124 |
| inference-10 | inference allowance | table | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 147.8 | 3423 |
| inference-10 | inference allowance | table_conflict | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 147.8 | 4491 |
| inference-10 | inference allowance | symbolic | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 251.9 | 2908 |
| inference-10 | inference allowance | graph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.636 | 328.4 | 3423 |
| inference-10 | inference allowance | graph_degree | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.636 | 334.6 | 5974 |
| inference-10 | inference allowance | rhizome | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.818 | 331.8 | 5974 |
| inference-10 | inference allowance | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.636 | 339.0 | 5974 |
| inference-5 | inference allowance | table | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 147.8 | 3423 |
| inference-5 | inference allowance | table_conflict | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 147.8 | 4491 |
| inference-5 | inference allowance | symbolic | 0.938 | 0.975 | 0.934 | 1.000 | 0.898 | 0.727 | 246.4 | 2908 |
| inference-5 | inference allowance | graph | 0.963 | 0.930 | 0.884 | 1.000 | 0.802 | 0.636 | 304.4 | 3423 |
| inference-5 | inference allowance | graph_degree | 0.912 | 0.966 | 0.915 | 1.000 | 0.807 | 0.636 | 308.7 | 5974 |
| inference-5 | inference allowance | rhizome | 0.925 | 0.975 | 0.929 | 1.000 | 0.838 | 0.818 | 308.6 | 5974 |
| inference-5 | inference allowance | rhizome_shuffled | 0.887 | 0.939 | 0.902 | 1.000 | 0.795 | 0.636 | 306.3 | 5974 |
| inference-2 | inference allowance | table | 0.812 | 0.881 | 0.788 | 1.000 | 0.693 | 0.727 | 125.2 | 3423 |
| inference-2 | inference allowance | table_conflict | 0.838 | 0.975 | 0.814 | 1.000 | 0.710 | 0.727 | 125.2 | 4491 |
| inference-2 | inference allowance | symbolic | 0.537 | 0.659 | 0.471 | 1.000 | 0.295 | 0.727 | 125.2 | 2908 |
| inference-2 | inference allowance | graph | 0.412 | 0.436 | 0.330 | 1.000 | 0.145 | 0.636 | 125.2 | 3423 |
| inference-2 | inference allowance | graph_degree | 0.362 | 0.565 | 0.373 | 1.000 | 0.250 | 0.636 | 125.2 | 5974 |
| inference-2 | inference allowance | rhizome | 0.375 | 0.674 | 0.380 | 1.000 | 0.260 | 0.818 | 125.2 | 5974 |
| inference-2 | inference allowance | rhizome_shuffled | 0.362 | 0.530 | 0.380 | 1.000 | 0.240 | 0.636 | 125.2 | 5974 |
| inference-1 | inference allowance | table | 0.425 | 0.494 | 0.356 | 1.000 | 0.167 | 0.727 | 62.6 | 3423 |
| inference-1 | inference allowance | table_conflict | 0.388 | 0.688 | 0.370 | 1.000 | 0.224 | 0.727 | 62.6 | 4491 |
| inference-1 | inference allowance | symbolic | 0.325 | 0.329 | 0.261 | 1.000 | 0.114 | 0.727 | 62.6 | 2908 |
| inference-1 | inference allowance | graph | 0.225 | 0.151 | 0.155 | 1.000 | 0.057 | 0.636 | 62.6 | 3423 |
| inference-1 | inference allowance | graph_degree | 0.188 | 0.257 | 0.149 | 1.000 | 0.098 | 0.636 | 62.6 | 5974 |
| inference-1 | inference allowance | rhizome | 0.175 | 0.306 | 0.112 | 1.000 | 0.074 | 0.818 | 62.6 | 5974 |
| inference-1 | inference allowance | rhizome_shuffled | 0.200 | 0.282 | 0.166 | 1.000 | 0.150 | 0.636 | 62.6 | 5974 |
| traversal-20 | traversal allowance | table | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 147.8 | 3423 |
| traversal-20 | traversal allowance | table_conflict | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 147.8 | 4491 |
| traversal-20 | traversal allowance | symbolic | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 251.9 | 2908 |
| traversal-20 | traversal allowance | graph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.636 | 328.4 | 3423 |
| traversal-20 | traversal allowance | graph_degree | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.636 | 334.6 | 5974 |
| traversal-20 | traversal allowance | rhizome | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.818 | 331.8 | 5974 |
| traversal-20 | traversal allowance | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.636 | 339.0 | 5974 |
| traversal-10 | traversal allowance | table | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 147.8 | 3423 |
| traversal-10 | traversal allowance | table_conflict | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 147.8 | 4491 |
| traversal-10 | traversal allowance | symbolic | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 251.9 | 2908 |
| traversal-10 | traversal allowance | graph | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.636 | 328.4 | 3423 |
| traversal-10 | traversal allowance | graph_degree | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.636 | 334.6 | 5974 |
| traversal-10 | traversal allowance | rhizome | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.818 | 331.8 | 5974 |
| traversal-10 | traversal allowance | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.636 | 339.0 | 5974 |
| traversal-5 | traversal allowance | table | 1.000 | 1.000 | 1.000 | 0.971 | 0.971 | 0.727 | 147.8 | 3336 |
| traversal-5 | traversal allowance | table_conflict | 1.000 | 1.000 | 1.000 | 0.971 | 0.971 | 0.727 | 147.8 | 3478 |
| traversal-5 | traversal allowance | symbolic | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.727 | 251.9 | 2908 |
| traversal-5 | traversal allowance | graph | 1.000 | 1.000 | 1.000 | 0.971 | 0.971 | 0.636 | 328.4 | 3336 |
| traversal-5 | traversal allowance | graph_degree | 1.000 | 1.000 | 1.000 | 0.248 | 0.248 | 1.000 | 334.6 | 3478 |
| traversal-5 | traversal allowance | rhizome | 1.000 | 1.000 | 1.000 | 0.248 | 0.248 | 1.000 | 331.8 | 3478 |
| traversal-5 | traversal allowance | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 0.248 | 0.248 | 1.000 | 339.0 | 3478 |
| traversal-2 | traversal allowance | table | 1.000 | 1.000 | 1.000 | 0.391 | 0.391 | 0.714 | 147.8 | 1388 |
| traversal-2 | traversal allowance | table_conflict | 1.000 | 1.000 | 1.000 | 0.391 | 0.391 | 0.714 | 147.8 | 1388 |
| traversal-2 | traversal allowance | symbolic | 1.000 | 1.000 | 1.000 | 0.274 | 0.274 | 1.000 | 251.9 | 1388 |
| traversal-2 | traversal allowance | graph | 1.000 | 1.000 | 1.000 | 0.391 | 0.391 | 0.714 | 328.4 | 1388 |
| traversal-2 | traversal allowance | graph_degree | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | n/a | 334.3 | 1388 |
| traversal-2 | traversal allowance | rhizome | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | n/a | 331.8 | 1388 |
| traversal-2 | traversal allowance | rhizome_shuffled | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | n/a | 337.5 | 1388 |
| nothing | no allowance | table | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.0 | 0 |
| nothing | no allowance | table_conflict | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.0 | 0 |
| nothing | no allowance | symbolic | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.0 | 0 |
| nothing | no allowance | graph | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.0 | 0 |
| nothing | no allowance | graph_degree | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.0 | 0 |
| nothing | no allowance | rhizome | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.0 | 0 |
| nothing | no allowance | rhizome_shuffled | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | n/a | 0.0 | 0 |

Paired by world, as wins-ties-losses for the first system. Work: a win means less work.

**graph_degree against graph** (adds uniform edge weights, so only how many replicates a record has counts)

| Profile | rules | conflict F1 | exact tracing | clean chains (diagnostic) | less inference work | less traversal work |
|---|---|---|---|---|---|---|
| baseline | 0-10-0 | 0-10-0 | 0-10-0 | 0-4-0 | 5-0-5 | 0-0-10 |
| rules-few | 0-10-0 | 0-10-0 | 0-10-0 | 1-5-2 | 5-0-5 | 0-0-10 |
| records-few | 0-10-0 | 0-10-0 | 0-10-0 | 0-7-0 | 7-0-3 | 0-0-10 |
| records-many | 0-10-0 | 0-10-0 | 0-10-0 | 0-4-0 | 4-0-6 | 0-0-10 |
| noise-none | 0-10-0 | 0-10-0 | 0-10-0 | 0-5-0 | 8-0-2 | 0-0-10 |
| noise-most | 0-10-0 | 0-10-0 | 0-10-0 | 1-4-0 | 3-0-7 | 0-0-10 |
| faults-none | 0-10-0 | 0-0-0 | 0-10-0 | 0-0-0 | 4-0-6 | 0-0-10 |
| faults-max | 0-10-0 | 0-10-0 | 0-10-0 | 0-4-5 | 7-0-3 | 0-0-10 |
| open-rare | 0-10-0 | 0-10-0 | 0-10-0 | 0-5-1 | 4-0-6 | 0-0-10 |
| open-common | 0-10-0 | 0-10-0 | 0-10-0 | 0-4-0 | 5-0-5 | 0-0-10 |
| chains-flat | 0-10-0 | 0-10-0 | 0-10-0 | 0-0-0 | 5-0-5 | 0-0-10 |
| chains-deep | 0-10-0 | 0-10-0 | 0-10-0 | 1-7-0 | 5-0-5 | 0-0-10 |
| chains-wide | 0-10-0 | 0-10-0 | 0-10-0 | 7-2-1 | 5-0-5 | 0-0-10 |
| inference-10 | 0-10-0 | 0-10-0 | 0-10-0 | 0-4-0 | 5-0-5 | 0-0-10 |
| inference-5 | 2-5-3 | 4-5-1 | 0-10-0 | 0-4-0 | 1-6-3 | 0-0-10 |
| inference-2 | 3-1-6 | 6-2-2 | 0-10-0 | 0-4-0 | 0-10-0 | 0-0-10 |
| inference-1 | 2-5-3 | 4-4-2 | 0-10-0 | 0-4-0 | 0-10-0 | 0-0-10 |
| traversal-20 | 0-10-0 | 0-10-0 | 0-10-0 | 0-4-0 | 5-0-5 | 0-0-10 |
| traversal-10 | 0-10-0 | 0-10-0 | 0-10-0 | 0-4-0 | 5-0-5 | 0-0-10 |
| traversal-5 | 0-10-0 | 0-10-0 | 0-0-10 | 3-0-0 | 5-0-5 | 0-4-6 |
| traversal-2 | 0-10-0 | 0-10-0 | 0-0-10 | 0-0-0 | 5-0-5 | 0-10-0 |
| nothing | 0-10-0 | 0-10-0 | 0-10-0 | 0-0-0 | 0-10-0 | 0-10-0 |

**rhizome against graph_degree** (adds edge types: contested edges weigh 90 instead of 10)

| Profile | rules | conflict F1 | exact tracing | clean chains (diagnostic) | less inference work | less traversal work |
|---|---|---|---|---|---|---|
| baseline | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 8-0-2 | 0-10-0 |
| rules-few | 0-10-0 | 0-10-0 | 0-10-0 | 1-6-1 | 8-0-2 | 0-10-0 |
| records-few | 0-10-0 | 0-10-0 | 0-10-0 | 0-7-0 | 6-0-4 | 0-10-0 |
| records-many | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 6-0-4 | 0-10-0 |
| noise-none | 0-10-0 | 0-10-0 | 0-10-0 | 1-4-0 | 6-0-4 | 0-10-0 |
| noise-most | 0-10-0 | 0-10-0 | 0-10-0 | 0-5-0 | 10-0-0 | 0-10-0 |
| faults-none | 0-10-0 | 0-0-0 | 0-10-0 | 0-0-0 | 0-10-0 | 0-10-0 |
| faults-max | 0-10-0 | 0-10-0 | 0-10-0 | 7-2-0 | 7-0-3 | 0-10-0 |
| open-rare | 0-10-0 | 0-10-0 | 0-10-0 | 2-4-0 | 8-0-2 | 0-10-0 |
| open-common | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 6-0-4 | 0-10-0 |
| chains-flat | 0-10-0 | 0-10-0 | 0-10-0 | 0-0-0 | 8-0-2 | 0-10-0 |
| chains-deep | 0-10-0 | 0-10-0 | 0-10-0 | 3-5-0 | 8-0-2 | 0-10-0 |
| chains-wide | 0-10-0 | 0-10-0 | 0-10-0 | 8-2-0 | 8-0-2 | 0-10-0 |
| inference-10 | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 8-0-2 | 0-10-0 |
| inference-5 | 1-8-1 | 1-9-0 | 0-10-0 | 2-2-0 | 3-6-1 | 0-10-0 |
| inference-2 | 4-4-2 | 6-3-1 | 0-10-0 | 2-2-0 | 0-10-0 | 0-10-0 |
| inference-1 | 2-5-3 | 2-8-0 | 0-10-0 | 2-2-0 | 0-10-0 | 0-10-0 |
| traversal-20 | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 8-0-2 | 0-10-0 |
| traversal-10 | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 8-0-2 | 0-10-0 |
| traversal-5 | 0-10-0 | 0-10-0 | 0-10-0 | 0-3-0 | 8-0-2 | 0-10-0 |
| traversal-2 | 0-10-0 | 0-10-0 | 0-10-0 | 0-0-0 | 7-0-3 | 0-10-0 |
| nothing | 0-10-0 | 0-10-0 | 0-10-0 | 0-0-0 | 0-10-0 | 0-10-0 |

**rhizome against rhizome_shuffled** (puts the same weights on the right edges instead of random ones)

| Profile | rules | conflict F1 | exact tracing | clean chains (diagnostic) | less inference work | less traversal work |
|---|---|---|---|---|---|---|
| baseline | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 7-0-3 | 0-10-0 |
| rules-few | 0-10-0 | 0-10-0 | 0-10-0 | 0-7-1 | 8-0-2 | 0-10-0 |
| records-few | 0-10-0 | 0-10-0 | 0-10-0 | 1-6-0 | 6-0-4 | 0-10-0 |
| records-many | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 6-0-4 | 0-10-0 |
| noise-none | 0-10-0 | 0-10-0 | 0-10-0 | 1-4-0 | 5-0-5 | 0-10-0 |
| noise-most | 0-10-0 | 0-10-0 | 0-10-0 | 0-5-0 | 8-0-2 | 0-10-0 |
| faults-none | 0-10-0 | 0-0-0 | 0-10-0 | 0-0-0 | 0-10-0 | 0-10-0 |
| faults-max | 0-10-0 | 0-10-0 | 0-10-0 | 5-4-0 | 7-0-3 | 0-10-0 |
| open-rare | 0-10-0 | 0-10-0 | 0-10-0 | 2-3-1 | 6-0-4 | 0-10-0 |
| open-common | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 5-0-5 | 0-10-0 |
| chains-flat | 0-10-0 | 0-10-0 | 0-10-0 | 0-0-0 | 7-0-3 | 0-10-0 |
| chains-deep | 0-10-0 | 0-10-0 | 0-10-0 | 5-3-0 | 7-0-3 | 0-10-0 |
| chains-wide | 0-10-0 | 0-10-0 | 0-10-0 | 8-2-0 | 7-0-3 | 0-10-0 |
| inference-10 | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 7-0-3 | 0-10-0 |
| inference-5 | 3-6-1 | 2-8-0 | 0-10-0 | 2-2-0 | 2-6-2 | 0-10-0 |
| inference-2 | 5-2-3 | 6-2-2 | 0-10-0 | 2-2-0 | 0-10-0 | 0-10-0 |
| inference-1 | 2-4-4 | 2-6-2 | 0-10-0 | 2-2-0 | 0-10-0 | 0-10-0 |
| traversal-20 | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 7-0-3 | 0-10-0 |
| traversal-10 | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 7-0-3 | 0-10-0 |
| traversal-5 | 0-10-0 | 0-10-0 | 0-10-0 | 0-3-0 | 7-0-3 | 0-10-0 |
| traversal-2 | 0-10-0 | 0-10-0 | 0-10-0 | 0-0-0 | 6-0-4 | 0-10-0 |
| nothing | 0-10-0 | 0-10-0 | 0-10-0 | 0-0-0 | 0-10-0 | 0-10-0 |

**rhizome against graph** (all of the above together)

| Profile | rules | conflict F1 | exact tracing | clean chains (diagnostic) | less inference work | less traversal work |
|---|---|---|---|---|---|---|
| baseline | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 3-0-7 | 0-0-10 |
| rules-few | 0-10-0 | 0-10-0 | 0-10-0 | 0-7-1 | 4-0-6 | 0-0-10 |
| records-few | 0-10-0 | 0-10-0 | 0-10-0 | 0-7-0 | 6-0-4 | 0-0-10 |
| records-many | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 5-0-5 | 0-0-10 |
| noise-none | 0-10-0 | 0-10-0 | 0-10-0 | 1-4-0 | 7-0-3 | 0-0-10 |
| noise-most | 0-10-0 | 0-10-0 | 0-10-0 | 1-4-0 | 3-0-7 | 0-0-10 |
| faults-none | 0-10-0 | 0-0-0 | 0-10-0 | 0-0-0 | 4-0-6 | 0-0-10 |
| faults-max | 0-10-0 | 0-10-0 | 0-10-0 | 4-4-1 | 5-0-5 | 0-0-10 |
| open-rare | 0-10-0 | 0-10-0 | 0-10-0 | 2-3-1 | 3-0-7 | 0-0-10 |
| open-common | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 3-0-7 | 0-0-10 |
| chains-flat | 0-10-0 | 0-10-0 | 0-10-0 | 0-0-0 | 3-0-7 | 0-0-10 |
| chains-deep | 0-10-0 | 0-10-0 | 0-10-0 | 3-5-0 | 3-0-7 | 0-0-10 |
| chains-wide | 0-10-0 | 0-10-0 | 0-10-0 | 9-1-0 | 3-0-7 | 0-0-10 |
| inference-10 | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 3-0-7 | 0-0-10 |
| inference-5 | 1-7-2 | 4-6-0 | 0-10-0 | 2-2-0 | 0-7-3 | 0-0-10 |
| inference-2 | 3-2-5 | 9-1-0 | 0-10-0 | 2-2-0 | 0-10-0 | 0-0-10 |
| inference-1 | 2-3-5 | 4-4-2 | 0-10-0 | 2-2-0 | 0-10-0 | 0-0-10 |
| traversal-20 | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 3-0-7 | 0-0-10 |
| traversal-10 | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 3-0-7 | 0-0-10 |
| traversal-5 | 0-10-0 | 0-10-0 | 0-0-10 | 3-0-0 | 3-0-7 | 0-4-6 |
| traversal-2 | 0-10-0 | 0-10-0 | 0-0-10 | 0-0-0 | 3-0-7 | 0-10-0 |
| nothing | 0-10-0 | 0-10-0 | 0-10-0 | 0-0-0 | 0-10-0 | 0-10-0 |

**table_conflict against table** (searches laws whose rows clash first, and pays one traversal unit per pair of rows compared)

| Profile | rules | conflict F1 | exact tracing | clean chains (diagnostic) | less inference work | less traversal work |
|---|---|---|---|---|---|---|
| baseline | 0-10-0 | 0-10-0 | 0-10-0 | 0-4-0 | 0-10-0 | 0-0-10 |
| rules-few | 0-10-0 | 0-10-0 | 0-10-0 | 0-8-0 | 0-10-0 | 0-0-10 |
| records-few | 0-10-0 | 0-10-0 | 0-10-0 | 0-7-0 | 0-10-0 | 0-0-10 |
| records-many | 0-10-0 | 0-10-0 | 0-10-0 | 0-4-0 | 0-10-0 | 0-0-10 |
| noise-none | 0-10-0 | 0-10-0 | 0-10-0 | 0-5-0 | 0-10-0 | 0-0-10 |
| noise-most | 0-10-0 | 0-10-0 | 0-10-0 | 0-5-0 | 0-10-0 | 0-0-10 |
| faults-none | 0-10-0 | 0-0-0 | 0-10-0 | 0-0-0 | 0-10-0 | 0-0-10 |
| faults-max | 0-10-0 | 0-10-0 | 0-10-0 | 0-9-0 | 0-10-0 | 0-0-10 |
| open-rare | 0-10-0 | 0-10-0 | 0-10-0 | 0-6-0 | 0-10-0 | 0-0-10 |
| open-common | 0-10-0 | 0-10-0 | 0-10-0 | 0-4-0 | 0-10-0 | 0-0-10 |
| chains-flat | 0-10-0 | 0-10-0 | 0-10-0 | 0-0-0 | 0-10-0 | 0-0-10 |
| chains-deep | 0-10-0 | 0-10-0 | 0-10-0 | 0-8-0 | 0-10-0 | 0-0-10 |
| chains-wide | 0-10-0 | 0-10-0 | 0-10-0 | 0-10-0 | 0-10-0 | 0-0-10 |
| inference-10 | 0-10-0 | 0-10-0 | 0-10-0 | 0-4-0 | 0-10-0 | 0-0-10 |
| inference-5 | 0-10-0 | 0-10-0 | 0-10-0 | 0-4-0 | 0-10-0 | 0-0-10 |
| inference-2 | 4-4-2 | 6-4-0 | 0-10-0 | 0-4-0 | 0-10-0 | 0-0-10 |
| inference-1 | 2-3-5 | 9-0-1 | 0-10-0 | 0-4-0 | 0-10-0 | 0-0-10 |
| traversal-20 | 0-10-0 | 0-10-0 | 0-10-0 | 0-4-0 | 0-10-0 | 0-0-10 |
| traversal-10 | 0-10-0 | 0-10-0 | 0-10-0 | 0-4-0 | 0-10-0 | 0-0-10 |
| traversal-5 | 0-10-0 | 0-10-0 | 0-10-0 | 0-4-0 | 0-10-0 | 0-4-6 |
| traversal-2 | 0-10-0 | 0-10-0 | 0-10-0 | 0-4-0 | 0-10-0 | 0-10-0 |
| nothing | 0-10-0 | 0-10-0 | 0-10-0 | 0-0-0 | 0-10-0 | 0-10-0 |

**rhizome against table_conflict** (the candidate against the strongest conventional baseline; these two differ in many things at once)

| Profile | rules | conflict F1 | exact tracing | clean chains (diagnostic) | less inference work | less traversal work |
|---|---|---|---|---|---|---|
| baseline | 0-10-0 | 0-10-0 | 0-10-0 | 2-1-1 | 0-0-10 | 0-0-10 |
| rules-few | 0-10-0 | 0-10-0 | 0-10-0 | 1-5-2 | 0-0-10 | 0-0-10 |
| records-few | 0-10-0 | 0-10-0 | 0-10-0 | 1-6-0 | 0-0-10 | 0-0-10 |
| records-many | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-0 | 0-0-10 | 0-0-10 |
| noise-none | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-1 | 0-0-10 | 0-0-10 |
| noise-most | 0-10-0 | 0-10-0 | 0-10-0 | 4-1-0 | 0-0-10 | 0-0-10 |
| faults-none | 0-10-0 | 0-0-0 | 0-10-0 | 0-0-0 | 0-0-10 | 0-0-10 |
| faults-max | 0-10-0 | 0-10-0 | 0-10-0 | 2-5-2 | 0-0-10 | 0-0-10 |
| open-rare | 0-10-0 | 0-10-0 | 0-10-0 | 2-2-2 | 0-0-10 | 0-0-10 |
| open-common | 0-10-0 | 0-10-0 | 0-10-0 | 2-1-1 | 0-0-10 | 0-0-10 |
| chains-flat | 0-10-0 | 0-10-0 | 0-10-0 | 0-0-0 | 0-0-10 | 0-0-10 |
| chains-deep | 0-10-0 | 0-10-0 | 0-10-0 | 4-4-0 | 0-0-10 | 0-0-10 |
| chains-wide | 0-10-0 | 0-10-0 | 0-10-0 | 8-0-2 | 0-0-10 | 0-0-10 |
| inference-10 | 0-10-0 | 0-10-0 | 0-10-0 | 2-1-1 | 0-0-10 | 0-0-10 |
| inference-5 | 0-6-4 | 0-7-3 | 0-10-0 | 2-1-1 | 0-0-10 | 0-0-10 |
| inference-2 | 0-0-10 | 0-1-9 | 0-10-0 | 2-1-1 | 0-10-0 | 0-0-10 |
| inference-1 | 0-1-9 | 0-1-9 | 0-10-0 | 2-1-1 | 0-10-0 | 0-0-10 |
| traversal-20 | 0-10-0 | 0-10-0 | 0-10-0 | 2-1-1 | 0-0-10 | 0-0-10 |
| traversal-10 | 0-10-0 | 0-10-0 | 0-10-0 | 2-1-1 | 0-0-10 | 0-0-10 |
| traversal-5 | 0-10-0 | 0-10-0 | 0-0-10 | 2-1-0 | 0-0-10 | 0-10-0 |
| traversal-2 | 0-10-0 | 0-10-0 | 0-0-10 | 0-0-0 | 0-0-10 | 0-10-0 |
| nothing | 0-10-0 | 0-10-0 | 0-10-0 | 0-0-0 | 0-10-0 | 0-10-0 |
