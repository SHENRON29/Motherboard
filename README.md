# Student Information System — Render + Supabase

A Flask student-management dashboard for a college cloud-computing demonstration.

## Architecture
- Render: hosts Flask web application (free plan subject to Render limits).
- Supabase PostgreSQL: stores student records and upload metadata.
- Supabase Storage: stores uploaded documents in a private bucket.
- Gunicorn: production WSGI server.

## Important security
- Set the Supabase service-role key only as a Render environment variable.
- Never commit `.env` or share the service-role key.
- Keep the Storage bucket private.
- Use fictional test student records only.
- The single-admin login is suitable only for a classroom demo, not production.

## 1. Create Supabase project
1. Create a project in Supabase and choose a region close to your users.
2. In Project Settings > API, copy Project URL and the `service_role` secret key.
3. Open SQL Editor and run `supabase_schema.sql`.
4. Open Storage, create a bucket named `student-documents`, and keep it private.

## 2. Prepare GitHub repository
Upload all project files to a new private or public GitHub repository. Do not upload `.env`, API keys, or passwords. Include `render.yaml`, `requirements.txt`, `app.py`, `templates/`, `static/`, and `supabase_schema.sql`.

## 3. Deploy on Render
1. Sign in to Render and choose New > Web Service.
2. Connect the GitHub repository.
3. Runtime: Python.
4. Build command: `pip install -r requirements.txt`
5. Start command: `gunicorn app:app --workers 2 --bind 0.0.0.0:$PORT`
6. Choose Free plan if available for your account.
7. Add environment variables:
   - `SECRET_KEY`: a long random secret
   - `ADMIN_USERNAME`: admin (or your chosen username)
   - `ADMIN_PASSWORD`: a strong unique password
   - `SUPABASE_URL`: your project URL
   - `SUPABASE_SERVICE_ROLE_KEY`: server-side service-role key
   - `SUPABASE_BUCKET`: student-documents
   - `COOKIE_SECURE`: true

## 4. Test
- Open the Render URL.
- Log in using the configured admin credentials.
- Add a fictional student.
- Confirm it appears in the dashboard and Supabase `students` table.
- Upload a small test file.
- Confirm the object appears in the private Storage bucket and metadata in `uploads`.

## Free-tier notes
Render free web services may sleep after inactivity and have monthly usage limits. Supabase free projects have database, storage, bandwidth and inactivity limits and may pause after inactivity. Check the current provider pricing and usage pages before relying on free availability. Free tiers can change and are not a guarantee of uninterrupted hosting.

## AWS cleanup
If you are switching away from AWS, first confirm you have saved anything you need. Then terminate the EC2 instance and check for remaining EBS volumes, snapshots, Elastic IPs/public IPv4 charges, S3 buckets and other resources. Delete unused resources to avoid future charges. Do not delete resources until you are sure you no longer need them.

## Suggested report description
The Student Information System is a cloud-hosted web application built with Python Flask. The application is deployed on Render, student records are stored in Supabase PostgreSQL, and uploaded documents are stored in a private Supabase Storage bucket. The project demonstrates application hosting, managed database services, object storage, internet accessibility, environment-based configuration and basic cloud resource management.
