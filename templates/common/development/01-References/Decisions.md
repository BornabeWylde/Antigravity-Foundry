# 🧭 Architecture & Product Decisions (ADR-Lite)

*On-demand reference (`0` always-on tokens). Read before changing core boundaries, storage schemas, IPC protocols, or platform adapters so locked decisions are never reversed during debugging ("No Strategy Whiplash").*

| ID | Date | Decision | Status | Why & Rejected Alternatives |
| :--- | :---: | :--- | :---: | :--- |
| `ADR-001` | `YYYY-MM-DD` | Pure platform-agnostic core separated from thin OS/UI/host adapter | `Locked` | Keeps domain rules unit-testable in milliseconds and avoids rewrites when adding new OSes or frontends. |

---

## 📝 Decision Notes *(Optional Deep Context)*

<!-- Add short sections (`### ADR-00X — Title`) only when a table cell needs extra protocol, timing, or migration detail. -->
