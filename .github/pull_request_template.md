## Summary

What does this change do, and why?

## Changes

-

## Testing

- [ ] `pytest` passes locally
- [ ] `ruff check .` passes locally
- [ ] New/updated tests or fixtures cover the behavior change
- [ ] If the Agent Skill changed: `python skills/database-schema-reconstructor/scripts/validate_skill.py` passes

## Documentation

- [ ] README/docs updated if CLI options, output formats, quality rule IDs,
      or supported constructs changed
- [ ] Skill references updated if agent-facing behavior changed
- [ ] CHANGELOG updated for user-visible changes

## Notes

- Inferred relationships must remain clearly separated from explicit facts.
- Quality rule IDs are stable; new rules get new IDs, existing ones are not
  renumbered.
- No input SQL is executed, and no new runtime dependency is added without
  prior discussion.
