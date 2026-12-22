# Improvement of "Combining Human Expertise with Artificial Intelligence: Experimental Evidence from Radiology" (Agarwal, Moehring, Rajpurkar and Salz)

NBER Working Paper 31422, July 2023, revised August 2026.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy. The authors' replication
package is in Python, except for one cleaning program in Stata, a paid program. The improvement is a Python translation of that
program, so that the authors' own code runs from their public data to the average effects of AI help and clinical history on
radiologists' accuracy (Table C.6 and Figure 2). The project lead ruled that the study scores 7 of 7 ("our translation"), because the public
data file holds the authors' own measurements, one row per reading session. Everything is in `improved/`.

It holds no data, and none of the authors' files and code. The one exception is a diff of one changed line of their code
(`improved/code/master.py.diff`), under their MIT licence, whose notice is in [LICENSE-ORIGINAL-CODE](LICENSE-ORIGINAL-CODE).

## Where to get the original materials

- **The paper**: NBER Working Paper 31422, https://www.nber.org/papers/w31422 (revision of August 2026). Needed only to rebuild the
  printed numbers in `improved/inputs/targets.tsv` and to compare Figure 2.
- **The authors' code**: the replication package `DiagnosticAIAnalysis-replication.zip`, Zenodo record 24805660 (deposited 4 December 2026, version 1.1.0 in its `pyproject.toml`,
  MIT licence), https://doi.org/10.5281/zenodo.24805660. The version used is the file with SHA-256
  `91b007a3fce5e2d94b1304f747e89d5fcb5a0dcb594c65f7bd8fd4c7d02a7b3a`.
- **The authors' data**: `data_public.txt.gz` (36 MB) in the OSF project https://osf.io/z7apq/ (DOI 10.17605/OSF.IO/Z7APQ), licence CC BY 4.0.
  Public, no sign-in. Seven patient variables of the paper's Tables C.1 and C.2 are private and are not used here.
- **The rule of one Stata command**, for reading only: `winsor.ado`, http://fmwww.bc.edu/repec/bocode/w/winsor.ado.
- Checksums of all of these: `improved/inputs/SOURCES.tsv`.

## Running

Python 3.8 (the authors' versions are fixed in `improved/code/requirements.txt`), about 4 GB of disk and 16 GB of memory. About 4 to 8
minutes. The commands, from the folder `improved/`, are in [improved/README.md](improved/README.md).
