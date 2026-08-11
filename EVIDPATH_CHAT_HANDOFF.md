# EvidPath Project Handoff

Last updated: August 11, 2026

## Project overview

EvidPath is a career guidance application that helps users evaluate skill gaps, generate career roadmaps, and identify suitable roles. The planned public domain is [evidpath.com](https://evidpath.com), with the frontend initially deployed through Vercel.

The source code is stored in a private GitHub repository.

## Work requested

During this development session, the requested work included:

- Replace the obsolete Create React App “Learn React” test.
- Check the frontend, login flow, career roadmap, and major application features.
- Add a smoke test.
- Review and improve application security.
- Prepare the application for a Vercel deployment.
- Document known issues and remaining release work.

## Fixes completed

### Frontend

- Replaced the obsolete CRA test with EvidPath-specific UI tests.
- Confirmed that the optimized production build completes successfully.
- Added security headers to both the Vercel and nginx configurations.
- Added a Content Security Policy, clickjacking protection, MIME-sniffing protection, a referrer policy, and a permissions policy.
- Restricted the allowed production domains to EvidPath domains.

### Authentication and API security

- Added stronger email, name, and password validation.
- Added rate limiting to registration, login, Google authentication, forgot-password, and reset-password routes.
- Added safer client-IP handling for deployments behind trusted proxies.
- Changed chat-history ownership so authenticated users cannot access another user's history by supplying a session identifier.
- Migrated JWT handling from `python-jose` to PyJWT.
- Upgraded PyJWT to version 2.13.0 after the security audit identified vulnerabilities in an older release.

### Dependencies and deployment

- Upgraded vulnerable Python dependencies.
- Confirmed that the Python dependency audit reports no known vulnerabilities.
- Configured the Docker backend to run as a non-root user.
- Added the `TRUST_PROXY_HEADERS` deployment setting.
- Added a reusable smoke-test script at `scripts/smoke_test.py`.

## Verification results

The following automated checks passed:

- Frontend tests: **2 passed**
- Career roadmap and scoring regression tests: **6 passed**
- Security input-validation tests: **2 passed**
- Frontend production build: **successful**
- Python dependency audit: **no known vulnerabilities found**

The roadmap and scoring behavior covered by the automated regression tests is working.

## Remaining concerns

### Create React App dependencies

The npm audit still reports vulnerabilities inherited mainly from the old Create React App toolchain. Running `npm audit fix --force` proposes breaking or invalid dependency changes, so it should not be used blindly.

The recommended long-term fix is to migrate the frontend from Create React App to Vite.

### React Router

The patched React Router major version is incompatible with the current CRA/Jest setup. The application therefore remains on the compatible React Router 6 release so that tests and the production build continue to work. This should be revisited as part of the Vite migration.

### Authentication storage

Authentication tokens are currently stored in browser local storage. A stronger production architecture would use secure, HTTP-only cookies with appropriate CSRF protection. This requires coordinated frontend and backend changes.

### Live integration testing

Automated checks cannot prove that every production integration is configured correctly. After deployment, the smoke test and manual checks should cover:

- Account registration and login
- Google authentication
- Password-reset email delivery
- Database persistence
- Resume upload and processing
- Role recommendations and skill-gap analysis
- Career-roadmap generation
- Chat history and reset behavior
- Logout and protected-route behavior

## Deployment checklist

1. Push the reviewed changes to the private GitHub repository.
2. Connect the frontend project to Vercel.
3. Configure the production frontend environment variables, including the deployed backend API URL.
4. Deploy the backend to a suitable service and configure its secrets and database connection.
5. Add `evidpath.com` and `www.evidpath.com` to the Vercel project.
6. Configure DNS using the values supplied by Vercel.
7. Confirm that backend CORS allows the final EvidPath domains.
8. Run `scripts/smoke_test.py` against the deployed backend.
9. Complete the live integration checks listed above.

## Current release assessment

EvidPath is buildable and its tested roadmap, scoring, validation, and core UI behavior pass. It is suitable for a staging deployment. Before calling the application fully production-ready, complete live integration testing and plan the CRA-to-Vite and HTTP-only-cookie migrations.
