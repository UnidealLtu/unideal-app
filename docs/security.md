# Security – UniDeal

This document describes how UniDeal is protected against SQL injection and cross-site scripting (REQ21). It also describes the roles and permissions in the system (REQ20).

## REQ21 – Protection Against SQL Injection

### The threat

In an SQL injection attack, a user writes SQL code in an input field, for example a listing title. If the backend builds its SQL queries by joining text together, the database may run the attacker's code. The attacker could then read, change or delete data.

### Implemented protection

| Protection | How it works | Where |
|---|---|---|
| Parameterized queries | All database access goes through SQLAlchemy ORM. User input is sent to PostgreSQL as separate values and is never treated as SQL code. | `main.py` in both services, `consumer.py` in profile-service |
| No raw SQL | The backend services do not build SQL queries from strings. | Both services |
| Input validation | FastAPI and Pydantic check types and lengths before the data reaches the database. For example, `price` must be a positive integer and `title` can be at most 150 characters. Invalid input gets HTTP status 422. | `ListingCreate` in listings-service, `ProfileUpdate` in profile-service |

Parameterized queries are the main protection. Input validation is an extra layer, since a short text can still contain SQL code.

### Example

A user creates a listing with this title:

```text
x'); DROP TABLE listings; --
```

The title is saved and displayed as ordinary text. The SQL code is not executed.

## REQ21 – Protection Against Cross-Site Scripting (XSS)

### The threat

In an XSS attack, a user adds JavaScript to content that other users will see, for example a listing description. If the browser runs the code, the attacker could perform actions as the victim or steal the victim's access token.

### Implemented protection

| Protection | How it works | Where |
|---|---|---|
| Escaped output | React escapes text before displaying it. A `<script>` tag in a listing is shown as text and is not executed. | All components in `frontend/src` |
| No unsafe HTML | The frontend does not use `dangerouslySetInnerHTML`, `innerHTML` or `eval`, which would bypass this protection. | `frontend/src` |
| Safe image uploads | Only JPEG, PNG and WebP images are accepted. Each image is opened, converted to a new JPEG file and given a random file name. A script disguised as an image is rejected with HTTP status 400. | `upload_image` in listings-service |
| JSON responses | The backend APIs return JSON and do not generate HTML pages from user input. | Both services |

### Example

A user creates a listing with this title:

```html
<script>alert('XSS')</script>
```

The backend stores the text unchanged. When the listing is displayed, React shows the text on the page and the browser does not run it.

## REQ20 – Roles and Permissions

Users sign in through Keycloak. The backend checks the signature, expiry time, issuer, audience and client of the access token on every protected request.

| Action | Visitor | Signed-in user | Listing owner | `listings-admin` |
|---|---|---|---|---|
| View listings and seller name | Yes | Yes | Yes | Yes |
| View the seller's email address | No | Yes | Yes | Yes |
| Create listings and upload images | No | Yes | Yes | Yes |
| Edit or delete a listing | No | No | Yes | Yes |
| View and update own profile and favorites | No | Yes | Yes | Yes |

A request without a valid token gets HTTP status 401. A signed-in user who tries to edit or delete another user's listing gets HTTP status 403.

The seller's ID, name and email address are taken from the access token. Values sent by the client are ignored, so a user cannot create a listing in someone else's name.

## Known Limitations and Future Improvements

- **Content Security Policy.** The frontend does not send a `Content-Security-Policy` header. Adding one would limit which scripts the browser may run and give an extra layer of protection against XSS.
- **Image addresses.** The `imageUrl` field accepts any text of up to 500 characters. It should only accept addresses that start with `/uploads/`, so that listings cannot load images from external websites.
