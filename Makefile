.PHONY: dev
dev:
	.venv/bin/watchfiles --filter python --target-type command '.venv/bin/python -m bank' src
