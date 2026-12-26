# Reference audit: Karvonbosh2-secured-foundation

Reference ZIP was inspected without copying its credentials or authentication flow.

## Reusable product/UI concepts

- Uzbek-first landing page and the seven-factor route concept: safety, road quality, speed, cost, comfort, reliability, food/rest.
- Marketplace-adjacent workflows: orders, fleet, driver mobile cabinet, analytics, Mapbox map affordances, AI search language.
- Useful domain vocabulary and Uzbekistan route/city data from `lib/uzbekistan-data.ts` and the route optimizer's factor taxonomy.

## Deliberately not reused

- Next.js/Supabase/FastAPI/MongoDB split source of truth; this implementation is Django + PostgreSQL/PostGIS.
- `memory/test_credentials.md`, plaintext `driver_applications.password`, public role selection and backend routes lacking Django object-level authorization.
- Public browser environment variables for server-side integrations and any existing tokens/credentials.

## Security observations

- The reference's original driver application flow persisted password material and later used it to create accounts. The Django workflow has no password field in verification documents and keeps public sign-up customer-only.
- The reference's UI-only role visibility is replaced by Django views, DRF permissions, service-layer transition validation and audit logs.
