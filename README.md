# commitlog

**Generate a clean CHANGELOG.md from your git history.** Works with any commit style.

Conventional Commits (`feat:`, `fix:`, etc.) get grouped by type with emoji headers. Plain commits get listed cleanly. Version tags create sections automatically.

## Usage

```bash
# Print changelog to stdout
commitlog

# Write to file
commitlog -o CHANGELOG.md

# Only last 3 versions
commitlog -n 3

# Prepend new entries to existing CHANGELOG.md
commitlog -o CHANGELOG.md --prepend
```

## Example Output

```markdown
# Changelog

## v1.2.0 (2025-01-28)

### ✨ Features

- **auth:** Add OAuth2 support (a1b2c3d)
- Add dark mode toggle (e4f5g6h)

### 🐛 Bug Fixes

- **api:** Fix timeout on large payloads (i7j8k9l)

### 📝 Documentation

- Update installation guide (m0n1o2p)

## v1.1.0 (2025-01-15)

### ✨ Features

- Initial release (q3r4s5t)
```

## Conventional Commits Support

If your commits follow [Conventional Commits](https://www.conventionalcommits.org/), they get grouped automatically:

| Prefix | Section |
|--------|---------|
| `feat:` | ✨ Features |
| `fix:` | 🐛 Bug Fixes |
| `docs:` | 📝 Documentation |
| `style:` | 💄 Styling |
| `refactor:` | ♻️ Refactoring |
| `perf:` | ⚡ Performance |
| `test:` | ✅ Tests |
| `build:` | 📦 Build |
| `ci:` | 🔧 CI |
| `chore:` | 🏗️ Chores |

Breaking changes (`feat!:` or `fix!:`) get their own 🚨 section at the top.

**Not using Conventional Commits?** No problem. Commits are listed under "Other" — still clean, still useful.

## Version Detection

- Uses **git tags** to define version boundaries
- Commits after the latest tag go under **Unreleased**
- No tags? All commits grouped under Unreleased with the latest date

## CI Integration

```yaml
- name: Generate changelog
  run: python3 commitlog.py -o CHANGELOG.md
```

## Requirements

- Python 3.6+
- A git repository
- Zero dependencies

## License

MIT
