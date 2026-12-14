# IR-eof-newline

Require exactly one final newline for SQL text at the document end, preserving psql command regions.

- **Auto-Fixable**: Yes
- **Enabled by Default**: No
- **Category**: General Rules
- **Commit Profile**: No
- **MyBatis Safe**: No
- **Trellis Safe**: No
- **Configuration Options**:
  - `enabled`: `false`

#### ❌ Violating Example #1
```sql
SELECT * FROM users;
```

####  Correct Example #1
```sql
SELECT * FROM users;

```

#### ❌ Violating Example #2
```sql
SELECT * FROM users;



```

####  Correct Example #2
```sql
SELECT * FROM users;

```
