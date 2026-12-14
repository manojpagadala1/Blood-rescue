# BloodRescue AI — Django + React starter

A portfolio-grade prototype for emergency blood request coordination. It includes Django REST APIs, JWT authentication, donor directory, preliminary directory matching, verified blood-bank directory, inventory records, request tracking, and a React dashboard.

## Important safety boundary
This is a software prototype, not a medical service. A blood-group/location match is only a directory suggestion. It does not determine transfusion compatibility, donor eligibility, testing status, or actual stock. Those must be verified by licensed blood-bank and healthcare professionals. Do not use this prototype to coordinate real emergency transfusions without institutional approval, privacy/security review, and appropriate operational safeguards. Use synthetic data while developing.

## Requirements
- Python 3.10+
- Node.js 18+
- VS Code

## 1. Start Django backend (Windows PowerShell)
```powershell
cd BloodRescueAIackend
py -m venv venv
.env\Scripts\Activate.ps1
pip install -r requirements.txt
py manage.py makemigrations core
py manage.py migrate
py manage.py createsuperuser
py manage.py runserver
```
Backend: http://127.0.0.1:8000  
Admin: http://127.0.0.1:8000/admin/  
API root: http://127.0.0.1:8000/api/

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.env\Scripts\Activate.ps1
```

## 2. Start React frontend (new terminal)
```powershell
cd BloodRescueAIrontend
npm install
npm run dev
```
Frontend: http://localhost:5173

## 3. Create a user
Use Django shell:
```powershell
cd backend
py manage.py shell
```
```python
from django.contrib.auth.models import User
User.objects.create_user(username="manoj", email="manoj@example.com", password="ChangeThis123!")
```
Exit shell with `exit()`. Sign in on the React app using that username and password.

## 4. Add synthetic demo data
Use Django admin to create:
- BloodBank (set `is_verified=True` for demo only)
- BloodInventory rows
- DonorProfile linked to a user, with `is_available=True` and `consent_to_contact=True`

Create donor users first in Django admin, then create each donor profile and link the user. Use fake contact details, not real personal information.

## API endpoints
- `POST /api/auth/register/` — create account (`username`, `email`, `password`)
- `POST /api/auth/token/` — obtain JWT (`username`, `password`)
- `POST /api/auth/token/refresh/` — refresh JWT
- `GET /api/dashboard/` — public aggregate dashboard
- `GET /api/donors/?blood_group=O%2B&city=Hyderabad` — consenting available directory entries
- `GET /api/blood-banks/?city=Hyderabad` — verified blood-bank directory
- `GET /api/inventory/?blood_group=O%2B&city=Hyderabad` — inventory records
- `GET/POST /api/requests/` — list own requests / create request
- `POST /api/requests/{id}/find_donors/` — create preliminary directory matches for an owned request

## Current starter scope
This package is a runnable MVP foundation. It does not yet include SMS/email delivery, live maps/geocoding, hospital identity verification workflow, advanced AI model, automated donor eligibility checks, or production-grade consent/audit processes. Add these only with proper approvals and safeguards.

## Before production
- Replace `SECRET_KEY`; set `DEBUG=False`; configure `ALLOWED_HOSTS`, HTTPS, secure cookies and production CORS.
- Use PostgreSQL, backups, monitoring, rate limits and audit logs.
- Add verified organization onboarding and role-based permissions for blood-bank staff.
- Encrypt sensitive data, minimize collection, define retention/deletion policies, and obtain informed consent.
- Never publish donor phone numbers or precise locations publicly.
