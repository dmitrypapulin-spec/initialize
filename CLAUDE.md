# CLAUDE.md

This file provides guidance for AI assistants (including Claude) working in this repository.

## Project Overview

**Repository:** `initialize`
**Status:** New project — early stage, structure is being established.

## Repository Structure

```
initialize/
├── CLAUDE.md          # AI assistant guidance (this file)
└── (project files)    # To be added as the project develops
```

## Development Workflow

### Getting Started

1. Clone the repository
2. Check out or create your feature branch
3. Make changes, commit, and push

### Branch Naming

- Feature branches should follow the pattern: `claude/<description>-<id>` or `feature/<description>`
- Always branch from the latest `main` (or default branch) when starting new work

### Commit Messages

- Use clear, descriptive commit messages
- Start with an imperative verb (e.g., "Add", "Fix", "Update", "Remove")
- Keep the subject line under 72 characters
- Add a body for complex changes explaining the "why"

### Code Review

- All changes should go through pull requests
- Ensure CI checks pass before merging

## Conventions

### General

- Keep code simple and readable
- Prefer explicit over implicit
- Don't over-engineer — solve the problem at hand
- Write tests for new functionality
- Document public APIs and non-obvious logic

### File Organization

- Group related files together
- Use clear, descriptive file and directory names
- Keep configuration files in the project root

## Testing

> Testing framework and instructions will be added as the project structure is established.

## Linting and Formatting

> Linting and formatting tools will be configured as the project develops.

## CI/CD

> CI/CD pipelines will be set up as the project matures.

## Useful Commands

> Project-specific commands will be documented here as they are established.

## Notes for AI Assistants

- Always read relevant files before making changes
- Run tests after making modifications (once tests are configured)
- Follow existing code patterns and conventions
- Do not introduce unnecessary dependencies
- Keep changes focused and minimal — avoid scope creep
- When unsure about a convention, check existing code for precedent
