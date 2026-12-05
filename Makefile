IMAGE ?= yubi-bond-engine

.PHONY: run test serve local

run:
	docker build -t $(IMAGE) . && docker run --rm $(IMAGE)

test:
	PYTHONPATH=src python -m pytest -q

serve:
	PYTHONPATH=src python -m bondengine.server 8000

local:
	PYTHONPATH=src python -m bondengine.demo
