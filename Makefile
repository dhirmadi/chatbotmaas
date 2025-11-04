IMAGE ?= mentor-bot:latest
REGISTRY ?= registry.192.168.1.117.sslip.io
REMOTE_IMAGE ?= $(REGISTRY)/demo/mentor-bot:latest

.PHONY: build run push test setup-env help test-maas

help:
	@echo "Available targets:"
	@echo "  make setup-env  - Create .env from template"
	@echo "  make test-maas  - Test MaaS connection (requires .env)"
	@echo "  make build      - Build container image"
	@echo "  make run        - Run with podman-compose (builds if needed)"
	@echo "  make push       - Tag and push image to registry"
	@echo "  make test       - Run tests with pytest"
	@echo "  make logs       - Show application logs"
	@echo "  make stop       - Stop all containers"
	@echo "  make clean      - Stop and remove containers + volumes"

setup-env:
	@if [ -f .env ]; then \
		echo ".env already exists. Skipping..."; \
	else \
		cp env.template .env; \
		echo ".env created from template. Please edit it with your API key!"; \
	fi

build:
	podman build -t $(IMAGE) .

run:
	podman-compose up -d --build

push:
	podman tag $(IMAGE) $(REMOTE_IMAGE)
	podman push $(REMOTE_IMAGE)

test:
	pytest -q

test-maas:
	python3 test_maas_connection.py

logs:
	podman-compose logs -f app

stop:
	podman-compose down

clean:
	podman-compose down -v


