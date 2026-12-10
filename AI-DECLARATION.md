---
version: "0.1.2"
level: copilot
processes:
  design: pair
  implementation: copilot
  testing: copilot
  documentation: copilot
  review: assist
  deployment: copilot
---

# AI Declaration

This file follows the [AI Declaration Standard v0.1.2](https://ai-declaration.md/en/0.1.2/).

## Notes

MQTT Connection State Monitor is written with [Claude](https://claude.ai) through Claude Code. Claude writes most of the code, tests and documentation and asks the maintainer before decisions. The maintainer decides what gets built, reviews every change and tests it on a live Home Assistant instance before a release.

### How AI is used

- **Design (pair):** The maintainer and Claude work out the approach together; the maintainer makes the call.
- **Implementation (copilot):** Claude writes the code and asks for approval before larger changes.
- **Testing (copilot):** Claude writes the automated checks and tests. CI runs them on every change, and the maintainer tests each release by hand.
- **Documentation (copilot):** Claude drafts the README, CHANGELOG and release notes; the maintainer checks them.
- **Review (assist):** Claude looks for bugs in changes on request; the maintainer reviews every pull request.
- **Deployment (copilot):** Claude prepares releases. Nothing is merged, tagged or published without the maintainer's approval.

### Contributions

AI-assisted contributions are welcome. Please say so in the pull request; you stay responsible for what you submit. See [CONTRIBUTING.md](CONTRIBUTING.md).
