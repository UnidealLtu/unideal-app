Unideal is a web-based marketplace where users can browse, publish, and manage second-hand listings. Visitors can explore available items without signing in, while registered users can create listings, edit or delete their own listings, and save items to their favorites.

The project is developed as a cloud-native application using a React frontend, independent FastAPI services, PostgreSQL, and Keycloak. Docker is used to package the services, while Kubernetes and GitOps are used for deployment.
Purpose
The goal of UniDeal is to provide a simple and accessible platform for buying and selling items. The application also demonstrates how a modern web system can be divided into services that are developed, tested, and deployed independently.

The main features are:
1. Browse and search listings without signing in.
2. Sign in through Keycloak to access account features.
3. Create, edit, and delete your own listings, including listing images.
4. View and update your profile.
5. Save listings as favorites and view them from your profile.

Architecture
UniDeal separates the user interface from the backend services. Each component has a specific responsibility.
Component	Technology	Purpose
Frontend	React, Vite	Displays listings, account pages, and forms; communicates with the backend APIs.
Listings Service	FastAPI, Python	Handles listing creation, retrieval, updates, deletion, and image uploads.
Profile Service	FastAPI, Python	Manages user profile data and saved listings (favorites).
Database	PostgreSQL	Stores listings, profiles, and favorites in separate tables.
Authentication	Keycloak	Handles sign-in and issues JWT access tokens used by the backend services.
Containerization	Docker	Packages the frontend and backend services into container images.
Deployment	K3s, Helm, Argo CD	Runs the application in Kubernetes and manages deployment configuration through GitOps.

How the application works
1. A visitor opens UniDeal in the browser. The React frontend requests available listings from the Listings Service.
2. When a user signs in, Keycloak authenticates them and issues an access token.
3. React includes the token in requests that require authentication. The backend verifies the token before allowing protected operations.
4. Listings Service handles marketplace items, while Profile Service handles profile information and favorites.
5. The backend services read and write data in PostgreSQL. The frontend displays the responses to the user.

## Repository structure
```text
unideal-app/
├── .github/
│   └── workflows/
│       ├── frontend-image.yml
│       ├── listings-tests.yml
│       ├── profile-image.yml
│       └── README.md
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   └── vite.config.js
├── services/
│   ├── listings-service/
│   │   ├── main.py
│   │   ├── auth.py
│   │   ├── compose.yaml
│   │   ├── Dockerfile
│   │   └── tests/
│   └── profile-service/
│       ├── main.py
│       ├── auth.py
│       ├── database.py
│       ├── models.py
│       └── Dockerfile
└── README.md
```

The deployment process is separate from the image build:
1. A change is pushed to the application repository.
2. GitHub Actions tests or builds the affected service and publishes its Docker image to GHCR.
3. The selected image tag is updated in the GitOps repository's Helm values.
4. Argo CD synchronizes the desired configuration with the K3s cluster.
5. Kubernetes starts or updates the containers using the selected images.
A successful image build does not automatically mean a new version is deployed. The GitOps configuration determines which image version runs in the cluster.
