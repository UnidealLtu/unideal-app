# Database Design
## Choice of Database: PostgreSQL

### UniDeal uses PostgreSQL as its database.

The data is structured and relational. Listings, profiles and favorites have fixed fields and clear relationships (a user has many listings and many favorites). A relational database with a fixed schema fits this better than a document database such as MongoDB.
Data integrity. Column types, NOT NULL constraints, primary keys and transactions protect against invalid or half-written data, for example a favorite saved twice or a listing without a price.
SQL queries. Searching and filtering listings by category, title or seller is straightforward with SQL.
Ecosystem. PostgreSQL works well with SQLAlchemy (used by both backend services), has an official Docker image, and is the database used in the course.

### Database Server and Databases

The development environment runs one PostgreSQL server, unideal-dev-postgres, in the unideal-dev namespace. It contains two databases:

| Database | Used by | Content |
|---|---|---|
| `unideal_listings` | listings-service, profile-service | Listings, profiles and favorites |
| `keycloak` | Keycloak | Users, credentials, realm and client configuration |

The production environment has its own PostgreSQL server in the unideal-prod namespace, with its own unideal_listings database. Both environments use the same Keycloak, whose database is stored on the development server.

Keycloak has its own database and its own database user (keycloak). Keycloak's tables are kept separate from the application data. The two backend services share one database and one database user, but each service only uses its own tables.

## Entity Relationship Diagram

```mermaid
erDiagram
    USER ||--o{ LISTING : sells
    USER ||--o| PROFILE : has
    USER ||--o{ FAVORITE : saves
    LISTING ||--o{ FAVORITE : "saved as"
    USER {
        string sub PK
        string username
        string email
    }
    LISTING {
        int id PK
        string title
        string description
        int price
        string location
        string category
        string image_url
        string seller_id
        string seller_name
        string seller_email
        timestamp created_at
    }
    PROFILE {
        string user_id PK
        string display_name
    }
    FAVORITE {
        string user_id PK
        int listing_id PK
    }
    
```

USER is not a table in the UniDeal database. Users are stored in Keycloak and identified by the sub claim in their access token. The UniDeal tables only store this identifier.

## Tables

### listings 
(owned by listings-service)

| Column | Type | Null | Description |
|---|---|---|---|
| `id` | integer | no | Primary key, generated automatically |
| `title` | varchar(150) | no | Listing title |
| `description` | varchar(1000) | no | Listing description |
| `price` | integer | no | Price in SEK |
| `location` | varchar(100) | no | Where the item is sold, entered per listing |
| `category` | varchar(50) | no | Category, default `Other` |
| `image_url` | varchar(500) | yes | Path to the uploaded image |
| `seller_id` | varchar(100) | yes | Keycloak `sub` of the seller |
| `seller_name` | varchar(150) | yes | Seller's name, taken from the access token |
| `seller_email` | varchar(254) | yes | Seller's email, taken from the access token |
| `created_at` | timestamptz | no | Creation time, set by the database |

### unideal_profiles 
(owned by profile-service)

| Column | Type | Null | Description |
|---|---|---|---|
| `user_id` | varchar(100) | no | Primary key, Keycloak `sub` |
| `display_name` | varchar(150) | yes | Optional display name chosen by the user |

unideal_favorites (owned by profile-service)

| Column | Type | Null | Description |
|---|---|---|---|
| `user_id` | varchar(100) | no | Keycloak `sub` of the user who saved the listing |
| `listing_id` | integer | no | `id` of the saved listing |

Primary key: (`user_id`, `listing_id`).

### Relationships

| Relationship | Cardinality | How it is stored |
|---|---|---|
| User sells listings | one to many | `listings.seller_id` = Keycloak `sub` |
| User has a profile | one to zero or one | `unideal_profiles.user_id` = Keycloak `sub` |
| User saves listings | many to many | junction table `unideal_favorites` |


## Design Decisions

Users are managed by Keycloak. Authentication is handled by Keycloak (REQ19), so UniDeal does not store passwords or a user table. The application tables reference users through the stable Keycloak sub identifier, which never changes even if the username or email changes.

Each service owns its tables. listings-service only reads and writes listings, and profile-service only reads and writes unideal_profiles and unideal_favorites. The services never query each other's tables; they communicate through events in RabbitMQ. This keeps the services loosely coupled and independently deployable (REQ11, REQ14).

No foreign keys between services. Because each service owns its own tables, there are no database foreign keys between unideal_favorites.listing_id and listings.id, or between the tables and Keycloak users. The relationships are logical and enforced by the services. As a consequence, deleting a listing does not automatically delete its favorites. This is handled by an event from listings-service to profile-service (see section 5 in docs/architecture.md in the unideal-gitops repository).

Composite primary key for favorites. The primary key (user_id, listing_id) prevents the same user from saving the same listing twice and makes it fast to look up a user's favorites.

Seller name and email are copied into the listing. The seller's name and email are taken from the access token when a listing is created, so that a listing can be displayed without calling Keycloak. The trade-off is that a listing keeps the name and email the seller had when it was created.

Data minimisation. Only data that the application needs is stored (REQ25). The location is stored per listing rather than in the user profile, and the profile only contains an optional display name.
