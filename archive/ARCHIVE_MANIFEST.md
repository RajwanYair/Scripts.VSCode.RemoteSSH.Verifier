# Archive Manifest

This directory contains legacy files that have been superseded by the enhanced project structure following Universal Project Enhancement Specification v11.0.0.

## Archive Date: October 29, 2025

---

## Legacy Entry Points (Moved from scripts/)

The following entry point scripts have been consolidated into the single unified entry point: `vscode-ssh-manager` (root directory).

### Archived Files

1. **vscode-ssh-verifier.py**
   - Original CLI-focused entry point
   - Functionality: Full host verification and VSCode server setup
   - Now accessible via: `vscode-ssh-manager --cli verify`
   - Reason for archival: Consolidated into unified entry point

2. **vscode-ssh-gui.py**
   - Original desktop GUI launcher
   - Functionality: Tkinter-based desktop GUI
   - Now accessible via: `vscode-ssh-manager --gui` (or just `vscode-ssh-manager`)
   - Reason for archival: Consolidated into unified entry point

3. **vscode-ssh-web.py**
   - Original web GUI launcher  
   - Functionality: Browser-based web interface
   - Now accessible via: `vscode-ssh-manager --web`
   - Reason for archival: Consolidated into unified entry point

### Migration Notes

**Old Usage → New Usage:**

```bash
# Old way
python scripts/vscode-ssh-verifier.py
python scripts/vscode-ssh-gui.py
python scripts/vscode-ssh-web.py --port 8080

# New way (unified entry point)
python vscode-ssh-manager --cli verify
python vscode-ssh-manager --gui
python vscode-ssh-manager --web --port 8080
```

**Why Consolidate?**

Per Universal Project Enhancement Specification v11.0.0, section "Single Entry Point Consolidation":
- Reduces confusion - one clear entry point for all functionality
- Simplifies maintenance - one file to update instead of three
- Better user experience - consistent interface across all modes
- Easier documentation - single command reference
- Professional appearance - aligns with enterprise software standards

### Recovery

If you need to restore these files:
1. They are preserved in `archive/legacy-entry-points/`
2. All functionality remains available through `vscode-ssh-manager`
3. Git history preserves all previous versions

---

## Legacy Documentation (Previously in root)

### Archived README Files

Documentation has been consolidated to follow best practices:
- **Primary**: README.md (root) - comprehensive project documentation
- **Detailed Docs**: docs/ directory - organized by topic

**Archived files:**
- README-NEW.md → Merged into README.md
- REORGANIZATION-SUMMARY.md → Archived (development artifact)

---

## Why Archive Instead of Delete?

Following software engineering best practices:
1. **Preservation**: Keeps historical context
2. **Recovery**: Easy to restore if needed
3. **Audit Trail**: Clear record of changes
4. **Git History**: Maintains complete version history
5. **Learning**: Shows evolution of the project

---

## See Also

- [Universal Project Enhancement Specification](../docs/PROJECT_SPEC_PROMPT.md)
- [Project README](../README.md)
- [Quick Start Guide](../docs/QUICK-START.md)
