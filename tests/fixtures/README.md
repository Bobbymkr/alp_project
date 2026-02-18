# Test Fixtures

This directory contains test data for CI/CD pipelines.

## Structure

```
fixtures/
  pdfs/          - Sample PDF files for ingestion tests
  configs/       - Test configuration files
  mocks/         - Mock data for unit tests
```

## Adding Test PDFs

For CI/CD to run integration tests, add at least 2 small PDF files to `fixtures/pdfs/`.

Note: PDF files are excluded from git by default. Use small test files (< 100KB each).

## Local Testing

Test documents can also be placed in `data/new_books/` for local development.
