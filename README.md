# Agentic QA Platform

Agentic QA Platform is a Python framework that turns a Jira requirement into reviewed, executable Playwright tests.

It combines Jira integration, Google Gemini agents, LangGraph workflow orchestration, pytest, and a page-object test framework. People remain in control: the workflow pauses for approval of both the requirement analysis and the generated test code.

## How it works

```text
Jira issue
    -> Fetch and validate requirement
    -> Generate test scenarios with AI
    -> Human approves or rejects scenarios
    -> Discover existing pytest and page-object capabilities
    -> Generate Playwright Python tests
    -> Human approves or rejects generated tests
    -> Write approved tests under tests/ui
    -> Execute approved tests with pytest
    -> On failure, analyse the evidence with the failure-analysis agent
```

## Main features

- Fetches Jira requirements through Atlassian REST API v3.
- Parses Jira rich-text descriptions into user stories and acceptance criteria.
- Generates structured test scenarios while validating acceptance-criteria coverage.
- Supports human approval and rejection feedback through LangGraph interrupts.
- Discovers existing page objects, public methods, method signatures, fixtures, and UI tests.
- Generates Playwright tests that reuse the existing automation framework.
- Writes approved tests only beneath `tests/ui/` and prevents duplicate test functions.
- Executes approved tests and performs evidence-based failure analysis.
- Uses Pydantic models to validate structured AI responses.

## Project structure

```text
agents/                 AI agents for analysis, generation, and failure diagnosis
framework/              Page objects and framework capability discovery
integrations/jira/      Jira API client, parser, and issue-key validation
integrations/requirements/
                        Requirement fetching and validation
models/                 Pydantic workflow and agent response models
tests/integrations/     Jira and requirement integration tests
tests/unit/             Fast unit tests
tests/ui/               Existing and human-approved Playwright tests
tests/manual/           Interactive workflow and requirement scripts
workflows/              LangGraph workflow and shared workflow state
writers/                Safe writer for approved generated test files
```

## Requirements

- Python 3.11 or newer
- A Jira account with API access
- A Google Gemini API key
- Playwright browsers for UI tests

## Installation

```bash
cd agentic-qa-platform
python3 -m venv .venv
source .venv/bin/activate (For mac) you can clone to windows too and run
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m playwright install
```

## Configuration

Create a local `.env` file from the safe template:

```bash
cp .env.example .env
```

Update these values:

| Variable | Purpose |
|---|---|
| `BASE_URL` | Application URL used by Playwright page objects |
| `JIRA_BASE_URL` | Atlassian instance URL, for example `https://company.atlassian.net` |
| `JIRA_EMAIL` | Jira account email |
| `JIRA_API_TOKEN` | Jira API token |
| `JIRA_PROJECT_KEY` | Project key prefix |
| `GEMINI_API_KEY` | Google Gemini API key |
| `GEMINI_MODEL` | Gemini model name; defaults to `gemini-3-flash-preview` |
| `JIRA_TEST_ISSUE_KEY` | Optional issue key for integration tests |

Never commit `.env` or real API credentials. The repository ignores `.env` by default.

Jira descriptions are expected to contain the following headings:

- `User Story`
- `Acceptance Criteria`

Acceptance criteria should be formatted as an ordered or unordered list.

## Run the complete workflow

```bash
PYTHONPATH=. python tests/manual/run_requirement_workflow.py issue key e.g SCRUM-5
```

The workflow first asks you to approve or reject the requirement analysis. If approved, it generates test code and asks for a second approval before writing and executing tests.

## Run requirement analysis only

```bash
PYTHONPATH=. python tests/manual/run_requirement_analysis.py issue key e.g SCRUM-5
```

## Run tests

Run the complete test suite:

```bash
pytest
```

Run unit and parser tests:

```bash
pytest tests/unit tests/integrations/test_jira_parser.py
```

Run UI tests:

```bash
pytest tests/ui
```

Some UI tests require the application configured through `BASE_URL` to be available.

## Workflow state

The workflow uses `QAWorkflowState` and LangGraph state interrupts. Important state includes:

- Normalized Jira requirement
- Requirement analysis and analysis version
- Requirement approval status and reviewer feedback
- Generated tests and test approval status
- pytest execution result
- Failure-analysis output

The memory checkpointer keeps the workflow state for the current interactive run.

## Safety and review boundaries

- AI output is validated against Pydantic response schemas.
- Acceptance criteria coverage is checked before analysis is returned.
- Generated code is not written until test code is approved.
- Tests may only be written below `tests/ui/`.
- Existing test names and scenario markers prevent duplicate writes.
- The failure-analysis agent recommends investigation steps and does not modify or repair code.

## Example workflow decisions

At the first prompt, enter:

```text
approve
```

At the generated-test prompt, enter:

```text
approve
```

To reject a stage, enter:

```text
reject
```

You will then be asked for reviewer feedback.

## Troubleshooting

### Missing environment variable

Ensure `.env` exists and contains `BASE_URL`, Jira credentials, and `GEMINI_API_KEY`.

### Jira issue cannot be parsed

Check that the Jira description contains a `User Story` heading and an `Acceptance Criteria` heading with list items.

### Playwright browser is missing

Install browsers with:

```bash
python -m playwright install
```

### Jira integration test is skipped

Set `JIRA_TEST_ISSUE_KEY` in `.env`; otherwise the live Jira test skips by design.

## License

This repository is currently provided without a license. A license can be added before commercial reuse or redistribution.
