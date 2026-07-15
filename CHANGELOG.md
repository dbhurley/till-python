# Changelog

## 0.2.0 - Unreleased

- Add complete sync and async coverage for the current Till key-management API.
- Add typed pagination, filters, usage, statistics, rotation, and bulk results.
- Preserve `list_keys()` compatibility and add `list_keys_page()` for pagination metadata.
- Parse structured and non-JSON API failures without masking the HTTP status or request ID.
- Add configurable httpx timeouts and injectable transports for testing.
- Correct the provider list and document token/spend limit behavior and admin-key handling.
- Add Python 3.9-3.13 CI, mocked request tests, linting, strict type checks, and package checks.
