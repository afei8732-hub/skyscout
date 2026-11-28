DATA_DIR ?= ../stl-hackathon-2026-grid-starter
PY ?= python3

.PHONY: install data ingest run test guard clean

install:
	$(PY) -m pip install -r requirements.txt

data:
	@test -d $(DATA_DIR) || git clone --filter=blob:none --sparse \
		https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git $(DATA_DIR)
	cd $(DATA_DIR) && git sparse-checkout set val val-ability-supplements meta

ingest:
	STL_DATA_DIR=$(DATA_DIR) $(PY) -m skyscout.ingest

run:
	STL_DATA_DIR=$(DATA_DIR) $(PY) -m skyscout

test:
	$(PY) -m pytest -q

guard:
	./scripts/guard_data.sh

clean:
	rm -rf var .pytest_cache
