# IoT Device Repair Management System

## Project Blueprint v1.0

**Document type:** Technical project blueprint\
**Application:** Web-based IoT device repair management\
**Primary identifiers:** MCID and MAC Address\
**Target deployment:** Ubuntu server using Docker Compose

------------------------------------------------------------------------

## 1. Project Overview

IoT Device Repair Management is a web application for recording,
tracking, and reporting repairs of IoT devices installed in factory
environments.

The system provides:

-   Device identification using MCID and MAC Address.
-   QR code and barcode scanning through a mobile or desktop browser.
-   Device registration and lookup.
-   Repair records with problem descriptions and repair actions.
-   Before-and-after photo documentation.
-   Factory and production-line categorization.
-   Repair history for each device.
-   Dashboard statistics and Excel/CSV exports.
-   User authentication and role-based access.

### Core principle

**One device has one identity and can have multiple repair records.**

A repair record is a historical event. A subsequent repair must create a
new record rather than overwrite the previous repair history.

## 2. Goals and Scope

### 2.1 Goals

1.  Identify each device consistently using MCID and MAC Address.
2.  Record repair activities in a structured format.
3.  Preserve photo evidence and repair history.
4.  Search records by device identity, factory, line, date, and status.
5.  Produce filtered repair reports.
6.  Provide access for administrators and technicians.

### 2.2 MVP scope

The first release should include:

-   Login and user roles.
-   Factory and line master data.
-   Device registration and lookup.
-   QR/barcode scanner support.
-   New repair form.
-   Photo upload.
-   Repair history and detail pages.
-   Search and filters.
-   Excel and CSV export.
-   Basic dashboard.

Advanced analytics, notifications, and integrations can be added after
the MVP is stable.

## 3. Users and Roles

  -----------------------------------------------------------------------
  Role                                Responsibilities
  ----------------------------------- -----------------------------------
  Admin                               Manage users, factories, lines,
                                      devices, repair records, and
                                      reports

  Technician                          Find/register devices, create
                                      repair records, update repair
                                      status, and view history
  -----------------------------------------------------------------------

Suggested permissions:

  Feature                          Admin               Technician
  ------------------------- ------------ ------------------------
  View dashboard                     Yes                      Yes
  Scan device                        Yes                      Yes
  Register device                    Yes             Configurable
  Create repair                      Yes                      Yes
  Edit repair                        Yes   Yes, subject to policy
  Delete repair               Restricted                       No
  Export report                      Yes                      Yes
  Manage factory and line            Yes                       No
  Manage users                       Yes                       No

Use soft deletion or a cancellation mechanism for records. Avoid
permanently deleting repair history.

## 4. System Architecture

``` mermaid
flowchart TB
    U[Technician / Admin]
    U --> WEB[Next.js Web Application]
    WEB --> AUTH[Authentication]
    WEB --> SCAN[QR / Barcode Scanner]
    WEB --> API[FastAPI REST API]

    API --> DEV[Device Management]
    API --> REP[Repair Management]
    API --> EXP[Export Service]
    API --> IMG[Photo Management]

    DEV --> DB[(PostgreSQL)]
    REP --> DB
    AUTH --> DB
    EXP --> DB
    IMG --> FS[Photo Storage]
    API --> LOG[Activity Log]
```

### 4.1 Technology stack

  -----------------------------------------------------------------------
  Layer                   Technology              Responsibility
  ----------------------- ----------------------- -----------------------
  Frontend                Next.js                 Responsive web
                                                  interface

  Backend                 FastAPI                 REST API and business
                                                  logic

  Database                PostgreSQL              Device, repair, and
                                                  user data

  Scanner                 ZXing or equivalent     QR and barcode scanning
                          browser library         

  Photo storage           Local Docker volume     Repair photo files
                          initially               

  Export                  openpyxl and Python CSV Excel and CSV reports

  Deployment              Docker Compose          Container orchestration

  Authentication          JWT                     User sessions and API
                                                  authorization
  -----------------------------------------------------------------------

Keep the MVP as a modular monolith. Do not introduce microservices,
Kubernetes, or Redis unless a demonstrated requirement justifies them.

## 5. Business Workflow

``` mermaid
flowchart TD
    A[Device has a problem] --> B[Technician opens Repair App]
    B --> C[Scan MCID / MAC Address]
    C --> D{Device found?}
    D -->|Yes| E[Show device information and history]
    D -->|No| F[Register new device]
    F --> E
    E --> G[Take before-repair photo]
    G --> H[Confirm Factory and Line]
    H --> I[Enter problem details]
    I --> J[Enter repair action]
    J --> K[Take after-repair photo]
    K --> L[Submit repair]
    L --> M[(Save to PostgreSQL)]
    M --> N[Repair History]
    N --> O[Dashboard and Export]
```

### 5.1 Workflow rules

1.  Technician scans the device or enters its identity manually.
2.  The system searches by MCID or MAC Address.
3.  If the device exists, show its registered information and repair
    history.
4.  If the device does not exist, allow registration according to the
    configured policy.
5.  Capture the before-repair photo.
6.  Confirm factory and line.
7.  Enter the problem category and description.
8.  Enter the repair action and optional replaced component.
9.  Capture the after-repair photo when available.
10. Submit the repair record.
11. The system stores the repair and makes it available in history and
    reports.

## 6. Business Rules and Validation

-   MCID must be unique when present.
-   MAC Address must be unique when present.
-   The selected line must belong to the selected factory.
-   A device must not be duplicated when it is scanned again.
-   A device can have multiple repair records.
-   Each repair record must reference one device.
-   Each repair record must have a repair date, problem description, and
    status.
-   Photo files must be validated by file type and size.
-   The technician identity should be derived from the authenticated
    user, not trusted from arbitrary client input.
-   Status changes should be recorded in the activity log.
-   Repair history should be preserved.
-   If device identity can change, identity changes must be audited
    rather than silently overwriting the old value.

### Suggested identity policy

For the initial version, require both MCID and MAC Address for a fully
registered device if both are available on the hardware. If some devices
do not have one of these identifiers, allow a documented exception
rather than using fake values. Enforce uniqueness on non-null
identifiers.

## 7. Database Design

The database consists of seven core tables.

### 7.1 Entity Relationship Diagram

``` mermaid
erDiagram
    FACTORIES ||--o{ LINES : contains
    FACTORIES ||--o{ DEVICES : owns
    LINES ||--o{ DEVICES : locates
    DEVICES ||--o{ REPAIRS : has
    REPAIRS ||--o{ REPAIR_PHOTOS : contains
    USERS ||--o{ REPAIRS : performs
    USERS ||--o{ ACTIVITY_LOGS : generates

    FACTORIES {
        uuid id PK
        varchar name
        varchar code
        timestamp created_at
    }

    LINES {
        uuid id PK
        uuid factory_id FK
        varchar name
        varchar code
        timestamp created_at
    }

    DEVICES {
        uuid id PK
        varchar mcid UK
        varchar mac_address UK
        uuid factory_id FK
        uuid line_id FK
        varchar status
        timestamp created_at
        timestamp updated_at
    }

    REPAIRS {
        uuid id PK
        uuid device_id FK
        uuid technician_id FK
        date repair_date
        varchar problem_category
        text problem
        text repair_action
        varchar component_replaced
        varchar status
        timestamp created_at
        timestamp updated_at
    }

    REPAIR_PHOTOS {
        uuid id PK
        uuid repair_id FK
        varchar photo_type
        varchar file_path
        varchar original_filename
        timestamp created_at
    }

    USERS {
        uuid id PK
        varchar username UK
        varchar password_hash
        varchar role
        boolean is_active
        timestamp created_at
    }

    ACTIVITY_LOGS {
        uuid id PK
        uuid user_id FK
        varchar action
        text description
        timestamp created_at
    }
```

### 7.2 Table descriptions

  Table             Purpose
  ----------------- --------------------------------------------------------
  `factories`       Factory master data
  `lines`           Production lines belonging to a factory
  `devices`         Unique device identity and current registered location
  `repairs`         One row per repair event
  `repair_photos`   Photo metadata and storage paths
  `users`           Application users and roles
  `activity_logs`   Audit trail of important user actions

### 7.3 Example device data

  MCID      MAC Address         Factory     Line
  --------- ------------------- ----------- ---------
  MCID001   AA:BB:CC:11:22:33   Factory A   Line 01
  MCID002   AA:BB:CC:11:22:34   Factory A   Line 02
  MCID003   AA:BB:CC:11:22:35   Factory B   Line 01

### 7.4 Example repair history

  Repair ID   MCID      Problem                    Status
  ----------- --------- -------------------------- -----------
  REP001      MCID001   Device will not power on   Completed
  REP002      MCID001   MQTT disconnected          Completed
  REP003      MCID002   Sensor error               Pending

MCID001 has two repair records while remaining one device in the
`devices` table.

## 8. Repair Form Specification

The form should be divided into four sections.

### 8.1 Device Identification

  Field         Input type           Required
  ------------- -------------------- ----------
  MCID          Scanner / text       Yes
  MAC Address   Scanner / text       Yes
  Factory       Dropdown             Yes
  Line          Dependent dropdown   Yes

### 8.2 Repair Documentation

  Field                 Input type     Required
  --------------------- -------------- ----------------------------
  Photo Before          Image upload   Recommended / configurable
  Problem Category      Dropdown       Yes
  Problem Description   Textarea       Yes

Suggested problem categories:

-   Hardware Failure
-   Firmware / Software
-   Network / Communication
-   Power Supply
-   Sensor Failure
-   Physical Damage
-   Other

### 8.3 Repair Action

  Field                Input type                   Required
  -------------------- ---------------------------- ----------
  Repair Action        Textarea                     Yes
  Component Replaced   Text                         No
  Photo After          Image upload                 No
  Technician           From authenticated session   Yes

### 8.4 Repair Status

  Status             Meaning
  ------------------ -----------------------------
  Pending            Waiting for repair
  In Progress        Repair is ongoing
  Completed          Repair is finished
  Failed             Repair was unsuccessful
  Need Replacement   Device requires replacement

A repair should only be marked Completed after the technician confirms
the repair result.

## 9. Scanner Design

The browser scanner should support:

-   QR Code.
-   Common 1D barcode formats required by the factory.
-   Camera permission handling.
-   Manual entry fallback.
-   Duplicate scan prevention.
-   Lookup by MCID or MAC Address.

### Suggested QR payload

A simple text payload is sufficient:

``` text
MCID=MCID001
MAC=AA:BB:CC:11:22:33
```

The scanner parses the payload and sends the identifiers to the backend
lookup endpoint.

**Important:** A browser cannot reliably read a device's
network-interface MAC Address directly. The QR code or barcode should
contain the registered MCID and MAC Address, or the technician should
enter them manually.

## 10. API Endpoint Design

Use the versioned prefix `/api/v1`.

  Method   Endpoint                  Purpose
  -------- ------------------------- -------------------------
  POST     `/auth/login`             Login
  GET      `/dashboard/summary`      Dashboard statistics
  GET      `/devices`                List and search devices
  POST     `/devices`                Register device
  GET      `/devices/{id}`           Device details
  GET      `/devices/lookup`         Lookup by MCID or MAC
  PUT      `/devices/{id}`           Update device
  GET      `/devices/{id}/repairs`   Device repair history
  POST     `/repairs`                Create repair record
  GET      `/repairs`                List and filter repairs
  GET      `/repairs/{id}`           Repair details
  PATCH    `/repairs/{id}`           Update repair
  POST     `/repairs/{id}/photos`    Upload repair photo
  GET      `/reports/repairs`        Report data
  GET      `/reports/export`         Export Excel or CSV
  GET      `/factories`              List factories
  POST     `/factories`              Create factory
  GET      `/factories/{id}/lines`   List factory lines
  POST     `/factories/{id}/lines`   Create line

### 10.1 Example repair request

``` json
{
  "mcid": "MCID001",
  "mac_address": "AA:BB:CC:11:22:33",
  "factory_id": "factory-uuid",
  "line_id": "line-uuid",
  "repair_date": "2026-12-31",
  "problem_category": "hardware_failure",
  "problem": "Device cannot power on",
  "repair_action": "Replaced the power supply",
  "status": "completed"
}
```

The example is illustrative. In implementation, the API should resolve
the device using its registered ID and validate that the submitted
factory and line match the intended device or an explicitly authorized
location update.

Upload images using `multipart/form-data`, not Base64 embedded in JSON.

## 11. Frontend Page Structure

### 11.1 Navigation

-   Dashboard
-   Scan & New Repair
-   Device Registry
-   Repair Records
-   Repair History
-   Reports
-   Factory & Line
-   User Management
-   Settings

### 11.2 URL routes

``` text
/login
/dashboard

/devices
/devices/new
/devices/[id]
/devices/[id]/history

/repairs
/repairs/new
/repairs/[id]
/repairs/[id]/edit

/reports
/factories
/users
/settings
```

### 11.3 Main pages

**Dashboard** - Total registered devices. - Total repair records. -
Completed repairs. - Pending and in-progress repairs. - Repair count by
factory and line. - Recent repair activity.

**Device Registry** - Search by MCID or MAC Address. - Filter by
factory, line, and device status. - View device details and repair
history. - Register and edit device information.

**New Repair** - Scan or search device. - Show device identity. -
Capture before-repair photo. - Enter problem and repair action. -
Capture after-repair photo. - Set repair status and submit.

**Repair History** - Search and filter records. - View repair detail and
photos. - See all repairs associated with a device.

**Reports** - Date range filters. - Factory and line filters. - Status
filters. - MCID and MAC Address search. - Excel and CSV export.

## 12. Project Folder Structure

Use a monorepo so frontend, backend, and deployment configuration are
managed together.

``` text
iot-repair-management/
│
├── frontend/
│   ├── app/
│   │   ├── login/
│   │   ├── dashboard/
│   │   ├── devices/
│   │   ├── repairs/
│   │   ├── reports/
│   │   ├── factories/
│   │   └── users/
│   ├── components/
│   │   ├── scanner/
│   │   ├── devices/
│   │   ├── repairs/
│   │   ├── dashboard/
│   │   └── common/
│   ├── lib/
│   └── package.json
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── core/
│   │   └── main.py
│   ├── migrations/
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
│
├── storage/
│   └── repair-photos/
│
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

### Folder responsibilities

  Folder           Responsibility
  ---------------- ---------------------------------
  `models`         Database models
  `schemas`        Request and response validation
  `repositories`   Database access
  `services`       Business logic
  `api`            HTTP endpoints
  `migrations`     Database schema migrations
  `tests`          Automated tests

## 13. Docker Deployment Blueprint

The initial deployment uses three services:

1.  Next.js frontend.
2.  FastAPI backend.
3.  PostgreSQL database.

Example `docker-compose.yml`:

``` yaml
services:
  frontend:
    build: ./frontend
    container_name: iot-repair-frontend
    restart: unless-stopped
    ports:
      - "8085:3000"
    depends_on:
      - backend

  backend:
    build: ./backend
    container_name: iot-repair-api
    restart: unless-stopped
    environment:
      DATABASE_URL: ${DATABASE_URL}
      SECRET_KEY: ${SECRET_KEY}
      PHOTO_STORAGE: /app/storage
    volumes:
      - repair_photos:/app/storage
    depends_on:
      db:
        condition: service_healthy

  db:
    image: postgres:17-alpine
    container_name: iot-repair-db
    restart: unless-stopped
    environment:
      POSTGRES_DB: iot_repair
      POSTGRES_USER: iot_repair
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - repair_db:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U iot_repair -d iot_repair"]
      interval: 10s
      timeout: 5s
      retries: 5

volumes:
  repair_db:
  repair_photos:
```

Example `.env.example`:

``` dotenv
DB_PASSWORD=replace_with_strong_password
DATABASE_URL=postgresql+psycopg://iot_repair:replace_with_strong_password@db:5432/iot_repair
SECRET_KEY=replace_with_long_random_secret
```

Do not commit real `.env` secrets to Git. The backend should not expose
PostgreSQL to the public network. Check port availability before
deployment.

## 14. Security and Data Protection

  Area             Implementation
  ---------------- ---------------------------------------------------
  Authentication   JWT access token
  Password         Argon2 password hashing
  Authorization    Role-based access control
  API              Request validation and controlled error responses
  Photo            File type, size, and content validation
  Database         Unique constraints and foreign keys
  Audit            Activity log
  Backup           PostgreSQL and photo storage
  Network          HTTPS through reverse proxy or Cloudflare Tunnel

Additional requirements:

-   Restrict upload size and accepted image formats.
-   Generate safe server-side filenames.
-   Do not trust file extensions alone.
-   Protect repair photos from unauthorized access.
-   Back up photo storage and database together.
-   Test restoration, not only backup creation.
-   Record important changes to device identity and repair status.

## 15. Reporting and Export

Recommended export columns:

    No. Field
  ----- --------------------
      1 Repair ID
      2 MCID
      3 MAC Address
      4 Factory
      5 Line
      6 Repair Date
      7 Problem Category
      8 Problem
      9 Repair Action
     10 Component Replaced
     11 Technician
     12 Status

Supported filters:

-   Start and end date.
-   Factory.
-   Line.
-   Repair status.
-   MCID.
-   MAC Address.
-   Problem category.

Recommended formats:

-   `.xlsx` for spreadsheet reports.
-   `.csv` for portable data exchange.

Photo files should remain in photo storage. The export may include photo
references or URLs when access permissions allow.

## 16. Development Roadmap

### Phase 1 --- Foundation

-   Create repository.
-   Set up Next.js and FastAPI.
-   Set up PostgreSQL and migrations.
-   Implement login and user roles.
-   Implement Factory and Line master data.

### Phase 2 --- Core Repair System

-   Device registration.
-   MCID and MAC lookup.
-   QR and barcode scanner.
-   Repair form.
-   Photo upload.
-   Repair history.

### Phase 3 --- Dashboard and Reporting

-   Dashboard statistics.
-   Search and filters.
-   Excel export.
-   CSV export.
-   Device repair timeline.

### Phase 4 --- Production Readiness

-   Audit logs.
-   Database and photo backup.
-   API and frontend testing.
-   Security hardening.
-   Ubuntu Docker deployment.

### Phase 5 --- Advanced Features

-   Factory-level repair analytics.
-   Line-level failure analysis.
-   Repair frequency reports.
-   Device lifecycle tracking.
-   Notifications.

## 17. Acceptance Criteria

  Test case                  Expected result
  -------------------------- ----------------------------------------------------
  Scan registered MCID       Existing device is found
  Scan registered MAC        Existing device is found
  Scan new device            Registration flow is available according to policy
  Scan same device again     No duplicate device is created
  Submit repair              Repair record is saved
  Upload photo               Photo can be viewed by authorized users
  Repair same device again   A new history record is created
  Search MCID                Related device and repair records are found
  Filter factory             Results match the selected factory
  Export Excel               Exported data matches selected filters
  Technician login           Technician permissions are enforced
  Admin login                Admin permissions are enforced

## 18. Recommended MVP Decisions

The following are proposed defaults and should be confirmed before
implementation:

  -----------------------------------------------------------------------
  Topic                               Proposed default
  ----------------------------------- -----------------------------------
  Device identity                     MCID and MAC Address, both unique
                                      when present

  Factory and Line                    Multiple factories, each with
                                      multiple lines

  Photos                              Before photo recommended; after
                                      photo optional

  Device registration                 Allow registration during repair if
                                      device is not found, subject to
                                      permission

  Repair history                      Multiple repair records per device

  Deployment                          Ubuntu Homelab with Docker Compose

  Frontend                            Next.js

  Backend                             FastAPI

  Database                            PostgreSQL

  Export                              Excel and CSV

  User roles                          Admin and Technician
  -----------------------------------------------------------------------

## 19. Implementation Order

Recommended development order:

1.  Confirm identity and registration rules.
2.  Create database models and migrations.
3.  Implement authentication and roles.
4.  Implement factory and line endpoints.
5.  Implement device registration and lookup.
6.  Implement repair creation and status updates.
7.  Implement photo upload and protected retrieval.
8.  Implement repair history and detail pages.
9.  Implement scanner integration.
10. Implement dashboard and exports.
11. Add tests, backup procedures, and deployment documentation.

## 20. Definition of Done

The MVP is ready for pilot use when a technician can:

1.  Log in.
2.  Scan or manually enter a device identity.
3.  Find an existing device or register a new one.
4.  Record factory and line information.
5.  Capture and upload repair photos.
6.  Enter the problem and repair action.
7.  Submit a repair record.
8.  Reopen the device and see its complete repair history.
9.  Search and filter repair records.
10. Export filtered repair data to Excel or CSV.

------------------------------------------------------------------------

**End of Blueprint --- IoT Device Repair Management System v1.0**
