CI/CD Workflows

UniDeal uses GitHub Actions to automate testing, building, and publishing Docker images to GitHub Container Registry.

1. Frontend Build and Publish

Workflow: frontend-image.yml

This workflow builds and publishes the React frontend Docker image.

It runs automatically when changes to frontend/ or the workflow file are pushed to main. It can also be triggered manually.

The workflow:

Checks out the repository.

Builds the Docker image using frontend/Dockerfile.

Publishes the image to GHCR with the full commit SHA.

Docker image: ghcr.io/unidealltu/unideal-frontend:sha-<commit-sha>


2. Listings Service Tests and Publish

Workflow: listings-tests.yml

This workflow consists of two jobs: test and publish.

Test

Runs on every push and pull request.

The workflow uses Python 3.12 and pytest to test the FastAPI Listings Service. Tests use a temporary SQLite database instead of PostgreSQL.

Code coverage is measured using pytest-cov, with a minimum requirement of 50%.

Build and Publish

Runs only after successful tests on a push to main.

The workflow builds the Listings Service Docker image and publishes it to GHCR with two tags:

latest – Most recently published version.

sha-<commit-sha> – Version linked to a specific commit.

Docker image: ghcr.io/unidealltu/unideal-listings-service