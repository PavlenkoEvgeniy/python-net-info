.PHONY: help test install-dev run icon pyinstaller clean

help:
	@echo "Available targets:"
	@echo "  make test         - Run tests with coverage"
	@echo "  make install-dev  - Install in development mode with test dependencies"
	@echo "  make run          - Run the application from source"
	@echo "  make icon         - Regenerate icon assets"
	@echo "  make pyinstaller  - Build a standalone executable"
	@echo "  make clean        - Clean build artifacts"

test:
	python -m pytest -v

install-dev:
	pip install -e ".[dev]"

run:
	PYTHONPATH=src python main.py

icon:
	python tools/generate_icon.py

pyinstaller:
	@case "$$(uname -s)" in \
		Darwin) icon=assets/icon.icns ;; \
		MINGW*|MSYS*|CYGWIN*) icon=assets/icon.ico ;; \
		*) icon=assets/icon.png ;; \
	esac; \
	PYTHONPATH=src pyinstaller --onefile --windowed \
		--icon=$$icon \
		--collect-data=net_info \
		--name NetInfo main.py

clean:
	rm -rf build dist *.spec __pycache__ .pytest_cache
	find . -name "*.pyc" -delete
	find . -name "__pycache__" -type d -prune -exec rm -rf {} +
