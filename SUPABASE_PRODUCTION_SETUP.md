# Supabase Production Setup Guide

Before deploying ArborAI to production, you must set up a production Supabase project for file storage. The application expects valid environment variables instead of local mocks.

## 1. Provision Production Supabase Project
1. Log into your [Supabase Dashboard](https://app.supabase.com/).
2. Create a new Organization and Project for your production environment.
3. Once provisioned, go to **Project Settings > API**.
4. Copy the **Project URL** and the **`service_role` secret**.
5. Add them to your production environment variables:
   ```env
   SUPABASE_URL=https://...supabase.co
   SUPABASE_KEY=eyJ... (must be service_role key to bypass RLS on backend)
   ```

## 2. Create Storage Buckets
1. In the Supabase Dashboard, go to **Storage**.
2. Create a new bucket named `arborai-uploads`.
3. Keep the bucket **Private** (do not enable public access). The backend generates signed URLs to ensure only authenticated users with the correct tenant ID can access files.

## 3. Set Up RLS and Tenant Safety
The FastAPI backend handles upload validation and tenant partitioning. However, for added safety, ensure the Supabase bucket policies are configured correctly:
1. Since the backend uses the `service_role` key, it can upload and generate signed URLs without restrictions.
2. Ensure your FastAPI code continues to use the pattern:
   `{tenant_id}/{customer_id}/{filename}`
   This guarantees that files are partitioned by tenant.

## 4. Final Validation
1. Deploy the backend with the new environment variables.
2. Log into the web application.
3. Attempt to upload a photo to a job.
4. Verify the photo is successfully uploaded and displays correctly using a signed URL.
5. Attempt to access the signed URL after it expires (default 1 hour) to ensure it correctly denies access.
