# CLAUDE.md

@AGENTS.md

When you edit the skills in this repository, check after each change that:
- relative links between `SKILL.md` and `references/*.md` still resolve (`scripts/check.sh`),
- both `SKILL.md` frontmatters still parse (name and description only: claude.ai rejects other keys such as argument-hint),
- the scanner and the spring converter still run (`scripts/check.sh` does all three).
