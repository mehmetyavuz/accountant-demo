# Accountant Demo

A small-business bookkeeping app built with Django: income and expenses, a daily
cash report, payroll from attendance records, and a project pipeline.

It is the public demo of a system that has run in production for a small company
since 2018. Every visitor gets a private, pre-filled workspace with one click; no
sign-up, and nothing a visitor does is visible to anyone else. The interface is
available in Turkish and English.

## What it does

| Screen | Contents |
|---|---|
| Günlük Kasa (cash) | Income vs. expense per day or month, running balance, margin |
| Gelirler / Giderler | Totals against the previous period, category breakdown, a day × category heat table |
| Bordro (payroll) | Pay per employee from clock-in/out records: absences, short days, overtime, bonuses, advances |
| Projeler (projects) | Four-stage board: meeting → offer → in progress → delivered |

Data entry goes through a Django admin that is scoped to the visitor's workspace.

## How it is built

### Per-visitor workspaces

"Start demo" creates a throwaway user, a `Workspace` bound to it one-to-one, and
about 2,000 rows of generated data. Every business model carries a `workspace`
foreign key with `CASCADE`, so deleting the user removes everything in one call.

- **Isolation lives in one place.** `demo.admin.WorkspaceAdmin` scopes list and
  detail queries, ownership of new rows, foreign-key choices and list filters.
  Reports go through `Model.objects.for_workspace(...)`.
- **The demo user is not a superuser.** It belongs to a group with permissions on
  the seven business models only. User management is not registered in the admin,
  and the password-change view is disabled.
- **Cleanup does not depend on logout.** Workspaces are deleted on logout, after
  `DEMO_IDLE_MINUTES` without activity (swept whenever a new demo starts), and
  when `DEMO_MAX_WORKSPACES` is reached (least recently seen goes first). The
  database sits on the container's ephemeral disk, so a restart clears it too.
- **Starting a demo requires a POST**, so crawlers do not create workspaces.

### Reports are queries

Income and expenses are rows in one `Transaction` table with a `Category`.
The category pivots, the cash report and the running balance are all derived at
query time (`muhasebe/reports.py`); there are no summary tables and no signals to
keep in sync. Salary advances show up as an expense under a system category
without being stored twice.

### Payroll is a pure function

`Personel/payroll.py` documents the rules at the top of the file and exposes
`compute_row`, which takes plain values and needs no database. The monthly report
runs a fixed four queries regardless of headcount.

### Two languages

Turkish is the source language; English lives in `locale/en`. The language follows
the browser's `Accept-Language` header and can be switched in the interface.
Numbers and currency are formatted per language, and the sample data (category
names, descriptions) is generated in the language the demo was started in.
`tools/translations_en.py` holds the translations and fails if any string is
left untranslated.

### Front end

Server-rendered templates, one stylesheet and one dependency-free script that
draws the SVG charts (`static/js/charts.js`). No CSS or JS framework, no build
step, no external requests.

## Running it

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
DJANGO_DEBUG=True .venv/bin/python manage.py migrate
DJANGO_DEBUG=True .venv/bin/python manage.py runserver
```

Or with Docker:

```bash
docker build -t accountant-demo .
docker run --rm -p 8000:8000 -e DJANGO_DEBUG=True accountant-demo
```

Configuration is by environment variable; see [.env.example](.env.example).

## Tests

```bash
DJANGO_DEBUG=True .venv/bin/python manage.py test
```

The suite covers the payroll rules, the reports, the workspace lifecycle, and
isolation: for every model, one visitor cannot list, open, change or delete
another visitor's rows through the admin, and reports do not leak.

## Layout

```
config/     settings, URLs
demo/       workspaces: lifecycle, admin isolation, data generator, periods
muhasebe/   categories, transactions, projects and their reports
Personel/   employees, attendance, advances, bonuses and payroll
templates/  page shell, landing page, admin branding
locale/     English message catalogue
tools/      translation maintenance script
static/     stylesheet, chart script
```

All names, companies and amounts in the demo data are fictional.
