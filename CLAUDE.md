# CLAUDE.md - AI Assistant Guidelines

This file provides guidance for AI assistants (like Claude) working with this codebase.

## Project Overview

**Repository:** Claud-Code
**Type:** MCP Server for Email Processing
**Status:** Active Development

This repository contains a local MCP (Model Context Protocol) server that allows Claude Code to read Outlook `.msg` and `.eml` email files, including attachments.

## Repository Structure

```
Claud-Code/
├── .git/                 # Git version control
├── .mcp.json             # MCP server configuration for Claude Code
├── CLAUDE.md             # This file - AI assistant guidelines
└── email_server/
    ├── server.py          # MCP server - email reading tools
    ├── requirements.txt   # Python dependencies
    └── README.md          # Setup and usage instructions
```

## Development Workflow

### Branch Naming Convention

- Feature branches: `feature/<description>`
- Bug fixes: `fix/<description>`
- Documentation: `docs/<description>`
- AI-generated branches: `claude/<session-id>` (auto-generated for Claude sessions)

### Commit Message Guidelines

Follow conventional commits format:

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, no code change)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

### Git Operations

1. **Before making changes:** Always check current branch and status
2. **Commit frequently:** Make small, focused commits
3. **Push to feature branches:** Never push directly to main without review
4. **Pull before push:** Always fetch/pull latest changes before pushing

## Code Conventions

### General Principles

1. **Keep it simple:** Prefer simple, readable solutions over clever ones
2. **DRY (Don't Repeat Yourself):** But don't over-abstract prematurely
3. **YAGNI (You Aren't Gonna Need It):** Only implement what's currently needed
4. **Security first:** Never commit secrets, credentials, or sensitive data

### File Organization

- Keep related files together in logical directories
- Use clear, descriptive file names
- Maintain consistent naming conventions across the project

### Documentation

- Document public APIs and complex logic
- Keep comments up-to-date with code changes
- Prefer self-documenting code over excessive comments

## AI Assistant Guidelines

### When Working on This Repository

1. **Read before modifying:** Always read existing files before making changes
2. **Understand context:** Explore the codebase structure before implementing features
3. **Maintain consistency:** Follow existing patterns and conventions
4. **Test changes:** Verify modifications work as expected
5. **Commit appropriately:** Make clear, atomic commits with descriptive messages

### Do's

- Use the TodoWrite tool to track complex tasks
- Explore the codebase using appropriate tools (Glob, Grep, Read)
- Ask for clarification when requirements are ambiguous
- Follow the established code style and patterns
- Create focused, minimal changes that address the specific request

### Don'ts

- Don't make changes to files you haven't read
- Don't over-engineer solutions beyond what's needed
- Don't add unnecessary features or "improvements"
- Don't commit sensitive information (API keys, passwords, etc.)
- Don't skip tests or validation when making changes

### Security Considerations

- Never commit `.env` files or credentials
- Validate all user inputs at system boundaries
- Be cautious with external dependencies
- Follow OWASP security guidelines

## Getting Started

### Prerequisites

(To be updated as project develops)

### Installation

```bash
# Clone the repository
git clone <repository-url>

# Navigate to project directory
cd Claud-Code

# (Additional setup steps to be added)
```

### Development

```bash
# Create a new feature branch
git checkout -b feature/<your-feature>

# Make your changes
# ...

# Commit changes
git add .
git commit -m "feat: description of changes"

# Push to remote
git push -u origin feature/<your-feature>
```

## Testing

(To be updated when testing framework is established)

## Deployment

(To be updated when deployment pipeline is configured)

## Contributing

1. Create a feature branch from main
2. Make your changes following the conventions above
3. Test your changes thoroughly
4. Submit a pull request with a clear description
5. Address any review feedback

## Resources

- [Conventional Commits](https://www.conventionalcommits.org/)
- [Git Best Practices](https://git-scm.com/book/en/v2)

---

*Last Updated: 2026-01-25*
*This document should be updated as the project evolves.*
