# Database Design

PostgreSQL (production) / SQLite (tests and first-run bootstrap), SQLAlchemy 2 ORM,
Alembic migration `0001_initial` (upgrade + downgrade verified).

## Entity–relationship diagram

```mermaid
erDiagram
    users ||--o| farmer_profiles : "has"
    users ||--o{ soil_records : "owns"
    users ||--o{ predictions : "requests"
    users ||--o{ sowing_advisories : "receives"
    users ||--o{ climate_risk_records : "receives"
    users ||--o{ notifications : "receives"
    users ||--o{ advisory_reports : "generates"
    users ||--o{ audit_logs : "performs"
    districts ||--o{ farmer_profiles : "located in"
    districts ||--o{ soil_records : "scoped to"
    districts ||--o{ weather_records : "cached for"
    districts ||--o{ historical_weather : "aggregates"
    districts ||--o{ sowing_advisories : "for"
    districts ||--o{ climate_risk_records : "for"
    crops ||--|| crop_requirements : "has"
    crops ||--o{ sowing_advisories : "advised"
    crops ||--o{ climate_risk_records : "crop-specific"
    ml_model_versions ||--o{ predictions : "produces"

    users {
        int id PK
        varchar email UK "indexed"
        varchar hashed_password
        varchar full_name
        varchar role "farmer|admin"
        bool is_active
        datetime created_at
        datetime updated_at
    }
    farmer_profiles {
        int id PK
        int user_id FK "unique"
        int district_id FK
        varchar village
        float farm_size_acres
        float latitude
        float longitude
    }
    districts {
        int id PK
        varchar name UK
        varchar name_ta
        varchar region "indexed"
        float latitude
        float longitude
    }
    crops {
        int id PK
        varchar code UK "indexed"
        varchar name
        varchar name_ta
        varchar category
        varchar seasons
    }
    crop_requirements {
        int id PK
        int crop_id FK "unique"
        float ph_min
        float ph_max
        float temp_min_c
        float temp_max_c
        int rainfall_min_mm
        int rainfall_max_mm
        varchar n_level "low|medium|high"
        varchar p_level
        varchar k_level
        varchar preferred_soils
        json sowing_windows
        int duration_days
        text notes
    }
    soil_records {
        int id PK
        int user_id FK "indexed, SET NULL"
        int district_id FK "indexed"
        varchar source "measured_lab|user_entered|external_sourced|estimated"
        varchar soil_type
        float ph
        float nitrogen_kg_ha
        float phosphorus_kg_ha
        float potash_kg_ha
        float organic_carbon_pct
        float soil_moisture_pct
        datetime recorded_at
    }
    weather_records {
        int id PK
        int district_id FK
        float latitude
        float longitude
        varchar kind "current|forecast"
        json payload
        datetime fetched_at
        datetime observed_at
    }
    historical_weather {
        int id PK
        int district_id FK "indexed"
        int year
        int month
        float avg_temp_c
        float total_precip_mm
        int sample_days
        varchar source
        datetime fetched_at
    }
    ml_model_versions {
        int id PK
        varchar version UK
        varchar algorithm
        varchar artifact_path
        json metrics
        int dataset_rows
        bool is_active
        datetime trained_at
    }
    predictions {
        int id PK
        int user_id FK "indexed"
        int model_version_id FK
        json features
        varchar predicted_crop
        float probability
        json explanation
        datetime created_at
    }
    sowing_advisories {
        int id PK
        int user_id FK
        int district_id FK
        int crop_id FK
        date recommended_start
        date recommended_end
        varchar status "favorable|wait|monitor"
        text explanation
        float confidence
        json inputs
    }
    climate_risk_records {
        int id PK
        int user_id FK
        int district_id FK
        int crop_id FK
        varchar risk_type "enum"
        varchar severity "low|moderate|high"
        text detail
        text data_basis
        json precautions
    }
    notifications {
        int id PK
        int user_id FK "CASCADE"
        varchar kind "enum"
        varchar title
        text body
        bool is_read
    }
    advisory_reports {
        int id PK
        int user_id FK "CASCADE"
        varchar file_path
        text summary
        datetime generated_at
    }
    audit_logs {
        int id PK
        int user_id FK "SET NULL"
        varchar action
        varchar resource
        text detail
        varchar ip
        json meta_json
    }
```

## Constraints, keys and indexes

- Primary keys are integers on every table; natural keys carry unique constraints
  (`users.email`, `districts.name`, `crops.code`, `ml_model_versions.version`).
- Foreign keys enforce referential integrity with deliberate cascade policies:
  profile/notification/report rows cascade with their user; soil/advisory/risk/prediction/audit
  rows survive user deletion (`SET NULL`) for traceability.
- One-to-one relationships use unique FKs (`farmer_profiles.user_id`,
  `crop_requirements.crop_id`).
- CHECK constraints enumerate domain values (role provenance sources, weather kinds,
  sowing statuses, risk types/severities, notification kinds, nutrient levels).
- Composite uniqueness guarantees idempotent historical ingestion:
  `historical_weather(district_id, year, month)`.
- Query-path indexes: district/region lookup, notification unread scan
  (`(user_id, is_read)`), weather cache lookup
  (`(district_id, kind, fetched_at)`), user-owned collections (soil, predictions,
  advisories, risks, reports, audit).

## Migration management

- Single reviewed migration `backend/alembic/versions/0001_initial.py` creates all
  fifteen tables, indexes and check constraints, and drops them all on downgrade.
- Alembic reads `DATABASE_URL` from application settings (`backend/alembic/env.py`),
  so the same migration runs against SQLite (CI/tests) and PostgreSQL (production).
- Docker Compose applies `alembic upgrade head` before starting the API; seeding of
  reference data is idempotent and runs at startup.

## Seed data policy

Only verified reference data is seeded: the 38-district Tamil Nadu table and the
18-crop requirement table (sources and limitations in `docs/DATA_SOURCES.md`). No
measured weather/soil/prediction values are seeded; all such rows are created only
by genuine runtime activity.
