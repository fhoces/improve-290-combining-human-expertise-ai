# Improvement report: Combining Human Expertise with Artificial Intelligence

| | |
|---|---|
| Study | Combining Human Expertise with Artificial Intelligence: Experimental Evidence from Radiology |
| Authors | Nikhil Agarwal, Alex Moehring, Pranav Rajpurkar and Tobias Salz, 2023, revised 2026 |
| Version used | NBER Working Paper 31422, revision of August 2026, https://www.nber.org/papers/w31422 |
| Census score before | 4 of 7: code not published. The authors have since published their code, which needs Stata for one step |
| Census score after | 7 of 7, mark "our translation". The project lead ruled on 22 December 2026 that the score is 7, because the public file holds the authors' own measurements, one row per reading session. The other reading, that the posted file is processed data and scores 6 of 7, rests on the facts of section 2 |
| Date | 21 December 2026, second check 22 December 2026 |
| Done by | Claude Opus 5.6, and a second agent of the same model for the check, under the census project's improvement protocol |
| Cost | 7.91 dollars at API list prices: 5.41 for the code and its checks and 2.50 for the second check |

## 1. Summary
The authors' code is in Python, except for one cleaning step in Stata, a paid program, without which nothing after it
runs. This work adds a Python translation of that step, so the authors' own code runs from their public data to the
average effects of AI help and clinical history on radiologists' accuracy. The effects equal the published ones at every
printed digit. One printed count of rows differs by 2 (section 4). This moves the study from 4 to 7 of 7. The project lead ruled on 22 December 2026 that the posted data file holds the
authors' own measurements, one row per reading session, so the study scores 7.

## 2. What the authors published
- **Zenodo**, https://doi.org/10.5281/zenodo.24805660, 4 December 2026: the replication package, code under the MIT
  license. It came out after the census scored the study in November.
- **OSF**, https://osf.io/z7apq/: the experiment data, one row per radiologist's session, patient and pathology,
  license CC BY 4.0, the event logs of the interface, and the end-line survey.
- **What the data file holds.** 2,717,728 rows and 43 columns: each report, decision, time and click count, the AI's
  prediction, the practice cases, and the reads of ten other radiologists, five of whom set the diagnostic standard used
  here. By the authors' README it was made from the databases of the experiment's interface, which are not public. The
  authors left out pilot and unfinished sessions, replaced the hospital's patient numbers, and added some computed columns. One is the diagnostic
  standard. Active time was computed from the event logs. They say that no value was edited, imputed or trimmed. The
  programs that made the file are published and cannot be run without the databases.
- **NBER**: the paper, its earlier versions and an appendix.
- Searched on 21 December 2026: GitHub (the package's name and one author's public repositories), no copy of the package.
- Not searched again once the package was found: Harvard Dataverse, openICPSR and the authors' pages.

## 3. What was improved
- **The translation**, `code/load_clean.py`. It stands for the Stata program `load_clean.do`. It codes the identifiers,
  puts the AI's and the radiologists' reports in bins, limits extreme values of time and clicks, recalibrates the
  radiologists' reports with a logit, and marks the first condition each radiologist met.
- **One changed line in the authors' code**, `code/master.py.diff`. It calls the translation where the code called Stata.
- **The comparison with the paper**, in `code/` and `test/`: 525 printed cells, and Figure 2.

## 4. How it was checked
The agent that wrote the translation ran the checks on 21 December. On 22 December a second agent ran everything again in a
new folder, from the authors' zip file and the data file. Every table and output was identical.

- **Main numbers: match.** The outcome is the distance between a radiologist's reported probability and the diagnostic
  standard. Lower is better. Figure 2 is a vector drawing, so its values can be read to about seven decimals.

| Table C.6, column 4 | AI | Clinical history | Both, extra effect | Control mean |
|---|---|---|---|---|
| Published, table | 0.003 (0.004) | -0.009 (0.004) | 0.001 (0.005) | 0.226 (0.010) |
| Published, read from Figure 2 | 0.002685 | -0.009104 | 0.001365 | not drawn |
| This run | 0.002685 (0.004347) | -0.009104 (0.003938) | 0.001365 (0.005122) | 0.226022 (0.009985) |

- **Tables 1 and C.6 to C.11: 524 of 525 cells equal at the printed digits.** The two percentages in the text also agree:
  AI moves reports 18.3 percent closer to the AI's, and clinical history lowers the error by 4.0 percent.
- **Figure 2, both panels: 36 of 36 values equal** (24 points and 12 interval ends).
- **One cell falls short.** Table C.7, column 5, prints 41,917 rows and the run has 41,919. The logit drops rows it
  predicts perfectly. The rule as translated drops 1 row, and the paper's count implies 3. The rule was taken from
  general knowledge of Stata and could not be tested there. A stricter form gives exactly 3. It was not adopted, since it
  was found by looking at the answer. The column's estimates and errors are the same at the printed digits when 0, 1 or 3
  rows are dropped, so the choice moves nothing but the count.
- **One error found and fixed.** A first run sorted the rows, which the Stata program does not do. The coefficients were
  the same, and four more cells differed in the last digit.
- **A second estimate by separate code**, straight from the OSF file, gives the same coefficients, and errors within
  0.3 percent.
- **The translation step by step** (second agent, `test/second_check.py`): the values the tables use, computed again by
  separate code from the data file, are equal in every row. No row is dropped and the order of the file is kept.
- **The diagnostic standard** in the data file equals the one computed again from the five radiologists' reads in the same
  file, in every row. The main numbers computed that way are the same.
- **No result is read from a file of the authors.** The run starts from the data file alone, in an empty folder.
- **Tests** of each Stata rule on small made-up cases: passed. **A second full run** in a new folder: identical tables.

## 5. What it does not do
- It does not run the rest of the package: the benchmark models, the belief-updating models (Tables 2 and 3) and the
  delegation results (Figures 9 and 10). They need no Stata, but the authors report 8 to 16 hours on 48 cores.
- It does not go behind the posted data (section 2). The databases of the experiment's interface are not public.
- Figures 3 and C.6 to C.9 were drawn by the run and not compared with the paper.
- Stata itself was not run.

## 6. Choices the paper does not state
All are in `out/choices.tsv`. The ones that matter most:

- **Extreme values of time and clicks.** The lowest and highest 5 percent are replaced, by the rule in the public text of
  the Stata command. The Stata program does this over all rows and all conditions together. It is kept.
- **Rows the logit drops.** The rule goes over the columns of the full model (section 4).
- **Order of the rows.** The file's own order, as in the Stata program. It should not matter, but it moves the standard
  errors by up to 0.2 percent in 20 random orders, because a library the authors use numbers pairs of clusters in too small a type.
  This does not change any printed error of Table C.6, column 4.

## 7. How to get the data
All public, with no sign-in. The code: https://doi.org/10.5281/zenodo.24805660. The data: `data_public.txt.gz` (36 MB) at
https://osf.io/z7apq/. The checksums are in `inputs/SOURCES.tsv`, and that of the data equals the one in the authors'
README. This repository holds no data and none of the authors' files. Two small exceptions: `code/master.py.diff` shows one changed line of
their code, under their MIT licence (notice in `LICENSE-ORIGINAL-CODE`), and `inputs/targets.tsv` holds the numbers printed in the paper as targets. Seven patient variables of Tables C.1 and C.2 are
private and are not used here.

## 8. How to run it
Python 3.8 with the versions the authors fixed. It takes about 4 to 8 minutes on a laptop with 16 GB of memory. The full
commands are in `improved/README.md`. From the folder `improved/`, the main ones are:

```
patch -p1 -d DiagnosticAIAnalysis-replication < code/master.py.diff
sh code/run_authors.sh DiagnosticAIAnalysis-replication data_dir
python code/check_against_paper.py data_dir
```

## 9. Files
- `README.md`: what this is, where to get the original materials, how to run. `LICENSE-ORIGINAL-CODE`: the authors' licence notice for
  their code, which this repository does not hold. `.gitignore`.
- `improved/` (the files of this work): `README.md`, the commands; `code/`, the translation, the changed line, the run and the
  comparisons; `test/`, the tests, the second estimate, the second check and the diagnosis of the cell that differs;
  `out/`, the choices and results; `inputs/`, the printed cells (targets) and the list of files to download.
