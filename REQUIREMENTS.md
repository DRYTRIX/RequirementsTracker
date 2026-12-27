# Requirements — Python/Flask + Postgres Requirements Manager (Docker)

**Version:** 3.0
**Owner:** Product & Engineering
**Date:** 2025-08-19
**Status:** Draft

---

## 1. Purpose & Vision

The application provides a simple, clean, and user‑friendly way for teams to manage software requirements across multiple projects. It runs inside **Docker**, uses **Flask** for the frontend (server‑side rendered templates), and stores data in **PostgreSQL**. Requirements are expressed in **Gherkin** format (Given/When/Then) to encourage clarity and testability.

---

## 2. Goals

* Allow users to log in using just a **username** (no password).
* Manage multiple **projects** and their requirements.
* Provide an editor and preview for writing requirements in **Gherkin**.
* Offer search, tagging, filtering, and status management.
* Maintain version history of requirements.
* Enable import/export in `.feature`, CSV, and Markdown formats.
* Deliver a clean, readable, and intuitive interface with minimal clicks.

---

## 3. Non‑Goals

* No REST API in v1 (application is purely server‑rendered HTML).
* No advanced user management (e.g., SSO, password security, RBAC).
* No CI/CD test execution integrations.
* No workflow automation beyond simple requirement statuses.

---

## 4. Key Personas

* **Author**: Creates and edits Gherkin requirements.
* **Reviewer**: Reads and comments, updates statuses.
* **Viewer**: Consumes requirements without editing (all users can be Authors in v1).

---

## 5. Functional Features

### 5.1 Authentication

* Login page with a username text field.
* Username is stored in the session cookie.
* Session expires after 24 hours (configurable).
* Banner warning users: “This login is not secure. Do not store sensitive information.”

### 5.2 Project Management

* Create new projects with name, key, description, status (active/archived), color, and icon.
* Edit project details.
* Archive projects without deleting requirements.
* List projects in a sidebar for quick switching.

### 5.3 Requirements Management

* Create/edit requirements with fields:

  * Title
  * Gherkin steps (multi‑line text)
  * Tags
  * Status (Draft, In Review, Approved, Deprecated)
  * Priority
  * Owner
* Optional grouping under “Features” (with Background text).
* Split view editor with syntax highlighting and live preview.
* Version history with diffs and restore option.

### 5.4 Comments

* Add threaded comments per requirement.
* Show author username and timestamp.

### 5.5 Search & Filters

* Full‑text search over titles, tags, and Gherkin steps.
* Filter by project, tag, status, or owner.

### 5.6 Import/Export

* Import `.feature` files, CSV, or Markdown.
* Export to `.feature`, CSV, Markdown, or PDF.

### 5.7 Traceability

* Link requirements to each other with types: relates‑to, depends‑on, duplicates.
* Show incoming and outgoing links on the requirement page.

### 5.8 Activity Log

* Record user actions (project created, requirement updated, comment added).
* Display history per requirement and global activity feed.

---

## 6. Gherkin Examples

### Login

```gherkin
Feature: Basic login
  Scenario: Start a session
    Given I am on the login page
    When I enter the username "alex"
    Then I am logged in
    And I see "alex" in the header
```

### Requirement Creation

```gherkin
Feature: Author requirements
  Scenario: Create a requirement
    Given I am in project "Payments"
    When I create a requirement with title "Refund non‑member"
    And I enter Gherkin steps
      """
      Scenario: Refund non‑member
        Given a guest user with a completed order
        When the user requests a refund within 30 days
        Then the system issues a refund
      """
    Then the requirement is saved with status Draft
```

### Version History

```gherkin
Feature: Versioning
  Scenario: Restore an old version
    Given a requirement with multiple versions
    When I open the version history
    Then I can view diffs
    And I can restore a previous version
```

---

## 7. Data Model (PostgreSQL)

### Entities

* **users**: `id`, `username`, `created_at`, `last_login_at`
* **projects**: `id`, `name`, `key`, `description`, `status`, `color`, `icon`, `created_at`, `updated_at`
* **requirements**: `id`, `project_id`, `title`, `gherkin_text`, `status`, `priority`, `owner_user_id`, `tags[]`, `created_at`, `updated_at`, `version`
* **requirement\_versions**: `id`, `requirement_id`, `version`, `gherkin_text`, `title`, `metadata`, `created_at`
* **comments**: `id`, `requirement_id`, `author_user_id`, `text`, `created_at`
* **links**: `id`, `from_requirement_id`, `to_requirement_id`, `type`, `created_at`
* **activity\_log**: `id`, `actor_user_id`, `entity_type`, `entity_id`, `action`, `metadata`, `created_at`

### Indexing

* GIN index on tags and full‑text search.
* BTREE on project foreign keys.

---

## 8. Application Design (Flask)

### Routing

* `/login` (GET/POST)
* `/logout` (POST)
* `/projects` (list)
* `/projects/new` (GET/POST)
* `/projects/<id>` (detail + requirements)
* `/projects/<id>/edit` (GET/POST)
* `/requirements/<id>` (detail)
* `/requirements/<id>/edit` (GET/POST)
* `/requirements/<id>/history` (view versions)
* `/requirements/<id>/restore/<version>` (POST)
* `/requirements/<id>/comments` (POST)
* `/search` (GET)
* `/projects/<id>/import` (GET/POST)
* `/projects/<id>/export/<format>` (GET)

### Templates

* `base.html` with nav bar and sidebar.
* `projects/list.html`, `projects/detail.html`.
* `requirements/detail.html`, `requirements/form.html`, `requirements/history.html`.
* `auth/login.html`.

---

## 9. UI/UX Requirements

* Sidebar navigation with project list.
* Table/list views for requirements.
* Split editor with live preview.
* Dark/light themes.
* Keyboard shortcuts (Ctrl+S save, / search).
* Responsive layout for tablet use.
* Accessibility: WCAG 2.1 AA.

---

## 10. Deployment (Docker)

* `Dockerfile` for Flask app with Gunicorn.
* `docker-compose.yml` for local dev with services:

  * `app` (Flask)
  * `db` (Postgres)
  * `migrate` (Alembic/Flask‑Migrate)
* Volumes for DB persistence.
* Healthchecks for app and DB.

---

## 11. Security Notes

* Username‑only login is insecure for production.
* Session cookies: HttpOnly, Secure, SameSite=Lax.
* CSRF tokens for POST requests.
* Input validation and sanitization.
* Import size limits and validation for `.feature` and CSV files.

---

## 12. Observability

* Structured logs with user, route, latency.
* Error logs with stack traces.
* `/health` endpoint for readiness checks.

---

## 13. Testing & QA

* Unit tests for Flask routes and database models.
* Integration tests with temporary Postgres container.
* Gherkin parsing validation tests.
* Snapshot tests for rendered requirement pages.
* Linting: black, flake8/ruff.

---

## 14. Risks

* Username login allows impersonation.
* Concurrent edits may cause overwrites (optimistic locking required).
* Gherkin import may fail on malformed files.

---

## 15. Acceptance Criteria

* User can log in with username only.
* User can create/edit projects.
* User can create/edit requirements in Gherkin with preview.
* Search returns correct results.
* Version history displays diffs and allows restore.
* Export produces valid `.feature` file.

---

## 16. Future Enhancements

* OAuth/SSO authentication.
* REST API for integrations.
* Rich reporting and dashboards.
* Role‑based access.
* Test management integrations.

---

## 17. Example Gherkin Template

```gherkin
Feature: Refund processing
  Background:
    Given a completed order

  Scenario Outline: Refund request
    When the user requests a refund <days> days after purchase
    Then the result should be <outcome>

    Examples:
      | days | outcome   |
      | 5    | approved  |
      | 40   | rejected  |
```

---
