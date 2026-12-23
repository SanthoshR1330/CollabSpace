# CollabSpace

A console-based real-time collaborative document editing backend, built with Python 3.13, SQL Server and pyodbc.

## Features
- Merges edits made at the same time
- Shows who is in each document
- Closes sessions with no activity for 2 minutes (checked every 30 seconds)
- Keeps a history of every insert and delete
- Saves and restores document snapshots

## ER diagram

```mermaid
erDiagram
    User ||--o{ Document : owns
    User ||--o{ Session : opens
    Document ||--o{ Session : has
    Document ||--o{ EditOperation : records
    Session ||--o{ EditOperation : makes
    Document ||--o{ DocumentSnapshot : has
```

## Project layout
| Folder | Contents |
|---|---|
| `entity` | Entity classes, including Insert and Delete operations |
| `dao` | Service interface, implementations, merge, analytics, pipeline |
| `exception` | Custom errors |
| `util` | Settings reader and database connection |
| `main` | Console dashboard and menu |
| `tests` | Unit tests |
| `sql` | Database scripts |

## Setup
1. Install Python 3.13, SQL Server and ODBC Driver 18.
2. Run `sql/schema.sql`, then `sql/sample_data.sql` (once).
3. Create `config.ini` in the project folder:

```ini
[database]
server = YOUR_SERVER_NAME
port =
database = CollabSpaceDB
username =
password =
```

Leave `username` and `password` empty for Windows Authentication.

4. Install the packages:

```bash
python -m venv venv
venv\Scripts\activate
pip install pyodbc pytest
```

## Run
```bash
python -m main.main_module
python -m pytest -v
```

In the app, press Ctrl+C to leave the live dashboard and open the menu.

## Known limitations
- Editors are simulated.
- Section locks are kept in memory, and their positions do not move as text changes.
- The 300 ms latency test (TC10) runs in memory, without the database.
