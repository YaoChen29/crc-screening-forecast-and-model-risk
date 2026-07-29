PYTHON ?= python3

.PHONY: demo benchmark test download clean

demo:
	PYTHONPATH=src $(PYTHON) -m crc_model.cli forecast --config configs/scenarios.yaml
	PYTHONPATH=src $(PYTHON) -m crc_model.cli simulate --draws 10000 --seed 20260728
	PYTHONPATH=src $(PYTHON) -m crc_model.cli rank --draws 5000 --seed 20260728

benchmark:
	PYTHONPATH=src $(PYTHON) -m crc_model.cli benchmark --data data/raw/LLCP2024.XPT

test:
	$(PYTHON) -m ruff check src tests scripts
	PYTHONPATH=src $(PYTHON) -m pytest --cov=crc_model --cov-report=term-missing

download:
	PYTHONPATH=src $(PYTHON) -m crc_model.cli download

clean:
	$(PYTHON) -c "from pathlib import Path; import shutil; [shutil.rmtree(p) for p in [Path('results/tables'), Path('results/figures')] if p.exists()]; Path('results/tables').mkdir(parents=True); Path('results/figures').mkdir(parents=True)"

