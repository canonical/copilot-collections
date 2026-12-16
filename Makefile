# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

# Makefile for project linting and formatting

# Variables
VENVDIR := .venv
CONFIG := .pymarkdown.json
SOURCEDIR ?= .

# Phony targets
.PHONY: help lint-md clean venv pymarkdownlnt-install lint-sh format-sh _detect-sh

# Default target
help:
	@echo "Available targets:"
	@echo "  venv                  - Create virtual environment using uv"
	@echo "  pymarkdownlnt-install - Install pymarkdownlnt"
	@echo "  lint-md               - Run markdown linter"
	@echo "  lint-sh               - Lint shell scripts (shellcheck and shfmt)"
	@echo "  format-sh             - Format shell scripts using shfmt"
	@echo "  clean                 - Remove virtual environment"

# Create virtual environment using uv
venv:
	@if [ ! -d "$(VENVDIR)" ]; then \
		echo "Creating virtual environment with uv..."; \
		uv venv $(VENVDIR); \
		echo "Virtual environment created at $(VENVDIR)"; \
	fi

# Install pymarkdownlnt
pymarkdownlnt-install: venv
	@uv pip install --python $(VENVDIR) pymarkdownlnt --quiet 2>&1 | grep -v "Audited" || true

# Run markdown linter
lint-md: pymarkdownlnt-install
	@echo "Running markdown linter..."
	@uv run --python $(VENVDIR) pymarkdownlnt --config $(CONFIG) scan --recurse $(SOURCEDIR)

# Clean virtual environment
clean:
	@echo "Removing virtual environment..."
	@rm -rf $(VENVDIR)
	@echo "Virtual environment removed"

# Detect shell scripts via MIME type, excluding Jinja2 templates
_detect-sh:
ifeq ($(origin SHELL_SCRIPTS),undefined)
	$(eval SHELL_SCRIPTS := $(shell git ls-files -z | xargs -0 sh -c 'for f; do if [ "$${f%.sh.j2}" != "$$f" ]; then continue; fi; file --mime-type -Nn -- "$$f" | grep -q shellscript && printf "%s\n" "$$f"; done' --))
endif

# Format shell scripts
format-sh: _detect-sh
	@echo "Formatting shell scripts with shfmt..."
	@if [ -n "$(strip $(SHELL_SCRIPTS))" ]; then \
		shfmt -w $(SHELL_SCRIPTS); \
	fi

# Lint shell scripts
lint-sh: _detect-sh
	@echo "Running shell linters..."
	@if [ -n "$(strip $(SHELL_SCRIPTS))" ]; then \
		shfmt --diff $(SHELL_SCRIPTS) && shellcheck $(SHELL_SCRIPTS); \
	fi

