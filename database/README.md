# LogicQuest Database

## Database Information

### Local Database
- **Database Name:** `logicquest_db`
- **Database:** PostgreSQL 19

### Hosted Database (Supabase)
- **Database Name:** `postgres`
- **Database:** PostgreSQL 17.12
- **Supabase Project:** `logicquest`
- **Region:** Mumbai, India (`ap-south-1`)
- **Connection Method:** Session Pooler (IPv4)
- **SSL:** Required

### Backup Information
- **Backup Format:** Plain SQL
- **Backup File:** `logicquest_backup.sql`

## Database Tables

The database contains seven tables:

1. `subjects` – Stores learning subjects.
2. `phases` – Stores learning phases under each subject.
3. `levels` – Stores levels under each phase.
4. `challenges` – Stores Python programming questions.
5. `challenge_examples` – Stores sample inputs and expected outputs.
6. `test_cases` – Stores test cases used to evaluate submitted code.
7. `hints` – Stores hints for programming challenges.

## Database Content

- 1 subject
- 6 phases
- 29 levels
- 290 Python challenges
- 190 sample examples
- 873 test cases
- 580 hints (2 progressive hints for each of the 290 challenges)

## Backup and Restore

The local SQL backup is available in this folder:

`logicquest_backup.sql`

To restore the backup into the local PostgreSQL database, first create a database named `logicquest_db`, then execute:

```bash
psql -U postgres -d logicquest_db -f logicquest_backup.sql
```

**Note:** This command is for restoring the local database. The hosted Supabase database uses the database name `postgres` and has already been migrated.

## Notes

- Challenge difficulty is currently left NULL because it was not specified in the source PDF.
- Challenge status is set to `draft`.
- Sample examples and test cases are proposed based on the problem statements and should be reviewed by the team.

## Hosted Database – Supabase

The LogicQuest database is hosted on Supabase PostgreSQL.

For hosted database connection details, migration instructions, backup and restore steps, security information, and verification results, refer to:

[Supabase Migration Guide](SUPABASE_MIGRATION.md)

The backend team should connect to the hosted database using the Supabase Session Pooler.

Store the database connection string in a local `.env` file. Never commit database credentials to GitHub.

## Database Setup from SQL Scripts

The SQL scripts are located in the `database/scripts/` directory.

### Prerequisites
- PostgreSQL installed
- Access to an empty PostgreSQL database
- `psql` command-line tool

### Execution Order

Run the following scripts in order:

1. `scripts/01_create_tables.sql` – Creates all seven tables, primary keys, foreign keys, constraints, sequences and indexes.
2. `scripts/02_seed_data.sql` – Inserts the LogicQuest database records.
3. `scripts/04_enable_rls.sql` – Enables Row Level Security on all seven tables.

### Example: Local Database Setup

Create an empty database named `logicquest_db`, then run these commands from the `database` directory:

```bash
psql -U postgres -d logicquest_db -f scripts/01_create_tables.sql

psql -U postgres -d logicquest_db -f scripts/02_seed_data.sql

psql -U postgres -d logicquest_db -f scripts/04_enable_rls.sql
```

Enter your PostgreSQL password when prompted.

### Important Notes
- Run these scripts only against a new, empty database.
- Execute the scripts in the specified order.
- Do not run them against an existing database because the objects and records may already exist.
- The seed data script uses PostgreSQL COPY commands and should be executed using `psql`.
- Never commit database passwords, Supabase secret keys or `.env` files to GitHub.
