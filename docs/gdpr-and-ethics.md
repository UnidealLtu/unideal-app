# GDPR and Ethics – UniDeal

## REQ24 – GDPR and Protection of Personal Data

### Personal Data Collection

UniDeal is a digital marketplace where users can publish, manage and save listings. To support these functions, the application processes the following information:

Name and username.
Email address.
Unique user ID.
Location and listing information.
Uploaded images.
Saved listings.

### Purpose of Data Processing

Personal data is used to identify users, manage authentication, associate listings with their owners and enable communication between buyers and sellers.

Users are informed about the processing of their personal data through a privacy policy available in the website footer.

### Data Storage and Protection

Keycloak is used for authentication and user account management. Listing information and associated seller details are stored in PostgreSQL. Uploaded images are stored separately. Profile names and favorites are also stored in PostgreSQL and linked to the user's unique ID.

HTTPS is configured to protect communication between the user’s browser and the application. The development environment uses staging certificates.

The legal basis for processing personal data and specific data retention periods need to be established before the service is launched for real users.



### Data Retention

UniDeal is currently a development and testing project. Personal data is stored for development and testing purposes. Specific retention periods and procedures for removing personal data have yet to be established.

### User Rights

Under GDPR, users may have the right to access, correct and request deletion of their personal data, restrict or object to processing and request data portability where applicable.

Users also have the right to submit a complaint to the Swedish Authority for Privacy Protection (IMY).

### Cookies and Local Storage


Keycloak manages authentication sessions and uses cookies for this. UniDeal does not store profile information or favorites in the browser's localStorage.


## REQ25 – Implemented Privacy Protection Measures

### Data Minimization

UniDeal is designed to collect the information needed to support its functionality. The application does not request personal identity numbers or payment information.

Uploaded images are converted to JPEG without copying their original metadata. This reduces the risk of exposing private information such as GPS coordinates.

### Authentication and Access Control

Keycloak manages user authentication. The backend validates access tokens and uses the unique user ID to identify the owner of a listing.

Ownership is verified when a listing is edited or deleted, preventing users from modifying or deleting other users’ listings. Administrators with the listings-admin role can also edit and delete listings.

The seller's email address is not included in public API responses. It is only available to signed-in users through a separate endpoint.

Database credentials are managed through Kubernetes Secrets.

### User Consent and Transparency

Users have access to a privacy policy explaining how their personal data is processed. A separate mechanism for collecting and recording user consent has not yet been implemented.

### Data Deletion

Users can delete their own listings. Complete deletion of user accounts, associated personal data and uploaded images requires further development.

## REQ26 – Ethical Analysis

### Handling of Sensitive Personal Data

UniDeal does not require sensitive personal data, such as information about health, religion or political opinions. However, users may unintentionally disclose such information through listing descriptions or uploaded images.

### Privacy Risks

Seller names are visible to all visitors, but email addresses are only shown to signed-in users. Sharing contact details facilitates communication between buyers and sellers but also creates risks of unwanted contact and misuse of personal information.

Favorites are linked to individual user accounts and are only available to the signed-in user. This reduces the privacy risk when several people use the same device.

### Societal Impact

UniDeal can contribute to sustainability by encouraging reuse and reducing the consumption of new products. The application can also make second-hand products more accessible and affordable.

However, there are potential risks related to fraud, misleading listings and misuse of contact information. User safety, privacy and trust should therefore be considered throughout further development.
