# Campus Connect | Software requirements specification 1.0

## Purpose and student needs

This analysis derives from the project brief and design assumptions. No interviews or survey results are claimed.

| Stakeholder | Need | Priority | Requirement |
|---|---|---|---|
| New student | Find relevant opportunities without checking several chats | High | FR2 |
| Commuter | Confirm a place before travelling and release it if plans change | High | FR3 |
| Study leader | Control group size and share revision questions | High | FR4 |
| Faculty coordinator | Correct outdated notices and inspect attendance registrations | High | FR5 |
| Returning student | Retrieve previous choices quickly on a phone | Medium | FR6 |

Validate with students from different years. Ask each to locate a workshop, cancel a booking and join a revision circle without assistance. Record task completion, elapsed time and where they hesitate. Ask coordinators whether group leaders need email visibility and whether notices should expire.

## Functional acceptance criteria

| ID | Required behaviour | Verification |
|---|---|---|
| FR1 | Sign-up creates a student. Reject duplicate email and passwords below eight characters. Require authentication for content. | test_auth, repeat signup manually |
| FR2 | Search titles, locations and descriptions within a section or across the overview. Empty results show a message. | Search for SQL, then an unknown term |
| FR3 | Accept a future event registration once per user within capacity. Cancellation frees a place. Close registration at start time. | test_seats, manual check at start time |
| FR4 | Group creator occupies one seat and can edit or delete. Members may post and leave. Owner remains until deletion. Administrators can moderate by managing groups. | test_group, demo walkthrough |
| FR5 | Only administrators publish, edit and delete events and notices. Organizers can inspect rosters. | test_permissions, test_notice, inspect list |
| FR6 | My space displays joined and owned items. Retain light or dark preference across reloads. | Manual browser test |

## Quality requirements and boundaries

- Protect passwords with salted hashes. Require a session token on POST requests. Check roles on the server. Escape user content in templates.
- Maintain capacity during concurrent writes through SQLite transaction locking and unique membership keys.
- Target phone and desktop layouts without page-level horizontal scrolling at 375 and 1280 pixels. Use labelled fields and keyboard-operable controls.
- Store local time in UTC+05:30. Use a single local database. Refresh pages for updates.
- University SSO, email delivery, attendance verification, payments and real-time messaging are outside this version.

## Exceptions and recovery

An invalid session token returns 400. Reload before resubmitting. Unauthorized operations return 403. Missing records return 404. A stale attempt to change a started event returns 409. A full item shows a capacity warning. Administrators must keep capacity at least equal to the roster count.
