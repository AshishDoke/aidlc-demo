# <ID> <Title>: Plan

<!-- Only on routes without DESIGN (for example `quick`): the engine requires this section. Delete it otherwise. -->
## Affected files
| Path | Change | Why |
|---|---|---|
| app/src/... | create / modify | <reason> |

## Tasks
### Groundwork
- **T1**: <title> (covers AC1)
  - [ ] <step>
  - [ ] <test to write>

### US1 (P1): <story name>
- **T2**: <title> (covers AC2, AC3)
  - [ ] <step>
  - [ ] add test for AC3 boundary (<example>)

## Plan data
```aidlc-plan
{
  "tasks": [
    {"id": "T1", "title": "<title>", "covers": ["AC1"]},
    {"id": "T2", "title": "<title>", "covers": ["AC2", "AC3"]}
  ],
  "allowed_files": [
    "app/src/LeaveTracker.Api/**",
    "app/tests/LeaveTracker.Tests/**"
  ],
  "test_command": "dotnet test app/LeaveTracker.sln"
}
```
