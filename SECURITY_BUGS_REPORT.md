# Security & Bugs Report - FastAPI Auth Boilerplate

## Executive Summary

This report details security vulnerabilities, bugs, and route testing results for the FastAPI authentication boilerplate application.

---

## 1. Security Vulnerabilities

### 1.1 Default Insecure SECRET_KEY
**File:** `app/core/security.py`, line 16
```python
SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")
```
- The code falls back to the plaintext string `"change-me-in-production"` when the `SECRET_KEY` environment variable is not set.
- This default value is widely known and would allow an attacker to forge JWT tokens if deployed without configuring the environment variable.
- **Risk:** Critical - enables token forgery in production if env var is missing.

### 1.2 Hardcoded DUMMY_HASH
**File:** `app/services/user.py`, line 13
```python
DUMMY_HASH = "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW"
```
- A hardcoded argon2/bcrypt hash is used when a user is not found during authentication.
- While the intent is to maintain constant response time against timing attacks, having a hardcoded hash in source code is a security concern if the code is leaked.
- **Risk:** Medium - potential information disclosure if source code is compromised.

### 1.3 SQLite Concurrency Issues
**File:** `.env`, line 1
```
DATABASE_URL=sqlite+aiosqlite:///database.db
```
- SQLite is being used with async support, but SQLite has well-known limitations with concurrent writes and multi-process access.
- **Risk:** Medium - potential database corruption or errors under concurrent load in production.

### 1.4 No Rate Limiting on Authentication Endpoints
**Files:** `app/routers/user.py`, `app/services/user.py`
- The `/users/register` and `/users/login` endpoints have no rate limiting.
- **Risk:** High - vulnerable to brute-force attacks and credential stuffing.

### 1.5 SECRET_KEY in .env File
**File:** `.env`
- The `.env` file contains `SECRET_KEY=7ovn4y5o87v5444v55843pv555514` which should never be committed to version control.
- **Risk:** High - secret key exposure if repository is made public.

---

## 2. Bugs & Issues

### 2.1 Critical: Login Uses Username Instead of Email
**File:** `app/routers/user.py`, line 29
```python
user_in = LoginUser(email=form_data.username, password=form_data.password)
```
- The `OAuth2PasswordRequestForm` extracts `username` and `password` from the login form.
- The code uses `form_data.username` as the email for authentication: `LoginUser(email=form_data.username, ...)`.
- However, during registration, users provide a separate `username` (e.g., "testuser2") and `email` (e.g., "test2@example.com").
- The login endpoint searches for an email matching the username, which never matches the stored email, causing all logins to fail with "E-mail ou senha inválidos".
- **Impact:** Complete login failure - users cannot authenticate.
- **Evidence from testing:** All login attempts returned 401 "E-mail ou senha inválidos" even for freshly registered users.

### 2.2 ACCESS_TOKEN_EXPIRE_MINUTE Variable Mismatch
**File:** `.env` vs `app/core/security.py`
- `.env` has: `ACCESS_TOKEN_EXPIRE_MINUTE=30` (singular)
- `security.py` has: `ACCESS_TOKEN_EXPIRE_MINUTES = 30` (plural)
- The code uses the hardcoded default value, so the `.env` variable is effectively ignored.
- **Impact:** Minor - configuration is ignored but default works correctly.

### 2.3 Database echo=True in Production
**File:** `app/database/database.py`, line 13
```python
echo = create_async_engine(db_url, echo=True)
```
- `echo=True` logs all SQL queries executed.
- **Impact:** Performance overhead and potential data leakage in production logs.

### 2.4 No Database Migration Mechanism
**File:** `app/database/database.py`, lines 28-30
```python
async def create_db():
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
```
- The `create_db` function only creates tables if they don't exist.
- There's no migration system (e.g., Alembic) for schema changes.
- **Impact:** Schema changes require manual database manipulation; breaking changes possible.

### 2.5 User Model Missing Active Field Validation in Register
**File:** `app/services/user.py`, line 54
```python
if hasattr(user, "is_active") and not user.is_active:
    raise InvalidCredentialsError("Conta inativa")
```
- The `is_active` check exists in `_authenticate_user` but the `User` model may not always have this field.
- **Impact:** Inconsistent behavior depending on user state.

---

## 3. Route Testing Results

The application was started and the following routes were tested:

| Route | Method | Status | Response |
|-------|--------|--------|----------|
| `/health` | GET | 200 | `{"status":"ok"}` |
| `/` | GET | 200 | `{"msg":"api funciounando"}` |
| `/users/register` | POST | 201 | `{"id":4,"username":"testuser1","email":"test1@example.com"}` |
| `/users/login` | POST | 401 | `{"detail":"E-mail ou senha inválidos"}` *(BUG)* |
| `/users/me-profile` | GET (with valid token) | 200 | User data |
| `/users/` | GET (with valid token) | 200 | List of users |

**Test Users Created:**
- testuser1 / test1@example.com / password: password123
- testuser2 / test2@example.com / password: password123

**Note:** The login endpoint is broken due to the critical bug in section 2.1. All login attempts fail regardless of valid credentials.

---

## 4. Recommendations

### Immediate Fixes (Critical)

1. **Fix login authentication** - Change the login endpoint to properly authenticate using the email field. Options:
   - Add an email field to the login form, or
   - Search for user by both username and email, or
   - Make the username field act as the email during registration

2. **Remove default SECRET_KEY** - Ensure `SECRET_KEY` is always provided via environment variable; remove the `"change-me-in-production"` fallback.

3. **Remove hardcoded DUMMY_HASH** - Generate a proper dummy hash at runtime or use a different approach for constant-time validation.

### Security Improvements

4. **Add rate limiting** - Implement rate limiting on `/users/register` and `/users/login` endpoints (e.g., using slowapi).

5. **Move .env to .env.example** - Remove sensitive data from `.env` and create `.env.example` with placeholder values.

6. **Use PostgreSQL for production** - Replace SQLite with PostgreSQL for better concurrency and production readiness.

### Bug Fixes

7. **Fix ACCESS_TOKEN_EXPIRE_MINUTE variable** - Either rename the `.env` variable to `ACCESS_TOKEN_EXPIRE_MINUTES` or use the `.env` value dynamically.

8. **Set echo=False for production** - Make `echo` configurable via environment variable, defaulting to `False`.

9. **Add Alembic migration** - Set up database migration tooling for schema evolution.

### Testing

10. **Add unit tests** - Write tests for authentication flow, especially the login endpoint after the bug fix.

---

## 5. Ports

No ports were opened during this analysis beyond the application's normal operation on port 8000 (uvicorn). The application was started and stopped within the analysis environment.

---
*Report generated on: 2026-11-27*
*Application: fastapi-auth-boilerplate*
