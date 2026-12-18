# Migration rules

1. Every schema change is an Alembic migration. Never change tables by hand or with
   `metadata.create_all()`.
2. Never edit a migration that has been merged. Add a new one.
3. One concern per migration, so each is easy to review.
4. Every migration has a working `downgrade()`.
5. Migrations must be backward-compatible: the previous version of the app must still work
   against the new schema, so a rollback is safe (pack section 4.5). To remove or rename a
   column: first add the new one and deploy, later drop the old one (expand, then contract).
6. New NOT NULL columns on existing tables need a default or a backfill step.
7. Test with `alembic upgrade head`, then `alembic downgrade base`, then `upgrade head` again
   (the test suite does this).
8. Review generated (autogenerate) output line by line before committing. It is a draft.
9. Local development only: `docker compose down -v` gives a fresh database. Staging and
   production are never reset.