# Supplementary File S1

This supplement accompanies Machine Learning-Assisted Triplet Selection for Accuracy-Constrained Interaction Reduction in Peridynamic Beam Modeling.

## Reproduce the results

The validated platform is Linux x86_64 with Python 3.12.14. The frozen full-support projection code uses fcntl, so the supplied replay requires a Unix-like environment providing that module. On Windows, run it inside a Linux environment. Extract this complete supplement into a new folder and open a terminal there.

```bash
python -m pip install -r requirements.txt
python prepare.py
python run_all.py
```

The archive sources/study_archive.zip includes the complete source hierarchy, trained selectors, frozen configuration, seed assignments and original per-case reference outputs. Its SHA-256 is edf8ad809fee2bf4299cbb05151fd17e3e36225d71d3d9708580030ee126abb1. prepare.py checks that value and extracts two byte-identical trees. It exits if an extraction directory already exists. Keep the hierarchy intact.

run_all.py runs the following commands serially with one numerical thread.

```bash
python verify_table3.py
python run_fresh_online_pd.py
python run_fresh_full_pd.py
python run_fresh_fem_and_fields.py
python run_fresh_fem_refinement.py
```

The runner sets PYTHONPATH to the optional repro_deps directory. Requirements installed in the active Python environment remain importable. The four original replay scripts are included without changes. The first PD script uses a 900-second process timeout per selected solve for operational monitoring. A timeout records a failed replay. It does not produce a mathematical infeasibility label or modify the original numerical acceptance criteria.

For a full new replay, start from a new extraction. To resume an interruption within the same replay, rerun run_all.py. The source scripts use the checkpoints and completed records of that replay. Prior recorded_result files are outside the checkpoint path.

## What is computed

verify_table3.py traverses the frozen requested budgets and numerical fallback outcomes for all seven policies and all 16 test geometries. It rebuilds retained counts, attempts and accuracy passes from archived candidate records and compares them with the original policy results. This accounting check uses stored candidate outcomes. It does not rerun all 80 test candidates.

run_fresh_online_pd.py regenerates each test geometry from protocol parameters and recomputes selected normal and angular weights, stiffness matrices and displacements. The selected logistic model and its threshold are fixed. The original online solver checks its result against saved outputs only after the measured online pipeline ends.

run_fresh_full_pd.py independently recomputes full-support angular weights, stiffness matrices and displacement fields for all 16 geometries, using normal weights newly computed in the preceding stage.

run_fresh_fem_and_fields.py reassembles the 0.50 mm plane-stress Q4 model, solves all 16 load cases, reconstructs selected PD from the newly projected weights, recomputes directional diagnostics and compares newly solved fields with baseline arrays. It also compares selected and newly solved full-support PD fields.

run_fresh_fem_refinement.py reassembles the 0.75 mm FEM mesh for all 16 cases and the 0.40 mm mesh for predetermined test indices 0, 7 and 15. These reproduce the refinement checks of original Table 6, which is Table 9 in the revised manuscript.

The frozen source and its original records are retained in repro_base. New results go only into repro_fresh. The summary script writes results/clean_replay_summary.json after all five stages pass. No baseline projected weights enter the fresh mechanical calculations. Archived response fields serve post-solve comparisons. Offline training is not repeated.

## Frozen settings and outputs

The authoritative configuration is repro_base/tbpd_finish_20261105/protocol.json. It contains the 42 geometry descriptors, their development/calibration/test roles, the 21 seed blocks, budgets, thresholds, acceptance rules and source hashes. Each seed supplies two geometries, which remain in the same role. The fitted policies and rules are under ML. The sealed test choices are test/choices_BEFORE_responses.csv. The original candidate records are final/full_dataset_252.csv and test/labels.csv. The original policy records are final/policy_results.csv. Package versions are in environment.json and the requirements file supplied here.

The test seeds are 55211, 55223, 55235, 55247, 55259, 55271, 55283 and 55295. Each has mix0 and mix1 geometries with descriptors stored in protocol.json.

The replay outputs are repro_fresh/table3_per_case.csv, table3_summary.csv, pd_replay_progress.json, full_reference/progress.json, independent_fields/comparison.json and fem_refinement/coarse_comparison.json and spotcheck_comparison.json. The scripts return a nonzero status if comparisons fail. Relative tip, field and multiplier checks use 1e-8 tolerance. Recomputed percentage diagnostics are compared within 1e-7 percentage point.

## Additional revision evidence

The results directory includes budget acceptance counts, Bonferroni-adjusted bounds, the eight leave-one-block-out count checks and the sample/moment reconstruction check. recompute_revision_tables.py regenerates the first three tables.

```bash
python recompute_revision_tables.py repro_base/tbpd_finish_20261105 recomputed_tables
```

timing_records contains all 12 log files and the raw measurement table for the newly timed depth-three and constant policies. timing_summary.csv reports per-case medians. paired_differences.csv retains paired repetition differences. A new timing series can be run as follows.

```bash
python time_policies.py repro_work/tbpd_finish_20261105 fresh_timing_output
```

Feature, support, projection and solve counters are nested within the original pipeline counters. Component medians need not sum to the total median. All failed projection attempts are charged. The two cases are the geometries specified by the original timing protocol. OS caches are not flushed. Timing is hardware-dependent. Offline training, label generation and independent reference generation are outside the online counters.

## Computational resources and access

Allow approximately 10 GB available RAM and several GB of temporary disk space. Keep the heavy PD and FEM stages serial. The complete source archive is included to make this supplementary file self-contained.

Submit this ZIP as the journal's downloadable Supplementary File S1 alongside the revised manuscript. Its journal-generated download URL can be inserted at the end of Section 3.5 when available. Personal ChatGPT file links are intended for the author and do not establish anonymous reviewer access.
