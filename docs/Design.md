# System design

The browser submits HTML forms to Flask. A request-scoped SQLite connection enforces foreign keys. Jinja renders the result after a redirect. The theme preference stays in browser storage.

## UML class diagram

Conceptual domain classes map to the four SQL tables. Operations are implemented by route handlers.

```mermaid
classDiagram
    class User {
      +int id
      +string email
      +bool admin
      +signIn()
    }
    class Item {
      +string kind
      +int cap
      +datetime starts
      +edit()
      +delete()
    }
    class Membership {
      +join()
      +leave()
    }
    class Post {
      +string message
      +publish()
    }
    User "1" --> "0..*" Item : owns
    User "1" --> "0..*" Membership : holds
    Item "1" --> "0..*" Membership : contains
    User "1" --> "0..*" Post : writes
    Item "1" --> "0..*" Post : hosts
```

## UML sequence diagram for registration

```mermaid
sequenceDiagram
    actor Student
    participant Portal as Flask
    participant DB as SQLite
    Student->>Portal: POST join with session token
    Portal->>Portal: Validate session and token
    Portal->>DB: Begin immediate transaction and load event
    alt Started
        Portal-->>Student: Conflict
        Portal->>DB: Roll back on close
    else At capacity
        Portal->>DB: Commit without changes
        Portal-->>Student: Show full message
    else Space available
        Portal->>DB: Insert membership or ignore duplicate
        Portal->>DB: Commit
        Portal-->>Student: Redirect to updated event
    end
```

## Event registration workflow

```mermaid
flowchart TD
    A[Open event] --> B{Started?}
    B -->|Yes| C[Closed]
    B -->|No| D{Already registered?}
    D -->|Yes| E[Offer cancellation]
    E --> F[Remove membership and release seat]
    D -->|No| G{Seat available?}
    G -->|No| H[Display full]
    G -->|Yes| I[Register and recheck inside transaction]
    I --> J[Show updated availability]
```

## Entity relationship diagram

```mermaid
erDiagram
    USERS ||--o{ ITEMS : owns
    USERS ||--o{ MEMBERS : joins
    ITEMS ||--o{ MEMBERS : includes
    USERS ||--o{ POSTS : authors
    ITEMS ||--o{ POSTS : contains
    USERS {
        int id PK
        text name
        text email UK
        text password
        int admin
    }
    ITEMS {
        int id PK
        text kind
        text title
        text place
        text body
        int cap
        text starts
        int owner FK
    }
    MEMBERS {
        int item PK,FK
        int person PK,FK
    }
    POSTS {
        int id PK
        int item FK
        int person FK
        text message
        text created
    }
```

The composite membership key resolves the many-to-many relationship without repeating contact data. Counts derive from membership rows. Items share title, body and owner. For news, place stores the publisher and capacity is zero. Only events have a start timestamp. Only groups host posts. Posts reference the author independently so a former member's contributions remain visible to current members.
