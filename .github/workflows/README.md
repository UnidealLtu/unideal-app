# Unideal - GitHub Actions Workflows

GitHub Actions automates parts of our development process. Instead of manually building a new Docker image every time we update UniDeal, workflows run defined steps in GitHub when code changes. They help us check the backend and prepare updated versions of the frontend and services for deployment.

## frontend-image.yml - Frontend build
This workflow prepares the React frontend to run as a Docker container. Its main purpose is to make sure that changes to the website can be packaged into a new image and stored in GitHub Container Registry. This gives us a version of the frontend that can later be deployed to Kubernetes.

Process:
1. The workflow starts when changes to the frontend/ directory or the workflow file are pushed to main. It can also be started manually.
2. GitHub Actions checks out the latest source code and sets up Docker Buildx.
3. It authenticates to GHCR using GitHub's built-in token.
4. Docker builds the frontend using frontend/Dockerfile and publishes the image to GHCR with a tag based on the commit SHA.
The workflow produces ghcr.io/unidealltu/unideal-frontend:sha-<commit-sha>. It does not run a separate automated frontend test suite.

## listings-tests.yml - Backend testing and publishing
This workflow helps prevent broken Listings Service code from being published. Unlike the frontend workflow, it tests the Python backend before building a Docker image. It checks that the service behaves as expected and that enough of the code is covered by automated tests.

Process
1. The workflow starts on pushes and pull requests.
2. GitHub Actions sets up Python 3.12 and installs the Listings Service development dependencies.
3. It runs the tests with pytest and measures code coverage for main.py, models.py, and database.py.
4. The test job fails if any test fails or if code coverage is below 50%.
5. If the tests pass and the event is a push to main, a second job builds the Listings Service Docker image and publishes it to GHCR. Pull requests run the tests but do not publish an image.

## profile-image.yml - Profile Service build
This workflow packages the Profile Service into a Docker image. The Profile Service is responsible for user profile information and saved listings. Building it separately from the Listings Service lets us update and deploy the two backend services independently.

Process:
1. The planned workflow starts when Profile Service files or its workflow file change on main, when a relevant pull request is opened, or when it is started manually.
2. GitHub Actions checks out the code and prepares Docker Buildx.
3. Docker builds the image using services/profile-service/Dockerfile.
4. For pull requests, the workflow checks whether the image builds successfully without publishing it.
5. For pushes to main, it logs in to GHCR and publishes the image with a commit SHA tag.
