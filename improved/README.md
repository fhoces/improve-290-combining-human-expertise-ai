# The Stata step in Python

The replication package of Agarwal, Moehring, Rajpurkar and Salz ("Combining Human Expertise with Artificial
Intelligence: Experimental Evidence from Radiology", NBER Working Paper 31422) is in Python, except for one Stata
program. This folder holds a Python translation of that program, so that the authors' own code runs without Stata up
to the average treatment effects (Table C.6 and Figure 2). What was done and how it was checked:
[../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md). Where to get the paper, the authors' code and their data:
[../README.md](../README.md).

## Run it

macOS or Linux, Python 3.8, about 4 GB of disk and 16 GB of memory. About 4 to 8 minutes on a laptop. Run these from this folder.
Put the two downloads (the zip of the authors' code and `data_public.txt.gz`) here first.

```
python3.8 -m venv env && . env/bin/activate
pip install -r code/requirements.txt
pip install "git+https://github.com/alexmoehring/pystout.git@133a3998b3010358e36c1cce1ca5864cd951685a"

unzip DiagnosticAIAnalysis-replication.zip
patch -p1 -d DiagnosticAIAnalysis-replication < code/master.py.diff
mkdir -p data_dir/data/experiment/experiment_ingested
mv data_public.txt.gz data_dir/data/experiment/experiment_ingested/

sh code/run_authors.sh DiagnosticAIAnalysis-replication data_dir
python code/check_against_paper.py data_dir
python test/test_load_clean.py
python test/second_estimate.py data_dir/data/experiment/experiment_ingested/data_public.txt.gz
python test/second_check.py DiagnosticAIAnalysis-replication data_dir
```

The tables are written to `data_dir/draft/assets/exp/tables/` and the figures to `data_dir/draft/assets/exp/figures/`.
`check_against_paper.py` lists one cell of Table C.7 that differs (see the report, section 4) and still exits with 0.

Two more steps need the paper itself, which this repository does not hold (download it from the address in `../README.md`):

```
python code/make_targets.py <text of the paper>          # rebuilds inputs/targets.tsv; needs the text with "=== PAGE n ===" lines
python code/check_figure2.py <paper.pdf> data_dir        # needs PyMuPDF and pandas (pip install pymupdf)
DIAGNOSTIC_AI_DIR=$PWD/data_dir PYTHONPATH=$PWD/DiagnosticAIAnalysis-replication python test/why_a_cell_differs.py DiagnosticAIAnalysis-replication
```

## Files

- `code/load_clean.py`: the translation. Each part names the lines of the Stata program it stands for.
- `code/master.py.diff`: the one line changed in the authors' code.
- `code/run_authors.sh`, `code/requirements.txt`: the run and the package versions.
- `code/make_targets.py`, `code/check_against_paper.py`, `code/check_figure2.py`: the comparison with the paper.
- `inputs/targets.tsv`: the 525 cells printed in the paper that are compared (the targets). `inputs/SOURCES.tsv`: what to download, with checksums.
- `test/`: tests of the translation, a second estimate by separate code, a second check of each cleaning step, and the
  diagnosis of the one cell that differs.
- `out/`: choices and results of the checks. The per-cell table `out/checks.tsv` is written by `check_against_paper.py` and not kept here.
