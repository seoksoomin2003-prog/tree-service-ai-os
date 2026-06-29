# ArborAI Deployment Guide

## Overview
This guide covers the deployment of the ArborAI monorepo, which consists of a FastAPI backend and a Next.js frontend, deployed via GitHub Actions to AWS Elastic Container Registry (ECR).

## Prerequisites
Before deploying, ensure you have provisioned:
1. **AWS Accounts**: An active AWS account.
2. **AWS ECR Repositories**: Two repositories named `arborai-api` and `arborai-web`.
3. **Target Hosting**: AWS ECS, EKS, or AppRunner to pull from ECR.
4. **PostgreSQL Database**: AWS RDS or Supabase.

## Environment Secrets Management
The deployment pipeline requires GitHub Secrets to securely access AWS.
1. Go to your GitHub Repository > **Settings > Secrets and variables > Actions**.
2. Add the following repository secrets:
   - `AWS_ACCESS_KEY_ID`: IAM user access key with ECR push permissions.
   - `AWS_SECRET_ACCESS_KEY`: IAM user secret key.
   - `STRIPE_API_KEY`: Production Stripe secret key.
   - `STRIPE_WEBHOOK_SECRET`: Production webhook signing secret.
   - `SUPABASE_KEY`: Service role key.
   - `DATABASE_URL`: Production database connection string.

## Docker Strategy
The repository contains optimized multi-stage `Dockerfile`s for both services:
- **Backend**: `apps/api/Dockerfile` (uses `python:3.11-slim`)
- **Frontend**: `apps/web/Dockerfile` (uses `node:18-alpine` multi-stage build)

## Continuous Deployment
When code is pushed to the `main` branch, the `.github/workflows/deploy.yml` pipeline automatically triggers:
1. Runs `pytest` on the backend.
2. Runs `npm run build` on the frontend.
3. Authenticates with AWS using the provided secrets.
4. Builds the Docker images.
5. Tags and pushes the images to AWS ECR.

## Post-Deployment
If using AWS ECS, configure the ECS service to force a new deployment whenever a new image is pushed to ECR (e.g., using EventBridge rules or AWS CodePipeline). Ensure your ECS Task Definitions inject all necessary environment variables from AWS Secrets Manager.
